# backend/tests/test_latency.py
"""The 30-second bar, measured against the real API.

Run: pytest tests/test_latency.py -v -m latency
Skipped by default — costs real money and needs ANTHROPIC_API_KEY.
"""
import os
import time

import anthropic
import pytest

from curio.materializer import materialize
from curio.planner import plan

pytestmark = pytest.mark.skipif(
    not os.getenv("ANTHROPIC_API_KEY"), reason="needs a live API key"
)

BUDGET_SECONDS = 30.0


@pytest.mark.latency
@pytest.mark.parametrize("topic", ["DCF modeling", "Kubernetes scheduling", "the cardiac cycle"])
def test_cold_topic_is_playable_within_the_bar(topic):
    client = anthropic.Anthropic()
    started = time.monotonic()

    spec = plan(topic, client=client)
    rung = materialize(spec, 1, client=client)

    elapsed = time.monotonic() - started
    assert rung.tier_index == 1
    assert elapsed < BUDGET_SECONDS, (
        f"{topic!r} took {elapsed:.1f}s to first rung, budget is {BUDGET_SECONDS}s. "
        f"Levers, in order: drop thinking on the materializer "
        f"(thinking={{'type': 'disabled'}}), then lower planner effort "
        f"(output_config={{'effort': 'medium'}}), then shrink TIER_COUNT."
    )
