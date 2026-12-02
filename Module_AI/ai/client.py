"""Asynchronous Gemini client adapter for Vietnamese follow-up drafts."""
from __future__ import annotations

import asyncio
import logging
import unicodedata

from google import genai
from google.genai import types

from ai.config import settings
from ai.exceptions import (
    AIConfigurationError,
    AIProviderError,
    AIServiceError,
    TokenLimitExceededError,
    TokenizerError,
)

logger = logging.getLogger(__name__)


def _normalise_unicode(text: str) -> str:
    """Return NFC-normalised text so Vietnamese diacritics are composed."""
    return unicodedata.normalize("NFC", text)


def count_tokens(
    messages: list[dict[str, str]],
    model_or_deployment: str = "gemini-3.5-flash-lite",
) -> tuple[int, bool]:
    """Calculate input tokens with tiktoken or a conservative local estimate.

    Gemini model names are not recognized by tiktoken, so they use the
    ``cl100k_base`` fallback while preserving the existing token-limit API.
    """
    if not isinstance(messages, list):
        raise TokenizerError("Tham số messages phải là một danh sách các message dict.")

    try:
        import tiktoken

        try:
            encoding = tiktoken.encoding_for_model(model_or_deployment)
        except KeyError:
            encoding = tiktoken.get_encoding("cl100k_base")

        tokens = 0
        for msg in messages:
            if not isinstance(msg, dict):
                raise TokenizerError(
                    f"Mỗi message phải là một dict, nhận được: {type(msg).__name__}"
                )
            tokens += 3
            for value in msg.values():
                if isinstance(value, str):
                    tokens += len(encoding.encode(value))
        tokens += 3
        return tokens, True
    except TokenizerError:
        raise
    except Exception as exc:
        logger.warning(
            "Không thể sử dụng tiktoken để đếm token: %s. "
            "Sử dụng phương pháp ước tính an toàn; kết quả không phải số đếm chính xác.",
            exc,
        )
        try:
            total_chars = sum(
                len(str(msg.get("content", ""))) + len(str(msg.get("role", ""))) + 10
                for msg in messages
                if isinstance(msg, dict)
            )
            return int(total_chars / 2.5) + 5, False
        except Exception as fallback_exc:
            raise TokenizerError(
                f"Không thể ước tính số lượng token: {fallback_exc}"
            ) from fallback_exc


def validate_token_limit(
    messages: list[dict[str, str]],
    max_tokens: int | None = None,
    model_or_deployment: str = "gemini-3.5-flash-lite",
) -> int:
    """Reject input that exceeds the configured maximum token budget."""
    limit = max_tokens if max_tokens is not None else settings.max_input_tokens
    token_count, is_exact = count_tokens(messages, model_or_deployment)

    if token_count > limit:
        logger.warning(
            "Vượt quá giới hạn token đầu vào: %d/%d tokens (exact_count=%s)",
            token_count,
            limit,
            is_exact,
        )
        raise TokenLimitExceededError(
            message=(
                f"Dữ liệu ngữ cảnh quá dài ({token_count} tokens). "
                f"Giới hạn tối đa là {limit} tokens."
            ),
            error_code="TOKEN_LIMIT_EXCEEDED",
            status_code=400,
            token_count=token_count,
            max_tokens=limit,
        )
    return token_count


class ModelClient:
    """Thin asynchronous wrapper around Google Gen AI."""

    def __init__(self, _client=None):
        self._stub = None
        if _client is not None:
            if callable(getattr(_client, "generate", None)):
                self._stub = _client
                self._client = None
            else:
                self._client = _client
            self._model = settings.gemini_model
            return

        if not settings.gemini_api_key:
            raise AIConfigurationError(
                "Chưa cấu hình Gemini API. Hãy đặt biến môi trường GEMINI_API_KEY."
            )

        self._client = genai.Client(
            api_key=settings.gemini_api_key,
            http_options=types.HttpOptions(
                timeout=int(settings.timeout_seconds * 1000)
            ),
        )
        self._model = settings.gemini_model

    async def generate(self, messages: list[dict[str, str]]) -> str:
        """Generate a normalized draft from system/user/assistant messages."""
        validate_token_limit(
            messages,
            max_tokens=settings.max_input_tokens,
            model_or_deployment=self._model,
        )

        if self._stub is not None:
            raw = await self._stub.generate(messages)
            return _normalise_unicode(raw.strip()) if raw else ""

        system_instructions = []
        contents = []
        for message in messages:
            role = message.get("role")
            text = message.get("content", "")
            if role == "system":
                system_instructions.append(text)
            elif role in ("user", "assistant"):
                contents.append(
                    types.Content(
                        role="model" if role == "assistant" else "user",
                        parts=[types.Part.from_text(text=text)],
                    )
                )
            else:
                raise ValueError(f"Unsupported message role: {role!r}")

        try:
            response = await self._client.aio.models.generate_content(
                model=self._model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction="\n\n".join(system_instructions) or None,
                    temperature=0.1,
                    top_p=0.9,
                    max_output_tokens=min(settings.max_output_tokens, 900),
                ),
            )
            content = response.text
            if not content:
                raise AIProviderError(
                    message="Mô hình không trả về nội dung.",
                    error_code="AI_EMPTY_RESPONSE",
                    status_code=502,
                )
            return _normalise_unicode(content.strip())
        except AIServiceError:
            raise
        except Exception as exc:
            status = getattr(exc, "code", None)
            logger.error(
                "Gemini request failed (status=%s, error=%s)",
                status,
                type(exc).__name__,
            )
            if isinstance(exc, (asyncio.TimeoutError, TimeoutError)) or status in (408, 504):
                raise AIProviderError(
                    message="Hệ thống AI phản hồi quá chậm. Vui lòng thử lại.",
                    error_code="AI_TIMEOUT",
                    status_code=504,
                ) from exc
            if status in (401, 403):
                raise AIConfigurationError(
                    message="Lỗi cấu hình kết nối dịch vụ AI.",
                    error_code="AI_CONFIG_ERROR",
                    status_code=500,
                ) from exc
            if status == 429:
                raise AIProviderError(
                    message="Hệ thống AI đang nhận quá nhiều yêu cầu. Vui lòng thử lại sau.",
                    error_code="AI_RATE_LIMITED",
                    status_code=429,
                ) from exc
            raise AIProviderError(
                message="Dịch vụ soạn thảo AI tạm thời gián đoạn.",
                error_code="AI_UNAVAILABLE",
                status_code=503,
            ) from exc
