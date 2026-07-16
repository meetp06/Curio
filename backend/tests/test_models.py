import pytest
from pydantic import ValidationError

from curio.models import LadderSpec, Rung, Tier


def test_tier_holds_index_and_focus():
    tier = Tier(index=7, focus="terminal value assumptions")
    assert tier.index == 7
    assert tier.focus == "terminal value assumptions"


def test_ladder_spec_holds_ordered_tiers():
    spec = LadderSpec(
        topic="DCF modeling",
        tiers=[Tier(index=i, focus=f"tier {i}") for i in range(1, 16)],
    )
    assert len(spec.tiers) == 15
    assert [t.index for t in spec.tiers] == list(range(1, 16))


def test_rung_requires_four_options():
    rung = Rung(
        tier_index=1,
        stem="What does DCF stand for?",
        options=["Discounted Cash Flow", "Direct Cash Flow", "Deferred Cost Forecast", "Debt Coverage Factor"],
        correct_index=0,
        explanation="DCF is Discounted Cash Flow.",
    )
    assert len(rung.options) == 4
    assert rung.options[rung.correct_index] == "Discounted Cash Flow"


def test_rung_rejects_out_of_range_correct_index():
    with pytest.raises(ValidationError):
        Rung(
            tier_index=1,
            stem="q",
            options=["a", "b", "c", "d"],
            correct_index=4,
            explanation="e",
        )


def test_rung_rejects_duplicate_options():
    with pytest.raises(ValidationError):
        Rung(
            tier_index=1,
            stem="q",
            options=["a", "a", "c", "d"],
            correct_index=0,
            explanation="e",
        )


def test_ladder_spec_rejects_indices_out_of_order():
    with pytest.raises(ValidationError):
        LadderSpec(
            topic="test",
            tiers=[Tier(index=1, focus="tier 1"), Tier(index=3, focus="tier 3"), Tier(index=2, focus="tier 2")],
        )


def test_ladder_spec_rejects_indices_with_gap():
    with pytest.raises(ValidationError):
        LadderSpec(
            topic="test",
            tiers=[Tier(index=1, focus="tier 1"), Tier(index=2, focus="tier 2"), Tier(index=4, focus="tier 4")],
        )


def test_ladder_spec_rejects_duplicate_indices():
    with pytest.raises(ValidationError):
        LadderSpec(
            topic="test",
            tiers=[Tier(index=1, focus="tier 1"), Tier(index=2, focus="tier 2"), Tier(index=2, focus="tier 2 again")],
        )


def test_ladder_spec_rejects_indices_not_starting_at_one():
    with pytest.raises(ValidationError):
        LadderSpec(
            topic="test",
            tiers=[Tier(index=0, focus="tier 0"), Tier(index=1, focus="tier 1"), Tier(index=2, focus="tier 2")],
        )
