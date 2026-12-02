from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from ai import config
from ai.client import ModelClient
from ai.exceptions import AIConfigurationError, AIProviderError


def _client_settings(**overrides):
    values = {
        "gemini_api_key": "unit-test-key",
        "gemini_model": "gemini-3.5-flash-lite",
        "max_input_tokens": 6000,
        "max_output_tokens": 900,
        "timeout_seconds": 20.0,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def test_settings_reads_gemini_key_and_model(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "configured-test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    settings = config.Settings()

    assert settings.gemini_api_key == "configured-test-key"
    assert settings.gemini_model == "gemini-3.5-flash-lite"


def test_settings_defaults_to_gemini_flash(monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "")

    assert config.Settings().gemini_model == "gemini-3.5-flash-lite"


def test_model_client_initializes_google_genai_with_configured_key(monkeypatch):
    monkeypatch.setattr("ai.client.settings", _client_settings())
    mock_genai_client = MagicMock()
    monkeypatch.setattr("ai.client.genai.Client", mock_genai_client)

    client = ModelClient()

    mock_genai_client.assert_called_once()
    kwargs = mock_genai_client.call_args.kwargs
    assert kwargs["api_key"] == "unit-test-key"
    assert kwargs["http_options"].timeout == 20000
    assert client._model == "gemini-3.5-flash-lite"


def test_model_client_requires_gemini_api_key(monkeypatch):
    monkeypatch.setattr(
        "ai.client.settings",
        _client_settings(gemini_api_key=""),
    )

    with pytest.raises(AIConfigurationError, match="GEMINI_API_KEY"):
        ModelClient()


@pytest.mark.asyncio
async def test_generate_uses_async_gemini_api_and_limits_output(monkeypatch):
    monkeypatch.setattr(
        "ai.client.settings",
        _client_settings(max_output_tokens=1200),
    )
    generate_content = AsyncMock(return_value=SimpleNamespace(text="Kính gửi Quý khách."))
    raw_client = SimpleNamespace(
        aio=SimpleNamespace(
            models=SimpleNamespace(generate_content=generate_content)
        )
    )
    client = ModelClient(_client=raw_client)
    messages = [
        {"role": "system", "content": "Viết ngắn gọn bằng tiếng Việt."},
        {"role": "user", "content": "Tóm tắt cuộc họp."},
    ]

    result = await client.generate(messages)

    assert result == "Kính gửi Quý khách."
    generate_content.assert_awaited_once()
    kwargs = generate_content.call_args.kwargs
    assert kwargs["model"] == "gemini-3.5-flash-lite"
    assert kwargs["config"].system_instruction == messages[0]["content"]
    assert kwargs["config"].max_output_tokens == 900
    assert kwargs["contents"][0].role == "user"
    assert kwargs["contents"][0].parts[0].text == messages[1]["content"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status,expected_code,expected_status",
    [
        (401, "AI_CONFIG_ERROR", 500),
        (403, "AI_CONFIG_ERROR", 500),
        (429, "AI_RATE_LIMITED", 429),
        (504, "AI_TIMEOUT", 504),
        (503, "AI_UNAVAILABLE", 503),
    ],
)
async def test_gemini_provider_errors_are_mapped(
    monkeypatch, status, expected_code, expected_status
):
    monkeypatch.setattr("ai.client.settings", _client_settings())

    class ProviderError(Exception):
        def __init__(self):
            self.code = status
            super().__init__("mock error")

    generate_content = AsyncMock(side_effect=ProviderError())
    client = ModelClient(
        _client=SimpleNamespace(
            aio=SimpleNamespace(
                models=SimpleNamespace(generate_content=generate_content)
            )
        )
    )

    with pytest.raises((AIConfigurationError, AIProviderError)) as exc_info:
        await client.generate([{"role": "user", "content": "Nội dung kiểm thử"}])

    assert exc_info.value.error_code == expected_code
    assert exc_info.value.status_code == expected_status


@pytest.mark.asyncio
async def test_empty_gemini_response_is_reported(monkeypatch):
    monkeypatch.setattr("ai.client.settings", _client_settings())
    client = ModelClient(
        _client=SimpleNamespace(
            aio=SimpleNamespace(
                models=SimpleNamespace(
                    generate_content=AsyncMock(return_value=SimpleNamespace(text=None))
                )
            )
        )
    )

    with pytest.raises(AIProviderError) as exc_info:
        await client.generate([{"role": "user", "content": "Nội dung kiểm thử"}])

    assert exc_info.value.error_code == "AI_EMPTY_RESPONSE"
    assert exc_info.value.status_code == 502
