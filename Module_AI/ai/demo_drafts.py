# -*- coding: utf-8 -*-
"""Demo runner: chạy 3 kịch bản và in ra bản nháp email mẫu.

Dùng stub client với nội dung thực tế — không cần API key.
Chạy:  python ai/demo_drafts.py
"""
from __future__ import annotations
import asyncio
import unicodedata
import sys
import io

# Fix stdout encoding cho Windows terminal
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# ---------------------------------------------------------------------------
# Nội dung email mẫu cho 3 kịch bản (output giả lập cho demo)
# ---------------------------------------------------------------------------

SAMPLE_OUTPUTS = {
    "meeting_recap": """\
Kính gửi Quý khách,

Cảm ơn Quý khách đã dành thời gian trao đổi với chúng tôi về nhu cầu giải pháp quản lý kho.

Qua buổi làm việc, chúng tôi đã ghi nhận yêu cầu của Quý khách về việc nhận tài liệu giới thiệu chi tiết. Nhân viên kinh doanh của SongNhat sẽ chuẩn bị và gửi tài liệu đến Quý khách trong thời gian sớm nhất.

Nếu có bất kỳ câu hỏi nào, Quý khách vui lòng liên hệ với chúng tôi.

Trân trọng,
SongNhat""",

    "quote_follow_up": """\
Kính gửi Quý khách,

Chúng tôi xin gửi lời hỏi thăm và muốn xác nhận Quý khách đã nhận được báo giá số BG-DEMO-001 mà chúng tôi đã gửi trước đó.

Quý khách vui lòng cho chúng tôi biết nếu cần thêm thông tin hoặc có câu hỏi về nội dung báo giá. Chúng tôi sẵn sàng hỗ trợ Quý khách.

Trân trọng,
SongNhat""",

    "service_progress": """\
Kính gửi Quý khách,

Chúng tôi xin cập nhật tình trạng yêu cầu dịch vụ mã SV-DEMO-001 của Quý khách.

Hiện tại yêu cầu đang được xử lý. Bộ phận kỹ thuật của chúng tôi đang tiếp tục kiểm tra và sẽ thông báo kết quả đến Quý khách khi có thông tin xác nhận.

Quý khách vui lòng liên hệ nếu cần hỗ trợ thêm.

Trân trọng,
SongNhat""",
}

# ---------------------------------------------------------------------------
# Input context cho 3 kịch bản
# ---------------------------------------------------------------------------

DEMO_CASES = [
    {
        "label":         "📋 Kịch bản 1 — Meeting Recap",
        "template_type": "meeting_recap",
        "context": {
            "recipient_name":  "Quý khách",
            "account_name":    "Công ty Minh An (dữ liệu giả)",
            "purpose":         "meeting_follow_up",
            "language":        "vi",
            "channel":         "email",
            "event_summary":   "Hai bên đã trao đổi về nhu cầu tìm hiểu giải pháp quản lý kho.",
            "customer_request": "Khách hàng đề nghị gửi tài liệu giới thiệu.",
            "approved_next_step": "Nhân viên kinh doanh gửi tài liệu giới thiệu.",
            "recipient_disclosable_facts": [
                "Hai bên đã trao đổi về giải pháp quản lý kho.",
                "Khách hàng đề nghị nhận tài liệu giới thiệu.",
            ],
        },
    },
    {
        "label":         "💰 Kịch bản 2 — Quote Follow-up",
        "template_type": "quote_follow_up",
        "context": {
            "recipient_name":  "Quý khách",
            "account_name":    "Công ty Minh An (dữ liệu giả)",
            "purpose":         "quote_follow_up",
            "language":        "vi",
            "channel":         "email",
            "quote_no":        "BG-DEMO-001",
            "quote_status":    "sent",
            "quote_valid_until": None,
            "recipient_disclosable_facts": [
                "Báo giá BG-DEMO-001 đã được gửi.",
            ],
        },
    },
    {
        "label":         "🔧 Kịch bản 3 — Service Progress",
        "template_type": "service_progress",
        "context": {
            "recipient_name":  "Quý khách",
            "account_name":    "Công ty Minh An (dữ liệu giả)",
            "purpose":         "service_follow_up",
            "language":        "vi",
            "channel":         "email",
            "service_case_id": "SV-DEMO-001",
            "service_status":  "Đang xử lý",
            "service_next_step": "Bộ phận kỹ thuật tiếp tục kiểm tra.",
            "recipient_disclosable_facts": [
                "Yêu cầu SV-DEMO-001 đang được xử lý.",
            ],
        },
    },
]

# ---------------------------------------------------------------------------
# Stub client với output thực tế
# ---------------------------------------------------------------------------

class DemoStubClient:
    """Trả về email mẫu tương ứng với template_type đã được bind khi khởi tạo."""

    def __init__(self, template_type: str):
        self._output = SAMPLE_OUTPUTS[template_type]

    async def generate(self, messages: list[dict]) -> str:
        return self._output

# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

async def run_demo():
    from ai.prompt_templates import build_messages

    divider = "=" * 60

    print(f"\n{divider}")
    print("  SONGNHAT AI — Demo bản nháp email (dữ liệu giả)")
    print(f"{divider}\n")

    for i, case in enumerate(DEMO_CASES, 1):
        # Lọc bỏ None trước khi truyền vào build_messages
        context = {k: v for k, v in case["context"].items() if v is not None}

        messages = build_messages(case["template_type"], context)
        client   = DemoStubClient(case["template_type"])

        # Gọi stub — simulates pipeline thực
        raw_output = await client.generate(messages)
        # NFC normalise (giống generator.py)
        output = unicodedata.normalize("NFC", raw_output.strip())

        # Kiểm tra danh xưng trung tính (chỉ cờ đỏ nếu có từ suy đoán giới tính)
        GENDERED_WORDS = {"anh ơi", "chị ơi", "kính gửi anh", "kính gửi chị",
                          "kính gửi ông", "kính gửi bà"}
        output_lower = output.lower()
        gendered = any(w in output_lower for w in GENDERED_WORDS)

        print(f"{'─'*60}")
        print(f"  {case['label']}")
        print(f"  Template : {case['template_type']}")
        print(f"  Kênh     : email")
        print(f"  Unicode  : NFC ✓  |  Danh xưng trung tính: {'✓' if not gendered else '✗'}")
        print(f"{'─'*60}")
        print()
        print(output)
        print()

    print(f"{divider}")
    print("  Lưu ý: Đây là bản NHÁP để nhân viên rà soát.")
    print("         Không gửi tự động. Dữ liệu trên là giả.")
    print(f"{divider}\n")


if __name__ == "__main__":
    asyncio.run(run_demo())
