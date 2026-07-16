import anthropic

from curio.config import MATERIALIZER_MODEL, MAX_TOKENS
from curio.errors import MaterializeFailed, TopicRefused
from curio.models import LadderSpec, Rung

MATERIALIZER_SYSTEM = """You write one multiple-choice question for an
exam-prep game, at an exact difficulty tier.

You will be given the full ladder so you can see what the tiers below and
above yours test. Pitch your question strictly between its neighbours: harder
than the tier below, easier than the tier above. Getting this pitch right
matters more than writing a clever question.

Rules:
- Exactly four options. Exactly one is correct.
- Distractors must be plausible to someone who half-knows the material.
  An option nobody would pick is a wasted option and makes the tier easier
  than it is labelled.
- The stem must be self-contained. No "as discussed above", no preamble,
  no "Which of the following".
- The explanation is one or two sentences on why the correct answer is
  correct. It is shown after the player answers, and it is the only teaching
  in the game — make it earn its place.
- Never write a trick question. Difficulty comes from the material being
  hard, not from the wording being slippery.
"""

USER_TEMPLATE = """Topic: {topic}

Full ladder:
{ladder}

Write the question for tier {tier_index}: {focus}
"""


def materialize(
    spec: LadderSpec,
    tier_index: int,
    client: anthropic.Anthropic,
) -> Rung:
    """Produce one Rung at the given tier. Raises MaterializeFailed."""
    tier = next((t for t in spec.tiers if t.index == tier_index), None)
    if tier is None:
        raise MaterializeFailed(tier_index, "no such tier in spec")

    ladder = "\n".join(f"  tier {t.index}: {t.focus}" for t in spec.tiers)
    prompt = USER_TEMPLATE.format(
        topic=spec.topic, ladder=ladder, tier_index=tier_index, focus=tier.focus
    )

    response = client.messages.parse(
        model=MATERIALIZER_MODEL,
        max_tokens=MAX_TOKENS,
        system=MATERIALIZER_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
        output_format=Rung,
    )

    if response.stop_reason == "refusal":
        raise TopicRefused(spec.topic, category=getattr(response.stop_details, "category", None))

    rung = response.parsed_output
    if rung is None:
        raise MaterializeFailed(tier_index, "no parsed output")

    # The model occasionally echoes the wrong tier index. We know which tier we
    # asked for; our request is the source of truth.
    if rung.tier_index != tier_index:
        rung = rung.model_copy(update={"tier_index": tier_index})

    return rung
