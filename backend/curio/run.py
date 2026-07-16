from dataclasses import dataclass
from typing import Literal, Protocol

from curio.config import PERCENTILE_MIN_RUNS


class RunStore(Protocol):
    def depths_for_topic(self, topic: str) -> list[int]: ...


@dataclass(frozen=True)
class Standing:
    """How this run compares to others. Never fabricated."""

    kind: Literal["percentile", "first_climber"]
    value: int | None


def score_for(depth: int) -> int:
    """Score is simply how deep you climbed. One number, easy to brag about."""
    return depth


def standing_for(topic: str, depth: int, store: RunStore) -> Standing:
    """Real percentile, or honest first-climber framing when data is thin."""
    prior = store.depths_for_topic(topic)
    if len(prior) < PERCENTILE_MIN_RUNS:
        # A percentile computed from two runs is a lie printed on a share card.
        return Standing(kind="first_climber", value=None)
    beaten = sum(1 for d in prior if d < depth)
    return Standing(kind="percentile", value=round(100 * beaten / len(prior)))
