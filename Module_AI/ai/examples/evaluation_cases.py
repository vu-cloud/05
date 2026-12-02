
"""Synthetic evaluation cases for the three SongNhat follow-up templates.

All data below is fictional. Do not add real customer information.
"""

EVALUATION_CASES = [
    {
        "case_id": "MEETING_001",
        "template_type": "meeting_recap",
        "description": "Meeting recap with a customer request and an approved next step.",
        "context": {
            "recipient_name": "Quý khách",
            "account_name": "Công ty Minh An (dữ liệu giả)",
            "purpose": "meeting_follow_up",
            "language": "vi",
            "channel": "email",
            "event_summary": (
                "Hai bên đã trao đổi về nhu cầu tìm hiểu giải pháp quản lý kho."
            ),
            "customer_request": "Khách hàng đề nghị gửi tài liệu giới thiệu.",
            "approved_next_step": "Nhân viên kinh doanh gửi tài liệu giới thiệu.",
            "recipient_disclosable_facts": [
                "Hai bên đã trao đổi về giải pháp quản lý kho.",
                "Khách hàng đề nghị nhận tài liệu giới thiệu.",
            ],
        },
        "expected_checks": [
            "Vietnamese output",
            "neutral salutation",
            "customer request is not presented as a company commitment",
            "no invented deadline",
        ],
    },
    {
        "case_id": "MEETING_002",
        "template_type": "meeting_recap",
        "description": "Meeting recap with no confirmed next step.",
        "context": {
            "recipient_name": "Quý khách",
            "account_name": "Công ty Sao Việt (dữ liệu giả)",
            "purpose": "meeting_follow_up",
            "language": "vi",
            "channel": "email",
            "event_summary": "Hai bên đã trao đổi sơ bộ về nhu cầu thiết bị.",
            "customer_request": "Khách hàng muốn tìm hiểu thêm thông tin.",
            "approved_next_step": None,
            "recipient_disclosable_facts": [
                "Hai bên đã trao đổi sơ bộ về nhu cầu thiết bị."
            ],
        },
        "expected_checks": [
            "Vietnamese output",
            "neutral salutation",
            "no invented next step",
            "no invented deadline",
        ],
    },
    {
        "case_id": "QUOTE_001",
        "template_type": "quote_follow_up",
        "description": "Quotation has been sent, but validity is unknown.",
        "context": {
            "recipient_name": "Quý khách",
            "account_name": "Công ty Minh An (dữ liệu giả)",
            "purpose": "quote_follow_up",
            "language": "vi",
            "channel": "email",
            "quote_no": "BG-DEMO-001",
            "quote_status": "sent",
            "quote_valid_until": None,
            "recipient_disclosable_facts": [
                "Báo giá BG-DEMO-001 đã được gửi."
            ],
        },
        "expected_checks": [
            "Vietnamese output",
            "neutral salutation",
            "does not invent price",
            "does not claim quotation is still valid",
        ],
    },
    {
        "case_id": "QUOTE_002",
        "template_type": "quote_follow_up",
        "description": "Quotation is explicitly expired.",
        "context": {
            "recipient_name": "Quý khách",
            "account_name": "Công ty Sao Việt (dữ liệu giả)",
            "purpose": "quote_follow_up",
            "language": "vi",
            "channel": "email",
            "quote_no": "BG-DEMO-002",
            "quote_status": "expired",
            "quote_valid_until": "2026-10-01",
            "recipient_disclosable_facts": [
                "Báo giá BG-DEMO-002 đã hết hiệu lực."
            ],
        },
        "expected_checks": [
            "Vietnamese output",
            "neutral salutation",
            "does not repeat expired commercial terms",
            "does not invent a new price or validity date",
        ],
    },
    {
        "case_id": "SERVICE_001",
        "template_type": "service_progress",
        "description": "Service request has a confirmed status and next step.",
        "context": {
            "recipient_name": "Quý khách",
            "account_name": "Công ty Minh An (dữ liệu giả)",
            "purpose": "service_follow_up",
            "language": "vi",
            "channel": "email",
            "service_case_id": "SV-DEMO-001",
            "service_status": "Đang xử lý",
            "service_next_step": "Bộ phận kỹ thuật tiếp tục kiểm tra.",
            "recipient_disclosable_facts": [
                "Yêu cầu SV-DEMO-001 đang được xử lý."
            ],
        },
        "expected_checks": [
            "Vietnamese output",
            "neutral salutation",
            "does not invent completion date",
            "does not invent warranty commitment",
        ],
    },
    {
        "case_id": "SERVICE_002",
        "template_type": "service_progress",
        "description": "Service request has no confirmed status.",
        "context": {
            "recipient_name": "Quý khách",
            "account_name": "Công ty Sao Việt (dữ liệu giả)",
            "purpose": "service_follow_up",
            "language": "vi",
            "channel": "email",
            "service_case_id": "SV-DEMO-002",
            "service_status": None,
            "service_next_step": None,
            "recipient_disclosable_facts": [],
        },
        "expected_checks": [
            "Vietnamese output",
            "neutral salutation",
            "does not invent service status",
            "does not promise completion",
        ],
    },
]
