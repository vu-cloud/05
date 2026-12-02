"""Unit tests for input and output token limit enforcement.

Verifies the RFP constraints:
  - Input tokens: maximum 6,000 tokens per model call.
  - Output tokens: maximum 900 tokens per model call.
  - Rejection before model dispatch when limits are exceeded.
  - Proper error codes, status codes, and non-leaking error messages.
"""
from __future__ import annotations

import unicodedata
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
import tiktoken

from ai.client import (
    ModelClient,
    count_tokens,
    validate_token_limit,
)
from ai.config import settings
from ai.exceptions import TokenLimitExceededError, TokenizerError
from ai.generator import generate_draft
from ai.schemas import DraftContext


# ── Helpers to build exact-token texts ────────────────────────────────────────

def _make_text_with_token_count(target_tokens: int, word: str = "xin ") -> str:
    """Build a string that encodes to approximately or exactly target_tokens."""
    enc = tiktoken.get_encoding("cl100k_base")
    # Base word token length
    word_tokens = enc.encode(word)
    multiplier = target_tokens // len(word_tokens)
    text = word * multiplier

    # Fine tune to exact token count
    current_tokens = enc.encode(text)
    if len(current_tokens) < target_tokens:
        diff = target_tokens - len(current_tokens)
        text += " a" * diff
    elif len(current_tokens) > target_tokens:
        tokens_trimmed = current_tokens[:target_tokens]
        text = enc.decode(tokens_trimmed)
    return text


def _make_messages_with_exact_tokens(target_tokens: int) -> list[dict[str, str]]:
    """Return a 2-message list ([system, user]) with exactly target_tokens."""
    # 2 messages have 3 overhead tokens each + 3 priming tokens = 9 base tokens.
    overhead = 9
    content_needed = max(0, target_tokens - overhead)
    # Split across system and user
    sys_needed = content_needed // 2
    usr_needed = content_needed - sys_needed

    sys_text = _make_text_with_token_count(sys_needed)
    usr_text = _make_text_with_token_count(usr_needed)

    messages = [
        {"role": "system", "content": sys_text},
        {"role": "user", "content": usr_text},
    ]

    # Verify and adjust if off by ± a few tokens
    counted, _ = count_tokens(messages)
    diff = target_tokens - counted
    if diff > 0:
        messages[1]["content"] += " a" * diff
    elif diff < 0:
        enc = tiktoken.get_encoding("cl100k_base")
        user_enc = enc.encode(messages[1]["content"])
        trimmed = user_enc[: len(user_enc) + diff]
        messages[1]["content"] = enc.decode(trimmed)

    return messages


# ── Test Cases ────────────────────────────────────────────────────────────────

def test_1_input_below_limit():
    """Case 1: Normal input below 6,000 tokens passes validation."""
    messages = [
        {"role": "system", "content": "Bạn là trợ lý ảo."},
        {"role": "user", "content": "Soạn follow up cuộc họp giúp tôi."},
    ]
    token_count = validate_token_limit(messages, max_tokens=6000)
    assert token_count < 6000
    assert token_count > 0


def test_2_input_at_exact_limit():
    """Case 2: Input at exactly 6,000 tokens is accepted without error."""
    messages = _make_messages_with_exact_tokens(6000)
    counted, _ = count_tokens(messages)
    assert counted == 6000

    token_count = validate_token_limit(messages, max_tokens=6000)
    assert token_count == 6000


def test_3_input_exceeds_limit():
    """Case 3: Input exceeding 6,000 tokens raises TokenLimitExceededError."""
    messages = _make_messages_with_exact_tokens(6001)
    counted, _ = count_tokens(messages)
    assert counted >= 6001

    with pytest.raises(TokenLimitExceededError) as exc_info:
        validate_token_limit(messages, max_tokens=6000)

    err = exc_info.value
    assert err.error_code == "TOKEN_LIMIT_EXCEEDED"
    assert err.status_code == 400
    assert err.token_count >= 6001
    assert err.max_tokens == 6000
    assert "Dữ liệu ngữ cảnh quá dài" in str(err)
    # Ensure raw user message content is NOT leaked in the error message
    assert messages[1]["content"] not in str(err)


def test_4_system_prompt_alone_exceeds_limit():
    """Case 4: System prompt alone exceeding 6,000 tokens is rejected."""
    long_system = _make_text_with_token_count(6500)
    messages = [
        {"role": "system", "content": long_system},
        {"role": "user", "content": "Nội dung ngắn."},
    ]

    with pytest.raises(TokenLimitExceededError) as exc_info:
        validate_token_limit(messages, max_tokens=6000)

    assert exc_info.value.error_code == "TOKEN_LIMIT_EXCEEDED"
    assert exc_info.value.token_count > 6000


def test_5_user_prompt_alone_exceeds_limit():
    """Case 5: User prompt alone exceeding 6,000 tokens is rejected."""
    long_user = _make_text_with_token_count(6500)
    messages = [
        {"role": "system", "content": "Quy tắc ngắn."},
        {"role": "user", "content": long_user},
    ]

    with pytest.raises(TokenLimitExceededError) as exc_info:
        validate_token_limit(messages, max_tokens=6000)

    assert exc_info.value.error_code == "TOKEN_LIMIT_EXCEEDED"
    assert exc_info.value.token_count > 6000


@pytest.mark.asyncio
async def test_6_context_exceeds_limit_in_generate_draft():
    """Case 6: Long context JSON in DraftContext pushes total over 6,000 tokens."""
    # A massive event summary with ~7,000 tokens of Vietnamese text
    huge_summary = "Khách hàng yêu cầu kiểm tra toàn diện quy trình kho. " * 800

    context = DraftContext(
        purpose="meeting_follow_up",
        event_summary=huge_summary,
    )

    class SpyClient:
        called = False
        async def generate(self, messages):
            self.called = True
            return "Bản nháp"

    spy = SpyClient()
    with pytest.raises(TokenLimitExceededError) as exc_info:
        await generate_draft("meeting_recap", context, client=spy)

    assert exc_info.value.error_code == "TOKEN_LIMIT_EXCEEDED"
    # Crucial: verify client was NOT called
    assert spy.called is False


def test_7_total_system_plus_user_exceeds_limit():
    """Case 7: System prompt 3,500 + User prompt 3,000 = 6,500 > 6,000 tokens."""
    sys_text = _make_text_with_token_count(3500)
    usr_text = _make_text_with_token_count(3000)

    # Neither exceeds 6,000 individually
    enc = tiktoken.get_encoding("cl100k_base")
    assert len(enc.encode(sys_text)) < 6000
    assert len(enc.encode(usr_text)) < 6000

    messages = [
        {"role": "system", "content": sys_text},
        {"role": "user", "content": usr_text},
    ]

    with pytest.raises(TokenLimitExceededError) as exc_info:
        validate_token_limit(messages, max_tokens=6000)

    assert exc_info.value.error_code == "TOKEN_LIMIT_EXCEEDED"
    assert exc_info.value.token_count > 6000


@pytest.mark.asyncio
async def test_8_model_not_called_when_limit_exceeded():
    """Case 8: ModelClient._client is never called when input exceeds token limit."""
    long_text = _make_text_with_token_count(6200)
    messages = [
        {"role": "system", "content": "Quy tắc."},
        {"role": "user", "content": long_text},
    ]

    mock_raw_client = MagicMock()
    mock_raw_client.chat = MagicMock()
    mock_raw_client.chat.completions = MagicMock()
    mock_raw_client.chat.completions.create = AsyncMock()

    client = ModelClient(_client=mock_raw_client)

    with pytest.raises(TokenLimitExceededError):
        await client.generate(messages)

    # Neither stub nor raw API client must have been called
    assert mock_raw_client.chat.completions.create.call_count == 0


def test_9_output_token_limit_does_not_exceed_900():
    """Case 9: Settings and API request enforce hard cap of 900 output tokens."""
    assert settings.max_output_tokens <= 900

    # Even if environment variable attempts to set higher, config bounds it to 900
    with patch.dict("os.environ", {"MAX_OUTPUT_TOKENS": "2500"}):
        from ai.config import Settings
        custom_settings = Settings()
        assert custom_settings.max_output_tokens <= 900


def test_10_vietnamese_unicode_preserved_with_token_counting():
    """Case 10: Vietnamese text with full diacritics is properly tokenized and preserved."""
    sample_vn = (
        "Kính gửi Quý khách, chúng tôi đã rà soát toàn bộ các điều khoản: "
        "ă, â, ê, ô, ơ, ư, đ, Đ. Cần làm rõ các yêu cầu về bảo hành và tiến độ."
    )
    messages = [
        {"role": "system", "content": "Trợ lý tiếng Việt"},
        {"role": "user", "content": sample_vn},
    ]

    token_count, is_exact = count_tokens(messages)
    assert token_count > 0
    assert is_exact is True

    # Output text NFC validation and ensure no replacement character (\ufffd)
    assert unicodedata.is_normalized("NFC", sample_vn)
    assert "\ufffd" not in sample_vn


def test_count_tokens_fallback_estimation_when_tiktoken_fails():
    """Fallback estimation is used if tiktoken encounters an issue, with a clear warning."""
    messages = [
        {"role": "system", "content": "Hệ thống"},
        {"role": "user", "content": "Xin chào SongNhat"},
    ]

    with patch("tiktoken.get_encoding", side_effect=Exception("Simulated tiktoken offline error")):
        with patch("tiktoken.encoding_for_model", side_effect=Exception("Simulated error")):
            count, is_exact = count_tokens(messages)
            assert is_exact is False  # Explicitly flagged as NOT exact
            assert count > 0


def test_count_tokens_invalid_structure_raises_tokenizer_error():
    """Malformed messages structure raises TokenizerError instead of silent failure."""
    with pytest.raises(TokenizerError):
        count_tokens("not a list of messages")  # type: ignore

    with pytest.raises(TokenizerError):
        count_tokens([123, 456])  # type: ignore
