"""Synthetic examples only; do not put real customer data in this file."""

MEETING_RECAP = {
    "recipient_name": "Quý khách",
    "account_name": "Công ty ABC (dữ liệu giả)",
    "purpose": "meeting_follow_up",
    "language": "vi",
    "channel": "email",
    "event_summary": "Khách hàng trao đổi về nhu cầu tìm hiểu giải pháp quản lý kho.",
    "customer_request": "Khách hàng đề nghị gửi tài liệu giới thiệu.",
    "approved_next_step": "Nhân viên kinh doanh gửi tài liệu giới thiệu.",
    "recipient_disclosable_facts": [
        "Cuộc họp đã diễn ra.",
        "Khách hàng đề nghị nhận tài liệu giới thiệu."
    ]
}

QUOTE_FOLLOW_UP = {
    "recipient_name": "Quý khách",
    "account_name": "Công ty ABC (dữ liệu giả)",
    "purpose": "quote_follow_up",
    "language": "vi",
    "channel": "email",
    "quote_no": "BG-DEMO-001",
    "quote_status": "sent",
    "quote_valid_until": None,
    "recipient_disclosable_facts": [
        "Báo giá BG-DEMO-001 đã được gửi."
    ]
}

SERVICE_PROGRESS = {
    "recipient_name": "Quý khách",
    "account_name": "Công ty ABC (dữ liệu giả)",
    "purpose": "service_follow_up",
    "language": "vi",
    "channel": "email",
    "service_case_id": "SV-DEMO-001",
    "service_status": "Đang xử lý",
    "service_next_step": "Bộ phận kỹ thuật tiếp tục kiểm tra.",
    "recipient_disclosable_facts": [
        "Yêu cầu SV-DEMO-001 đang được xử lý."
    ]
}
