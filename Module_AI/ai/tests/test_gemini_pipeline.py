"""Smoke tests for the Gemini ModelClient and generate_draft pipeline.

All tests use in-process stubs — no real API key required.
Unicode / NFC normalisation is verified on every output path.
"""
from __future__ import annotations

import unicodedata
import pytest

from ai.client import ModelClient, _normalise_unicode
from ai.generator import generate_draft
from ai.schemas import DraftContext


# ─────────────────────────────────────────────────────────────────────────────
# Helpers / stubs
# ─────────────────────────────────────────────────────────────────────────────

VIETNAMESE_SAMPLE = (
    "Kính gửi Quý khách,\n\n"
    "Chúng tôi xin gửi đến bạn thông tin cập nhật về yêu cầu dịch vụ.\n\n"
    "Trân trọng,\nSongNhat"
)

# NFD form of the same text (decomposed diacritics — simulates problematic API response)
VIETNAMESE_NFD = unicodedata.normalize("NFD", VIETNAMESE_SAMPLE)


class _StubClient:
    """Returns a fixed Vietnamese string, optionally in NFD form."""

    def __init__(self, response: str = VIETNAMESE_SAMPLE):
        self._response = response

    async def generate(self, messages: list[dict]) -> str:
        assert messages[0]["role"] == "system", "First message must be system prompt"
        assert messages[1]["role"] == "user", "Second message must be user prompt"
        return self._response


class _NFDStubClient(_StubClient):
    """Simulates an API returning NFD-decomposed Vietnamese text."""

    def __init__(self):
        super().__init__(response=VIETNAMESE_NFD)


# ─────────────────────────────────────────────────────────────────────────────
# Unicode normalisation unit tests
# ─────────────────────────────────────────────────────────────────────────────

def test_normalise_unicode_converts_nfd_to_nfc():
    """_normalise_unicode must convert NFD Vietnamese text to NFC."""
    nfd_text = unicodedata.normalize("NFD", "Việt Nam")
    result = _normalise_unicode(nfd_text)
    assert unicodedata.is_normalized("NFC", result), "Result must be NFC"
    assert result == "Việt Nam"


def test_normalise_unicode_is_idempotent():
    """Calling _normalise_unicode twice must return the same result."""
    text = "Kính gửi Quý khách"
    assert _normalise_unicode(_normalise_unicode(text)) == _normalise_unicode(text)


def test_all_vietnamese_diacritics_encode_to_utf8():
    """Key Vietnamese characters must be encodable as UTF-8 without error."""
    sample = "àáâãèéêìíòóôõùúýăđơư ÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚÝĂĐƠƯ"
    encoded = sample.encode("utf-8")
    decoded = encoded.decode("utf-8")
    assert decoded == sample


# ─────────────────────────────────────────────────────────────────────────────
# ModelClient stub injection (no real API key needed)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_model_client_accepts_stub():
    """ModelClient must accept a pre-built stub via _client parameter."""
    stub = _StubClient()
    client = ModelClient(_client=stub)
    messages = [
        {"role": "system", "content": "Quy tắc hệ thống"},
        {"role": "user", "content": "Nhiệm vụ"},
    ]
    result = await client.generate(messages)
    assert isinstance(result, str)
    assert len(result) > 0


# ─────────────────────────────────────────────────────────────────────────────
# End-to-end generate_draft tests (all three templates)
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
@pytest.mark.parametrize(
    "template_type,context_kwargs",
    [
        (
            "meeting_recap",
            {
                "purpose": "meeting_follow_up",
                "event_summary": "Hai bên đã trao đổi về giải pháp quản lý kho.",
                "customer_request": "Khách hàng đề nghị gửi tài liệu giới thiệu.",
                "approved_next_step": "Nhân viên kinh doanh gửi tài liệu giới thiệu.",
            },
        ),
        (
            "quote_follow_up",
            {
                "purpose": "quote_follow_up",
                "quote_no": "BG-TEST-001",
                "quote_status": "sent",
            },
        ),
        (
            "service_progress",
            {
                "purpose": "service_follow_up",
                "service_case_id": "SV-TEST-001",
                "service_status": "Đang xử lý",
                "service_next_step": "Bộ phận kỹ thuật tiếp tục kiểm tra.",
            },
        ),
    ],
)
async def test_generate_draft_returns_vietnamese_text(template_type, context_kwargs):
    """generate_draft must return non-empty text in Vietnamese Unicode (NFC)."""
    context = DraftContext(**context_kwargs)
    result = await generate_draft(template_type, context, client=_StubClient())

    assert isinstance(result, str), "Result must be a str"
    assert result.strip(), "Result must not be empty"
    assert unicodedata.is_normalized("NFC", result), (
        f"[{template_type}] Output must be NFC-normalised Vietnamese Unicode"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("template_type", ["meeting_recap", "quote_follow_up", "service_progress"])
async def test_generate_draft_nfc_normalises_nfd_response(template_type):
    """generate_draft must NFC-normalise even when the client returns NFD text."""
    context = DraftContext(purpose="test")
    result = await generate_draft(template_type, context, client=_NFDStubClient())

    assert unicodedata.is_normalized("NFC", result), (
        f"[{template_type}] NFD response must be normalised to NFC by the pipeline"
    )


@pytest.mark.asyncio
async def test_generate_draft_rejects_unknown_template():
    """generate_draft must raise ValueError for an unsupported template_type."""
    context = DraftContext(purpose="test")
    with pytest.raises(ValueError, match="Unsupported template_type"):
        await generate_draft("unknown_template", context, client=_StubClient())


@pytest.mark.asyncio
async def test_generate_draft_messages_structure():
    """Messages passed to the client must follow the [system, user] pattern."""
    captured: list = []

    class _CapturingClient:
        async def generate(self, messages):
            captured.extend(messages)
            return VIETNAMESE_SAMPLE

    context = DraftContext(
        purpose="meeting_follow_up",
        event_summary="Thảo luận về yêu cầu kỹ thuật.",
    )
    await generate_draft("meeting_recap", context, client=_CapturingClient())

    assert len(captured) == 2, "Must send exactly 2 messages"
    assert captured[0]["role"] == "system"
    assert captured[1]["role"] == "user"
    # System prompt must include at least one safety rule
    assert "Không tự suy diễn" in captured[0]["content"]
    # User prompt must carry the context data
    assert "meeting_follow_up" in captured[1]["content"]

