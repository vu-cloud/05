
import pytest

from ai.prompt_templates import COMMON_RULES, TEMPLATES, build_messages
from ai.examples.evaluation_cases import EVALUATION_CASES


@pytest.mark.parametrize(
    "required_rule",
    [
        "Không tự suy diễn",
        "Không đưa ghi chú nội bộ",
        "Dùng lời chào trung tính",
        "Phân biệt rõ yêu cầu của khách hàng",
        "Chỉ tạo bản nháp",
        "tiếng Việt Unicode",
    ],
)
def test_common_prompt_contains_safety_rules(required_rule):
    """The shared system prompt must contain the core safety rules."""
    assert required_rule in COMMON_RULES


@pytest.mark.parametrize(
    "template_type",
    [
        "meeting_recap",
        "quote_follow_up",
        "service_progress",
    ],
)
def test_each_template_has_purpose_and_task(template_type):
    """Each use case must have both a purpose and a task instruction."""
    template = TEMPLATES[template_type]

    assert template["purpose"].strip()
    assert template["task"].strip()


@pytest.mark.parametrize("case", EVALUATION_CASES)
def test_evaluation_case_builds_valid_messages(case):
    """Every synthetic evaluation case must build a valid prompt."""
    messages = build_messages(
        case["template_type"],
        case["context"],
    )

    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"

    # Confirm the evaluation case's context is included in the user prompt.
    assert case["context"]["purpose"] in messages[1]["content"]


def test_quote_template_warns_about_expired_quotation():
    task = TEMPLATES["quote_follow_up"]["task"]

    assert "hết hạn" in task
    assert "không xác định được hiệu lực" in task


def test_meeting_template_does_not_turn_customer_request_into_commitment():
    task = TEMPLATES["meeting_recap"]["task"]

    assert "không biến thành cam kết" in task


def test_service_template_does_not_invent_completion_promise():
    task = TEMPLATES["service_progress"]["task"]

    assert "Không hứa ngày hoàn tất" in task
