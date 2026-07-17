import pytest

from curio.config import PLANNER_MODEL
from curio.errors import PlanFailed, TopicRefused
from curio.models import LadderSpec, Tier
from curio.planner import plan
from tests.conftest import FakeClient, FakeResponse


def _spec(topic="DCF modeling", n=15):
    return LadderSpec(
        topic=topic,
        tiers=[Tier(index=i, focus=f"focus {i}") for i in range(1, n + 1)],
    )


def test_plan_returns_spec_from_model():
    client = FakeClient([FakeResponse(parsed_output=_spec())])
    result = plan("DCF modeling", client=client)
    assert result.topic == "DCF modeling"
    assert len(result.tiers) == 15


def test_plan_uses_configured_model_and_adaptive_thinking():
    client = FakeClient([FakeResponse(parsed_output=_spec())])
    plan("DCF modeling", client=client)
    call = client.messages.calls[0]
    assert call["model"] == PLANNER_MODEL
    # The planner always sends adaptive thinking; the Groq client ignores it,
    # the Anthropic client honors it. Either way the planner's contract holds.
    assert call["thinking"] == {"type": "adaptive"}
    assert call["output_format"] is LadderSpec


def test_plan_raises_on_refusal_without_reading_output():
    # parsed_output is None on refusal — reading it unguarded would crash.
    client = FakeClient([FakeResponse(parsed_output=None, stop_reason="refusal")])
    with pytest.raises(TopicRefused):
        plan("how to synthesize sarin", client=client)


def test_plan_raises_when_tier_count_is_wrong():
    client = FakeClient([FakeResponse(parsed_output=_spec(n=9))])
    with pytest.raises(PlanFailed, match="9"):
        plan("DCF modeling", client=client)
