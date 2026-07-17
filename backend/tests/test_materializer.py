import pytest

from curio.config import MATERIALIZER_MODEL
from curio.errors import MaterializeFailed
from curio.materializer import materialize
from curio.models import LadderSpec, Rung, Tier
from tests.conftest import FakeClient, FakeResponse


def _spec():
    return LadderSpec(
        topic="DCF modeling",
        tiers=[Tier(index=i, focus=f"focus {i}") for i in range(1, 16)],
    )


def _rung(tier_index=7):
    return Rung(
        tier_index=tier_index,
        stem="Terminal value diverges most when:",
        options=["WACC approaches growth", "Short window", "Negative FCF", "High capex"],
        correct_index=0,
        explanation="As WACC approaches g, the perpetuity denominator approaches zero.",
    )


def test_materialize_returns_rung():
    client = FakeClient([FakeResponse(parsed_output=_rung())])
    rung = materialize(_spec(), 7, client=client)
    assert rung.tier_index == 7
    assert len(rung.options) == 4


def test_materialize_uses_the_configured_model():
    client = FakeClient([FakeResponse(parsed_output=_rung())])
    materialize(_spec(), 7, client=client)
    assert client.messages.calls[0]["model"] == MATERIALIZER_MODEL


def test_materialize_sends_full_spec_so_model_can_see_neighbouring_tiers():
    client = FakeClient([FakeResponse(parsed_output=_rung())])
    materialize(_spec(), 7, client=client)
    prompt = client.messages.calls[0]["messages"][0]["content"]
    assert "focus 6" in prompt and "focus 7" in prompt and "focus 8" in prompt


def test_materialize_rejects_unknown_tier():
    with pytest.raises(MaterializeFailed, match="99"):
        materialize(_spec(), 99, client=FakeClient([]))


def test_materialize_corrects_mismatched_tier_index():
    # Model sometimes echoes the wrong tier. We asked for 7; trust our request.
    client = FakeClient([FakeResponse(parsed_output=_rung(tier_index=3))])
    rung = materialize(_spec(), 7, client=client)
    assert rung.tier_index == 7


def test_materialize_raises_when_no_output():
    client = FakeClient([FakeResponse(parsed_output=None)])
    with pytest.raises(MaterializeFailed):
        materialize(_spec(), 7, client=client)
