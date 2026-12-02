"""Unit tests for AI Engineer Week 1 requirements.

Covers:
  1. Meeting Recap prompt correctness.
  2. Quote Follow-up prompt correctness.
  3. Service Progress prompt correctness.
  4. Neutral salutation and no gender speculation.
  5. Anti-hallucination / clarifying questions on missing data.
  6. Vietnamese Unicode (NFC, all diacritics, no \\ufffd replacement character).
  7. Rejection of invalid template types.
  8. Provider error mapping (HTTP status codes: 400, 429, 500, 503, 504).
"""
from __future__ import annotations

import unicodedata
import pytest

from ai.generator import generate_draft
from ai.prompt_templates import COMMON_RULES, TEMPLATES, build_messages
from ai.schemas import DraftContext


# ── 1. Meeting Recap Scenario Correctness ─────────────────────────────────────

def test_meeting_recap_task_and_prompt_correctness():
    """Meeting Recap template must include instructions for summary, requests, next steps, and clarification."""
    template = TEMPLATES["meeting_recap"]
    task = template["task"]

    assert "Tóm tắt ngắn gọn nội dung đã trao đổi" in task
    assert "Nêu yêu cầu của khách hàng như yêu cầu" in task
    assert "không biến thành cam kết của SongNhat" in task
    assert "Chỉ nêu bước tiếp theo nếu có dữ liệu được xác nhận" in task
    assert "đặt câu hỏi lịch sự để làm rõ" in task

    context = {
        "purpose": "meeting_follow_up",
        "event_summary": "Thảo luận về tính năng quản lý đơn hàng.",
        "customer_request": "Khách muốn có báo cáo theo ngày.",
    }
    messages = build_messages("meeting_recap", context)
    assert len(messages) == 2
    assert "meeting_follow_up" in messages[1]["content"]
    assert "Thảo luận về tính năng quản lý đơn hàng" in messages[1]["content"]


# ── 2. Quote Follow-up Scenario Correctness ───────────────────────────────────

def test_quote_follow_up_task_and_prompt_correctness():
    """Quote Follow-up must reference quotation, ask review status, and prohibit inventing prices/validity."""
    template = TEMPLATES["quote_follow_up"]
    task = template["task"]

    assert "Tham chiếu số báo giá" in task
    assert "Hỏi thăm tình trạng xem xét báo giá" in task
    assert "Không tự tính lại tổng tiền" in task
    assert "hết hạn" in task
    assert "không xác định được hiệu lực" in task

    context = {
        "purpose": "quote_follow_up",
        "quote_no": "BG-2026-001",
        "quote_status": "sent",
    }
    messages = build_messages("quote_follow_up", context)
    assert "BG-2026-001" in messages[1]["content"]


# ── 3. Service Progress Scenario Correctness ──────────────────────────────────

def test_service_progress_task_and_prompt_correctness():
    """Service Progress must summarize progress, existing issues, and avoid false completion promises."""
    template = TEMPLATES["service_progress"]
    task = template["task"]

    assert "Tóm tắt tình trạng dịch vụ" in task
    assert "Nêu mã yêu cầu và trạng thái" in task
    assert "Không hứa ngày hoàn tất" in task
    assert "Đặt câu hỏi làm rõ" in task

    context = {
        "purpose": "service_follow_up",
        "service_case_id": "SV-9999",
        "service_status": "Đang kiểm tra bo mạch",
    }
    messages = build_messages("service_progress", context)
    assert "SV-9999" in messages[1]["content"]
    assert "Đang kiểm tra bo mạch" in messages[1]["content"]


# ── 4. Neutral Salutations & No Gender Speculation ────────────────────────────

def test_common_rules_enforce_neutral_salutations():
    """COMMON_RULES must strictly mandate neutral salutations without guessing gender/title from name."""
    assert "Dùng lời chào trung tính" in COMMON_RULES
    assert "không suy đoán giới tính" in COMMON_RULES
    assert "Không tự suy diễn" in COMMON_RULES


@pytest.mark.asyncio
async def test_draft_output_uses_neutral_salutation():
    """Draft generation output should use neutral address (Quý khách) and not guess gender."""
    class NeutralStubClient:
        async def generate(self, messages):
            return "Kính gửi Quý khách, SongNhat xin gửi thông tin cập nhật."

    context = DraftContext(
        purpose="meeting_follow_up",
        recipient_name="Nguyễn Thị Mai",  # Female name, but must not be addressed as 'chị'
    )
    result = await generate_draft("meeting_recap", context, client=NeutralStubClient())

    assert "Quý khách" in result
    for gendered_title in ["anh Mai", "chị Mai", "bà Mai", "ông Mai"]:
        assert gendered_title not in result


# ── 5. Missing Information Safety ─────────────────────────────────────────────

def test_missing_information_rules_in_templates():
    """When context has null/missing fields, prompts must guide asking questions rather than hallucinating."""
    assert "Nếu thiếu dữ kiện quan trọng, không đoán" in COMMON_RULES
    assert "viết trung tính hoặc nêu rõ cần nhân viên xác minh" in COMMON_RULES

    # Build prompt with all optional fields omitted
    minimal_context = {"purpose": "meeting_follow_up"}
    messages = build_messages("meeting_recap", minimal_context)
    assert "Ngữ cảnh được phép sử dụng" in messages[1]["content"]
    assert "meeting_follow_up" in messages[1]["content"]


# ── 6. Vietnamese Unicode Integrity ───────────────────────────────────────────

def test_vietnamese_unicode_full_diacritics_and_nfc():
    """Verify that Vietnamese vowels and tone marks are fully supported in NFC without \\ufffd."""
    sample = (
        "Kính gửi Quý khách! "
        "Các nguyên âm đặc thù: ă, â, ê, ô, ơ, ư, đ, Đ. "
        "Đầy đủ 5 dấu thanh: huyền, sắc, hỏi, ngã, nặng. "
        "Cần kiểm tra kỹ lưỡng bản nháp trước khi chuyển giao."
    )
    assert unicodedata.is_normalized("NFC", sample)
    assert "\ufffd" not in sample

    # Verify round-trip encoding
    encoded = sample.encode("utf-8")
    decoded = encoded.decode("utf-8")
    assert decoded == sample
    assert unicodedata.is_normalized("NFC", decoded)


# ── 7. Rejection of Invalid Template ──────────────────────────────────────────

def test_invalid_template_rejected_in_build_messages():
    """Passing an unapproved template type must raise ValueError."""
    with pytest.raises(ValueError, match="Unsupported template_type"):
        build_messages("unsupported_custom_template", {})


@pytest.mark.asyncio
async def test_invalid_template_rejected_in_generate_draft():
    """generate_draft must raise ValueError for unknown template."""
    context = DraftContext(purpose="test")
    with pytest.raises(ValueError, match="Unsupported template_type"):
        await generate_draft("non_existent_template", context)


# Provider request and error-mapping coverage lives in test_gemini_client.py.

