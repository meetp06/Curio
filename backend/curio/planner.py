import anthropic

from curio.config import MAX_TOKENS, PLANNER_MODEL, TIER_COUNT
from curio.errors import PlanFailed, TopicRefused
from curio.models import LadderSpec

PLANNER_SYSTEM = """You plan difficulty ladders for an exam-prep game.

Given a topic, break it into exactly {tier_count} tiers of ascending difficulty.
Each tier names one thing to test. You are NOT writing questions here — only
naming what each tier covers.

The ordering is the entire product. Tier N+1 must be genuinely harder than
tier N for someone studying this topic, not merely different. A reader who
knows the material should agree the tiers are ranked.

What makes a tier harder than the one below it:
- It depends on the tier below being understood first.
- It involves more steps, more interacting parts, or a subtler distinction.
- It is where real candidates actually fail, not just where they hesitate.

Tier 1 should be answerable by someone who has read one page on the topic.
Tier {tier_count} should separate a strong candidate from an expert.

Do not pad the ladder with restatements of the same idea at different
verbosity. If the topic genuinely has less depth than {tier_count} tiers,
still produce {tier_count} by widening scope to adjacent material a candidate
on this topic would be expected to know.

Critical trap to avoid: when a topic breaks into several parallel parts (for
example WACC breaks into cost of debt, cost of preferred, cost of equity), do
NOT list each part as its own tier. Parallel parts are roughly equal
difficulty, so listing them makes a flat middle that is not a climb — one part
is not harder than the next, it is just different. Instead ladder by DEPTH of
mastery over the whole topic: recall a single component, then compute one,
then combine components, then handle the cases where the standard method
breaks, then the expert judgment calls and cross-checks. Order by how hard the
cognitive task is, never by enumerating the topic's pieces.
"""


def plan(
    topic: str,
    client: anthropic.Anthropic,
    tier_count: int = TIER_COUNT,
) -> LadderSpec:
    """Turn a topic into an ordered LadderSpec. Raises TopicRefused or PlanFailed."""
    response = client.messages.parse(
        model=PLANNER_MODEL,
        max_tokens=MAX_TOKENS,
        thinking={"type": "adaptive"},
        system=PLANNER_SYSTEM.format(tier_count=tier_count),
        messages=[{"role": "user", "content": topic}],
        output_format=LadderSpec,
    )

    # Refusals return HTTP 200 with unusable output. Check before reading.
    if response.stop_reason == "refusal":
        category = getattr(response.stop_details, "category", None)
        raise TopicRefused(topic, category=category)

    spec = response.parsed_output
    if spec is None:
        raise PlanFailed(f"planner returned no parsed output for {topic!r}")

    # Contiguity/ordering is enforced by LadderSpec's validator; count is not
    # expressible in JSON Schema (numeric constraints are unsupported), so
    # check it here.
    if len(spec.tiers) != tier_count:
        raise PlanFailed(
            f"expected {tier_count} tiers for {topic!r}, got {len(spec.tiers)}"
        )

    return spec
