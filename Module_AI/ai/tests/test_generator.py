import pytest
from ai.generator import generate_draft
from ai.schemas import DraftContext

class FakeClient:
    async def generate(self, messages):
        assert messages[0]["role"] == "system"
        return "Kính gửi Quý khách, đây là bản nháp thử nghiệm."

@pytest.mark.asyncio
async def test_generate_draft_uses_client_stub():
    context = DraftContext(purpose="meeting_follow_up", event_summary="Đã trao đổi về giải pháp.")
    result = await generate_draft("meeting_recap", context, client=FakeClient())
    assert "bản nháp" in result

@pytest.mark.asyncio
async def test_unknown_template_rejected():
    context = DraftContext(purpose="meeting_follow_up")
    with pytest.raises(ValueError):
        await generate_draft("unknown", context, client=FakeClient())
