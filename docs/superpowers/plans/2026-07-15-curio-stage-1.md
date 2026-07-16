# Curio Stage 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship the generation engine, one escalating-ladder game mode, and a shareable brain card, so a stranger can type an exam topic and be playing within 30 seconds.

**Architecture:** Plan-then-materialize. One Opus 4.8 call turns a topic into a `LadderSpec` (~15 ordered difficulty tiers, no questions). Sonnet 5 materializes individual `Rung`s from that spec just-in-time, staying two rungs ahead of the player. Qdrant caches specs for reuse; Postgres stores runs for scoring and retention.

**Tech Stack:** Python 3.14, FastAPI, Pydantic, Anthropic Python SDK, Qdrant, Postgres, Next.js/TypeScript, Docker Compose.

**Spec:** `docs/superpowers/specs/2026-07-15-curio-design.md`

## Global Constraints

Every task's requirements implicitly include this section.

- **Models are fixed:** planner uses `claude-opus-4-8`; materializer uses `claude-opus-4-8`. Never substitute. These exact ID strings are complete — never append date suffixes.
- **Structured output only.** Both LLM units call `client.messages.parse(..., output_format=<PydanticModel>)` and read `response.parsed_output`. Never parse prose. Never regex model output.
- **Always check `response.stop_reason == "refusal"` before reading `parsed_output`.** Refusals return HTTP 200 with unusable output. An unguarded read crashes.
- **JSON Schema limits:** numerical/string constraints (`minimum`, `maxLength`, `min_items`) are NOT supported by structured outputs. The Python SDK strips them and validates client-side. Do not rely on them for model-side enforcement — validate explicitly in Python.
- **No prompt caching in Stage 1.** A ~300-token `LadderSpec` is below the 1024–4096-token minimum cacheable prefix and will silently not cache. Revisit at Stage 2 with real volume.
- **`max_tokens=16000`** for all non-streaming calls (keeps under SDK HTTP timeouts).
- **The anthropic client is injected**, never constructed inside a unit. This is what makes `planner` and `materializer` testable without network calls.
- **Tier indices are 1-based.** Tier 1 is easiest. Tier 15 is hardest.
- **`TIER_COUNT = 15`**, defined once in `curio/config.py`, imported everywhere.

---

## File Structure

```
docker-compose.yml              # postgres + qdrant
backend/
  pyproject.toml
  curio/
    __init__.py
    config.py                   # TIER_COUNT, model IDs, thresholds
    models.py                   # Tier, LadderSpec, Rung, RunState — pure Pydantic
    errors.py                   # TopicRefused, PlanFailed, MaterializeFailed
    planner.py                  # topic -> LadderSpec        (Opus 4.8)
    materializer.py             # (spec, tier) -> Rung       (Sonnet 5)
    library.py                  # Qdrant spec cache
    db.py                       # Postgres schema + queries
    run.py                      # scoring + honest standing (pure)
    buffer.py                   # stay-two-ahead prefetch
    runner.py                   # orchestration + per-run generation budget
    card.py                     # run -> share image
    api.py                      # FastAPI routes
  tests/
    conftest.py                 # fake anthropic client
    test_models.py
    test_planner.py
    test_materializer.py
    test_library.py
    test_run.py
    test_buffer.py
    test_runner.py
    test_api.py
    test_latency.py             # the 30-second bar
  evals/
    seed_topics.py              # 20 beachhead topics
    run_eval.py                 # generate ladders -> JSONL
    grade.py                    # CLI grading harness
frontend/
  app/
    page.tsx                    # prompt screen
    play/[runId]/page.tsx       # ladder screen
    r/[runId]/page.tsx          # result + card + share landing
  lib/api.ts
```

`planner.py` and `materializer.py` import only `models`, `errors`, `config`, and `anthropic` — no database, no cache, no HTTP. They are the two units whose output quality decides the product; isolation is what makes quality iteration fast.

---

## Task 1: Scaffold, config, and schemas

**Files:**
- Create: `docker-compose.yml`
- Create: `backend/pyproject.toml`
- Create: `backend/curio/__init__.py`
- Create: `backend/curio/config.py`
- Create: `backend/curio/errors.py`
- Create: `backend/curio/models.py`
- Test: `backend/tests/test_models.py`

**Interfaces:**
- Consumes: nothing (first task)
- Produces: `Tier(index: int, focus: str)`, `LadderSpec(topic: str, tiers: list[Tier])`, `Rung(tier_index: int, stem: str, options: list[str], correct_index: int, explanation: str)`, `TIER_COUNT: int = 15`, `PLANNER_MODEL: str`, `MATERIALIZER_MODEL: str`, exceptions `TopicRefused`, `PlanFailed`, `MaterializeFailed`

- [ ] **Step 1: Create the compose file**

```yaml
# docker-compose.yml
services:
  postgres:
    image: postgres:17
    environment:
      POSTGRES_USER: curio
      POSTGRES_PASSWORD: curio
      POSTGRES_DB: curio
    ports: ["5432:5432"]
  qdrant:
    image: qdrant/qdrant:latest
    ports: ["6333:6333"]
```

- [ ] **Step 2: Create the Python project**

```toml
# backend/pyproject.toml
[project]
name = "curio"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "anthropic>=0.69",
    "fastapi>=0.115",
    "uvicorn>=0.32",
    "pydantic>=2.9",
    "qdrant-client>=1.12",
    "fastembed>=0.4",
    "psycopg[binary]>=3.2",
    "pillow>=11.0",
]

[project.optional-dependencies]
dev = ["pytest>=8.3", "pytest-asyncio>=0.24", "httpx>=0.27"]

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
```

- [ ] **Step 3: Create config**

```python
# backend/curio/config.py
TIER_COUNT = 15

PLANNER_MODEL = "claude-opus-4-8"
MATERIALIZER_MODEL = "claude-opus-4-8"

MAX_TOKENS = 16000

# Buffer: materialize N+2 when the player reaches N.
BUFFER_AHEAD = 2
# Hard cap on waiting for an in-flight rung before ending the run.
RUNG_WAIT_SECONDS = 3.0

# Percentile is fabricated below this many runs on a topic — show
# first-climber framing instead.
PERCENTILE_MIN_RUNS = 20

# Start strict. Loosen only while eval correctness holds.
# A false reuse is worse than a cache miss.
LIBRARY_COSINE_THRESHOLD = 0.95

# Local embedding model for topic similarity. Runs in-process via fastembed —
# no API call, so it stays out of the 30-second budget. Output is 384-dim;
# VECTOR_SIZE in library.py must match.
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
```

- [ ] **Step 4: Create errors**

```python
# backend/curio/errors.py
class CurioError(Exception):
    """Base for all Curio domain errors."""


class TopicRefused(CurioError):
    """Claude declined the topic. Surface honestly; do not fake a lesson."""

    def __init__(self, topic: str, category: str | None = None):
        self.topic = topic
        self.category = category
        super().__init__(f"Topic refused: {topic!r} (category={category})")


class PlanFailed(CurioError):
    """Planner could not produce a valid LadderSpec. Real failure."""


class MaterializeFailed(CurioError):
    """Materializer could not produce a valid Rung. Skip the tier."""

    def __init__(self, tier_index: int, reason: str):
        self.tier_index = tier_index
        super().__init__(f"Tier {tier_index} failed: {reason}")
```

- [ ] **Step 5: Write the failing schema tests**

```python
# backend/tests/test_models.py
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
```

- [ ] **Step 6: Run tests to verify they fail**

Run: `cd backend && pytest tests/test_models.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'curio.models'`

- [ ] **Step 7: Implement the models**

Note: `Field(description=...)` text is sent to the model as part of the JSON Schema and materially improves output quality. It is not a comment — write it for Claude.

```python
# backend/curio/models.py
from pydantic import BaseModel, Field, model_validator


class Tier(BaseModel):
    """One rung of difficulty in a ladder. Carries no question yet."""

    index: int = Field(description="1-based difficulty rank. 1 is easiest.")
    focus: str = Field(
        description="One line naming exactly what this tier tests, e.g. "
        "'terminal value: exit multiple vs perpetuity growth'."
    )


class LadderSpec(BaseModel):
    """The plan for a ladder: ordered difficulty tiers, no questions."""

    topic: str = Field(description="The topic as the player phrased it.")
    tiers: list[Tier] = Field(
        description="Difficulty tiers in ascending order of difficulty."
    )

    @model_validator(mode="after")
    def tiers_are_contiguous_and_ordered(self):
        indices = [t.index for t in self.tiers]
        if indices != list(range(1, len(indices) + 1)):
            raise ValueError(f"tier indices must be 1..N in order, got {indices}")
        return self


class Rung(BaseModel):
    """A single playable question at one tier."""

    tier_index: int = Field(description="Which tier this question tests.")
    stem: str = Field(description="The question. Self-contained, no preamble.")
    options: list[str] = Field(
        description="Exactly four answer options. Distractors must be "
        "plausible to someone who half-knows the material."
    )
    correct_index: int = Field(description="0-based index of the correct option.")
    explanation: str = Field(
        description="One or two sentences on why the correct answer is correct. "
        "Shown after the player answers."
    )

    @model_validator(mode="after")
    def options_are_four_and_distinct(self):
        if len(self.options) != 4:
            raise ValueError(f"expected 4 options, got {len(self.options)}")
        if len(set(self.options)) != 4:
            raise ValueError(f"options must be distinct, got {self.options}")
        if not 0 <= self.correct_index < 4:
            raise ValueError(f"correct_index must be 0..3, got {self.correct_index}")
        return self
```

- [ ] **Step 8: Run tests to verify they pass**

Run: `cd backend && pytest tests/test_models.py -v`
Expected: PASS, 5 passed

- [ ] **Step 9: Commit**

```bash
git add docker-compose.yml backend/pyproject.toml backend/curio/ backend/tests/test_models.py
git commit -m "feat: scaffold Curio backend with ladder schemas"
```

---

## Task 2: Planner (topic -> LadderSpec)

**Files:**
- Create: `backend/curio/planner.py`
- Create: `backend/tests/conftest.py`
- Test: `backend/tests/test_planner.py`

**Interfaces:**
- Consumes: `LadderSpec`, `Tier` from `curio.models`; `TopicRefused`, `PlanFailed` from `curio.errors`; `PLANNER_MODEL`, `TIER_COUNT`, `MAX_TOKENS` from `curio.config`
- Produces: `plan(topic: str, client: anthropic.Anthropic, tier_count: int = TIER_COUNT) -> LadderSpec`

- [ ] **Step 1: Write the fake client fixture**

```python
# backend/tests/conftest.py
from dataclasses import dataclass
from typing import Any

import pytest


@dataclass
class FakeResponse:
    parsed_output: Any
    stop_reason: str = "end_turn"
    stop_details: Any = None


class FakeMessages:
    def __init__(self, responses: list[FakeResponse]):
        self._responses = list(responses)
        self.calls: list[dict] = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        if not self._responses:
            raise AssertionError("FakeClient ran out of queued responses")
        return self._responses.pop(0)


class FakeClient:
    """Stands in for anthropic.Anthropic. Records calls, returns queued responses."""

    def __init__(self, responses: list[FakeResponse]):
        self.messages = FakeMessages(responses)


@pytest.fixture
def fake_client():
    return FakeClient
```

- [ ] **Step 2: Write the failing planner tests**

```python
# backend/tests/test_planner.py
import pytest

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


def test_plan_uses_opus_and_adaptive_thinking():
    client = FakeClient([FakeResponse(parsed_output=_spec())])
    plan("DCF modeling", client=client)
    call = client.messages.calls[0]
    assert call["model"] == "claude-opus-4-8"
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
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `cd backend && pytest tests/test_planner.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'curio.planner'`

- [ ] **Step 4: Implement the planner**

The system prompt is the highest-leverage text in this codebase — monotonicity is what the whole mode rests on. It states the ordering requirement explicitly rather than hoping the model infers it.

```python
# backend/curio/planner.py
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
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd backend && pytest tests/test_planner.py -v`
Expected: PASS, 4 passed

- [ ] **Step 6: Commit**

```bash
git add backend/curio/planner.py backend/tests/conftest.py backend/tests/test_planner.py
git commit -m "feat: add ladder planner"
```

---

## Task 3: Materializer (spec + tier -> Rung)

**Files:**
- Create: `backend/curio/materializer.py`
- Test: `backend/tests/test_materializer.py`

**Interfaces:**
- Consumes: `LadderSpec`, `Rung` from `curio.models`; `MaterializeFailed`, `TopicRefused` from `curio.errors`; `MATERIALIZER_MODEL`, `MAX_TOKENS` from `curio.config`
- Produces: `materialize(spec: LadderSpec, tier_index: int, client: anthropic.Anthropic) -> Rung`

- [ ] **Step 1: Write the failing materializer tests**

```python
# backend/tests/test_materializer.py
import pytest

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


def test_materialize_uses_sonnet():
    client = FakeClient([FakeResponse(parsed_output=_rung())])
    materialize(_spec(), 7, client=client)
    assert client.messages.calls[0]["model"] == "claude-opus-4-8"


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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && pytest tests/test_materializer.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'curio.materializer'`

- [ ] **Step 3: Implement the materializer**

The whole spec goes in the prompt, not just the target tier. The model needs to see tier 6 and tier 8 to pitch tier 7 between them — that is what keeps the ladder monotonic in practice rather than only on paper.

```python
# backend/curio/materializer.py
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && pytest tests/test_materializer.py -v`
Expected: PASS, 6 passed

- [ ] **Step 5: Commit**

```bash
git add backend/curio/materializer.py backend/tests/test_materializer.py
git commit -m "feat: add rung materializer"
```

---

## Task 4: Eval harness — THE GATE

**This task decides whether the product works. Do not start Task 5 until it passes.**

Unit tests cannot answer "is tier 12 harder than tier 7". Only a human reading real output can. If monotonicity does not hold, no frontend polish saves it — the score becomes a lie and the share card becomes a lie with it. Learning that from a script costs an afternoon; learning it from a stranger costs the launch.

**Files:**
- Create: `backend/evals/seed_topics.py`
- Create: `backend/evals/run_eval.py`
- Create: `backend/evals/grade.py`

**Interfaces:**
- Consumes: `plan` from `curio.planner`; `materialize` from `curio.materializer`
- Produces: `evals/out/ladders.jsonl` (generated ladders), `evals/out/grades.jsonl` (human grades)

- [ ] **Step 1: Write the seed topics**

Real beachhead topics — finance, tech, and med interview/cert material, chosen so a knowledgeable grader can actually check correctness.

```python
# backend/evals/seed_topics.py
SEED_TOPICS = [
    # Finance / IB interview
    "DCF modeling",
    "WACC calculation",
    "LBO modeling",
    "accretion dilution analysis",
    "options greeks",
    "bond duration and convexity",
    "comparable company analysis",
    # Tech / SWE interview
    "database indexing",
    "CAP theorem tradeoffs",
    "TCP congestion control",
    "Python's GIL",
    "consistent hashing",
    "SQL query optimization",
    # Med school / USMLE
    "organic chemistry SN1 vs SN2",
    "the cardiac cycle",
    "acid-base disorders",
    "beta blocker pharmacology",
    # Certification
    "AWS VPC networking",
    "Kubernetes scheduling",
    "OAuth 2.0 flows",
]
```

- [ ] **Step 2: Write the generator**

```python
# backend/evals/run_eval.py
"""Generate ladders for every seed topic and write them to JSONL for grading.

Usage: python -m evals.run_eval
Cost: ~20 Opus plan calls + 60 Sonnet materialize calls. A few dollars.
"""
import json
import pathlib
import time

import anthropic

from curio.materializer import materialize
from curio.planner import plan
from evals.seed_topics import SEED_TOPICS

OUT = pathlib.Path(__file__).parent / "out"
# Grade three widely-spaced tiers per topic. If 3/8/14 are correctly ordered,
# the ladder is ordered; grading all 15 costs 5x for little extra signal.
SAMPLE_TIERS = [3, 8, 14]


def main() -> None:
    OUT.mkdir(exist_ok=True)
    client = anthropic.Anthropic()
    path = OUT / "ladders.jsonl"

    with path.open("w") as f:
        for topic in SEED_TOPICS:
            print(f"planning: {topic}")
            started = time.monotonic()
            try:
                spec = plan(topic, client=client)
            except Exception as exc:
                print(f"  PLAN FAILED: {exc}")
                continue
            plan_seconds = time.monotonic() - started

            rungs = []
            for tier_index in SAMPLE_TIERS:
                try:
                    rung = materialize(spec, tier_index, client=client)
                    rungs.append(rung.model_dump())
                except Exception as exc:
                    print(f"  tier {tier_index} FAILED: {exc}")

            f.write(json.dumps({
                "topic": topic,
                "plan_seconds": round(plan_seconds, 2),
                "spec": spec.model_dump(),
                "rungs": rungs,
            }) + "\n")
            print(f"  ok ({plan_seconds:.1f}s to plan)")

    print(f"\nwrote {path}")
    print("now run: python -m evals.grade")


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Write the grading harness**

```python
# backend/evals/grade.py
"""Grade generated ladders by hand on the two axes that matter.

Usage: python -m evals.grade
"""
import json
import pathlib

OUT = pathlib.Path(__file__).parent / "out"


def ask(prompt: str) -> bool:
    while True:
        answer = input(f"{prompt} [y/n] ").strip().lower()
        if answer in ("y", "n"):
            return answer == "y"


def main() -> None:
    ladders = [json.loads(line) for line in (OUT / "ladders.jsonl").open()]
    grades = []

    for entry in ladders:
        print("\n" + "=" * 70)
        print(f"TOPIC: {entry['topic']}")
        print("=" * 70)

        print("\n--- LADDER ---")
        for tier in entry["spec"]["tiers"]:
            print(f"  {tier['index']:2d}. {tier['focus']}")

        monotonic = ask("\nIs each tier genuinely harder than the one below it?")

        rung_grades = []
        for rung in entry["rungs"]:
            print("\n--- TIER", rung["tier_index"], "---")
            print(rung["stem"])
            for i, opt in enumerate(rung["options"]):
                marker = "*" if i == rung["correct_index"] else " "
                print(f"  {marker} {chr(65 + i)}. {opt}")
            print(f"  explanation: {rung['explanation']}")

            correct = ask("Is the starred answer actually correct?")
            pitched = ask("Is this pitched at the right tier?")
            rung_grades.append({
                "tier_index": rung["tier_index"],
                "correct": correct,
                "pitched": pitched,
            })

        grades.append({
            "topic": entry["topic"],
            "monotonic": monotonic,
            "rungs": rung_grades,
        })

    with (OUT / "grades.jsonl").open("w") as f:
        for grade in grades:
            f.write(json.dumps(grade) + "\n")

    total_rungs = sum(len(g["rungs"]) for g in grades)
    correct = sum(r["correct"] for g in grades for r in g["rungs"])
    pitched = sum(r["pitched"] for g in grades for r in g["rungs"])
    monotonic = sum(g["monotonic"] for g in grades)

    print("\n" + "=" * 70)
    print("RESULTS")
    print("=" * 70)
    print(f"  monotonic ladders: {monotonic}/{len(grades)}")
    print(f"  correct answers:   {correct}/{total_rungs}")
    print(f"  correctly pitched: {pitched}/{total_rungs}")
    print()
    print("  GATE: monotonic >= 85% AND correct >= 95%")
    print("  Below that, fix the planner prompt before building anything else.")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run the eval**

Run: `cd backend && python -m evals.run_eval`
Expected: `evals/out/ladders.jsonl` with ~20 entries. Note the reported `plan_seconds` — if planning alone routinely exceeds ~20s, the 30-second bar is at risk and Task 11 will fail.

- [ ] **Step 5: Grade by hand**

Run: `cd backend && python -m evals.grade`

**Gate: monotonicity ≥ 85% and correctness ≥ 95%.**

If below: iterate on `PLANNER_SYSTEM` in `curio/planner.py` (for monotonicity) or `MATERIALIZER_SYSTEM` in `curio/materializer.py` (for correctness and pitch), re-run, re-grade. Do not proceed on a failing gate — everything downstream assumes the ladder means something.

- [ ] **Step 6: Commit**

```bash
git add backend/evals/
git commit -m "feat: add generation eval harness"
```

---

## Task 5: Library (Qdrant spec cache)

**Files:**
- Create: `backend/curio/library.py`
- Test: `backend/tests/test_library.py`

**Interfaces:**
- Consumes: `LadderSpec` from `curio.models`; `LIBRARY_COSINE_THRESHOLD` from `curio.config`
- Produces: `Library` class with `lookup(topic: str) -> LadderSpec | None` and `store(topic: str, spec: LadderSpec) -> None`; `normalize_topic(topic: str) -> str`

- [ ] **Step 1: Write the failing tests**

```python
# backend/tests/test_library.py
from curio.library import Library, normalize_topic
from curio.models import LadderSpec, Tier


def _spec(topic):
    return LadderSpec(
        topic=topic, tiers=[Tier(index=i, focus=f"f{i}") for i in range(1, 16)]
    )


class FakeVectorStore:
    """In-memory stand-in for Qdrant. Returns queued hits."""

    def __init__(self):
        self.records: list[tuple[str, LadderSpec]] = []
        self.next_score = 1.0

    def upsert(self, normalized: str, spec: LadderSpec) -> None:
        self.records.append((normalized, spec))

    def search(self, topic: str):
        if not self.records:
            return []
        normalized, spec = self.records[0]
        return [(self.next_score, normalized, spec)]


def test_normalize_topic_is_case_and_space_insensitive():
    assert normalize_topic("  DCF   Modeling ") == normalize_topic("dcf modeling")


def test_lookup_returns_none_on_empty_library():
    lib = Library(store=FakeVectorStore())
    assert lib.lookup("DCF modeling") is None


def test_lookup_returns_spec_on_strong_match():
    store = FakeVectorStore()
    lib = Library(store=store)
    lib.store("DCF modeling", _spec("DCF modeling"))
    store.next_score = 0.99
    assert lib.lookup("dcf modeling").topic == "DCF modeling"


def test_lookup_rejects_below_threshold():
    # Same topic text, so the normalized-text guard CANNOT fire — this
    # isolates the cosine threshold. Without it, deleting the threshold check
    # leaves every test in this file still passing.
    store = FakeVectorStore()
    lib = Library(store=store)
    lib.store("DCF modeling", _spec("DCF modeling"))
    store.next_score = 0.80
    assert lib.lookup("DCF modeling") is None


def test_lookup_rejects_high_score_when_normalized_text_differs():
    # The dangerous case: "DCF" embeds close to "DCF for banks" but serving
    # the banks ladder for a plain DCF request is subtly wrong.
    store = FakeVectorStore()
    lib = Library(store=store)
    lib.store("DCF for banks", _spec("DCF for banks"))
    store.next_score = 0.97
    assert lib.lookup("DCF modeling") is None
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && pytest tests/test_library.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'curio.library'`

- [ ] **Step 3: Implement the library**

The exact-normalized-text guard is deliberate belt-and-braces. Embeddings put "DCF modeling" and "DCF for banks" very close together; a false reuse serves wrong questions under a confident score, which is far worse than the one Opus call a cache miss costs.

```python
# backend/curio/library.py
import functools
import re

from curio.config import EMBED_MODEL, LIBRARY_COSINE_THRESHOLD
from curio.models import LadderSpec

_WHITESPACE = re.compile(r"\s+")


def normalize_topic(topic: str) -> str:
    """Case-fold and collapse whitespace so trivial variants share a spec."""
    return _WHITESPACE.sub(" ", topic.strip().lower())


class Library:
    """Reuses LadderSpecs across players. Backed by a vector store."""

    def __init__(self, store, threshold: float = LIBRARY_COSINE_THRESHOLD):
        self._store = store
        self._threshold = threshold

    def lookup(self, topic: str) -> LadderSpec | None:
        normalized = normalize_topic(topic)
        for score, stored_normalized, spec in self._store.search(topic):
            if score < self._threshold:
                continue
            # Vector proximity is not identity. "DCF modeling" and "DCF for
            # banks" embed close but are different ladders. Require the
            # normalized text to match exactly before reusing.
            if stored_normalized != normalized:
                continue
            return spec
        return None

    def store(self, topic: str, spec: LadderSpec) -> None:
        self._store.upsert(normalize_topic(topic), spec)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && pytest tests/test_library.py -v`
Expected: PASS, 5 passed

- [ ] **Step 5: Add the Qdrant-backed store**

```python
# append to backend/curio/library.py — imports belong at the top of the file
import uuid

from fastembed import TextEmbedding
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

COLLECTION = "ladder_specs"
# Must match EMBED_MODEL's output dimension. BAAI/bge-small-en-v1.5 is 384.
VECTOR_SIZE = 384


@functools.lru_cache(maxsize=1)
def _embedder() -> TextEmbedding:
    # Loaded once per process — construction downloads and initialises the
    # model, which is far too slow to do per request.
    return TextEmbedding(model_name=EMBED_MODEL)


def embed(text: str) -> list[float]:
    """Embed a normalized topic string. fastembed runs locally — no API call,
    so this stays out of the 30-second budget."""
    return next(iter(_embedder().embed([text]))).tolist()


class QdrantStore:
    """Qdrant-backed vector store. The embedder is injected so tests can fake it."""

    def __init__(self, client: QdrantClient, embed=embed):
        self._client = client
        self._embed = embed
        existing = {c.name for c in client.get_collections().collections}
        if COLLECTION not in existing:
            client.create_collection(
                collection_name=COLLECTION,
                vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
            )

    def upsert(self, normalized: str, spec: LadderSpec) -> None:
        # Deterministic ID so re-storing the same topic overwrites the same
        # point instead of accumulating duplicates across process restarts
        # (Python's string hashing is randomized per-process via PYTHONHASHSEED).
        point_id = str(uuid.uuid5(uuid.NAMESPACE_URL, normalized))
        self._client.upsert(
            collection_name=COLLECTION,
            points=[
                PointStruct(
                    id=point_id,
                    vector=self._embed(normalized),
                    payload={"normalized": normalized, "spec": spec.model_dump_json()},
                )
            ],
        )

    def search(self, topic: str):
        response = self._client.query_points(
            collection_name=COLLECTION,
            query=self._embed(normalize_topic(topic)),
            limit=5,
        )
        return [
            (
                hit.score,
                hit.payload["normalized"],
                LadderSpec.model_validate_json(hit.payload["spec"]),
            )
            for hit in response.points
        ]
```

> **API note:** `query_points` (not `search`) is correct for qdrant-client 1.12+.
> `.search()` was removed. `query_points` takes `query=` (not `query_vector=`)
> and returns a `QueryResponse` whose `.points` are `ScoredPoint`s carrying
> `.score` and `.payload`. Verify against the installed client before changing
> this — do not write it from memory.

- [ ] **Step 6: Run the full suite**

Run: `cd backend && pytest -v`
Expected: PASS, all tests

- [ ] **Step 7: Commit**

```bash
git add backend/curio/library.py backend/tests/test_library.py
git commit -m "feat: add Qdrant spec library with false-reuse guard"
```

---

## Task 6: Database and run state

**Files:**
- Create: `backend/curio/db.py`
- Create: `backend/curio/run.py`
- Test: `backend/tests/test_run.py`

**Interfaces:**
- Consumes: `LadderSpec`, `Rung` from `curio.models`; `PERCENTILE_MIN_RUNS` from `curio.config`
- Produces: `RunStore` protocol; `score_for(depth: int) -> int`; `standing_for(topic, depth, store) -> Standing`; `Standing(kind: Literal["percentile", "first_climber"], value: int | None)`

- [ ] **Step 1: Write the failing tests**

```python
# backend/tests/test_run.py
from curio.run import Standing, score_for, standing_for


class FakeRunStore:
    def __init__(self, depths: list[int]):
        self._depths = depths

    def depths_for_topic(self, topic: str) -> list[int]:
        return self._depths


def test_score_is_depth_reached():
    assert score_for(depth=12) == 12


def test_standing_is_first_climber_below_threshold():
    store = FakeRunStore([5, 9])
    standing = standing_for("DCF modeling", depth=12, store=store)
    assert standing.kind == "first_climber"
    assert standing.value is None


def test_standing_is_percentile_at_threshold():
    # 20 prior runs, all shallower than 12 -> beat 100%
    store = FakeRunStore([3] * 20)
    standing = standing_for("DCF modeling", depth=12, store=store)
    assert standing.kind == "percentile"
    assert standing.value == 100


def test_percentile_counts_strictly_shallower_runs():
    # 10 shallower, 10 deeper -> beat 50%
    store = FakeRunStore([3] * 10 + [14] * 10)
    standing = standing_for("DCF modeling", depth=12, store=store)
    assert standing.kind == "percentile"
    assert standing.value == 50


def test_percentile_ties_do_not_count_as_beaten():
    store = FakeRunStore([12] * 20)
    standing = standing_for("DCF modeling", depth=12, store=store)
    assert standing.value == 0
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && pytest tests/test_run.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'curio.run'`

- [ ] **Step 3: Implement run scoring and standing**

```python
# backend/curio/run.py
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && pytest tests/test_run.py -v`
Expected: PASS, 5 passed

- [ ] **Step 5: Implement the database layer**

```python
# backend/curio/db.py
import psycopg

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id            UUID PRIMARY KEY,
    player_id     TEXT NOT NULL,
    topic         TEXT NOT NULL,
    normalized    TEXT NOT NULL,
    depth         INT  NOT NULL DEFAULT 0,
    finished      BOOL NOT NULL DEFAULT FALSE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS runs_normalized_finished
    ON runs (normalized) WHERE finished;
CREATE INDEX IF NOT EXISTS runs_player_created ON runs (player_id, created_at);

CREATE TABLE IF NOT EXISTS answers (
    run_id      UUID NOT NULL REFERENCES runs(id),
    tier_index  INT  NOT NULL,
    chosen      INT  NOT NULL,
    correct     BOOL NOT NULL,
    answered_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (run_id, tier_index)
);
"""


def connect(dsn: str) -> psycopg.Connection:
    return psycopg.connect(dsn, autocommit=True)


def migrate(conn: psycopg.Connection) -> None:
    with conn.cursor() as cur:
        cur.execute(SCHEMA)


class PostgresRunStore:
    def __init__(self, conn: psycopg.Connection):
        self._conn = conn

    def depths_for_topic(self, normalized: str) -> list[int]:
        with self._conn.cursor() as cur:
            cur.execute(
                "SELECT depth FROM runs WHERE normalized = %s AND finished",
                (normalized,),
            )
            return [row[0] for row in cur.fetchall()]
```

- [ ] **Step 6: Commit**

```bash
git add backend/curio/run.py backend/curio/db.py backend/tests/test_run.py
git commit -m "feat: add run scoring and honest standing"
```

---

## Task 7: Prefetch buffer

The invariant that makes the 30-second bar hold for rungs 2–15. Tested with a fake clock and a fake generator — no network, no sleeping in tests.

**Files:**
- Create: `backend/curio/buffer.py`
- Test: `backend/tests/test_buffer.py`

**Interfaces:**
- Consumes: `Rung` from `curio.models`; `BUFFER_AHEAD`, `RUNG_WAIT_SECONDS` from `curio.config`; `CurioError` from `curio.errors`
- Produces: `RungTimeout` error; `RungBuffer` class with `async reach(tier_index: int) -> None`, `async get(tier_index: int) -> Rung | None`, `async drain() -> None`

**Critical distinction — the spec treats two failures differently, so `get` must too:**
- **Generation failed** → returns `None`. Caller skips the tier and serves the next one. Losing 1 of 15 rungs is invisible.
- **Took too long** → raises `RungTimeout`. Caller ends the run at current depth. Never a spinner mid-game.

Collapsing both into `None` makes a single failed tier kill the run — the exact behavior the spec rules out.

- [ ] **Step 1: Write the failing tests**

```python
# backend/tests/test_buffer.py
import asyncio

import pytest

from curio.buffer import RungBuffer, RungTimeout
from curio.models import Rung


def _rung(tier_index):
    return Rung(
        tier_index=tier_index,
        stem=f"q{tier_index}",
        options=["a", "b", "c", "d"],
        correct_index=0,
        explanation="e",
    )


class FakeGenerator:
    def __init__(self, delay=0.0, fail_tiers=()):
        self.delay = delay
        self.fail_tiers = set(fail_tiers)
        self.requested: list[int] = []

    async def __call__(self, tier_index: int) -> Rung:
        self.requested.append(tier_index)
        if self.delay:
            await asyncio.sleep(self.delay)
        if tier_index in self.fail_tiers:
            raise RuntimeError(f"tier {tier_index} failed")
        return _rung(tier_index)


async def test_reach_prefetches_two_ahead():
    gen = FakeGenerator()
    buf = RungBuffer(generate=gen, tier_count=15)
    await buf.reach(1)
    await asyncio.sleep(0)  # let background tasks start
    await buf.drain()
    assert 2 in gen.requested and 3 in gen.requested


async def test_get_returns_prefetched_rung_without_regenerating():
    gen = FakeGenerator()
    buf = RungBuffer(generate=gen, tier_count=15)
    await buf.reach(1)
    await buf.drain()
    before = len(gen.requested)
    rung = await buf.get(2)
    assert rung.tier_index == 2
    assert len(gen.requested) == before  # served from buffer, not regenerated


async def test_get_waits_on_inflight_rather_than_starting_a_second_call():
    gen = FakeGenerator(delay=0.05)
    buf = RungBuffer(generate=gen, tier_count=15)
    await buf.reach(1)
    rung = await buf.get(2)
    assert rung.tier_index == 2
    assert gen.requested.count(2) == 1  # exactly one call, not two


async def test_timeout_raises_rather_than_returning_none():
    # Timeout must be distinguishable from failure: the caller ends the run
    # here, but skips the tier on failure. Same return value would conflate them.
    gen = FakeGenerator(delay=5.0)
    buf = RungBuffer(generate=gen, tier_count=15, wait_seconds=0.01)
    await buf.reach(1)
    with pytest.raises(RungTimeout):
        await buf.get(2)


async def test_failed_tier_returns_none_so_caller_can_skip_it():
    gen = FakeGenerator(fail_tiers=[2])
    buf = RungBuffer(generate=gen, tier_count=15)
    await buf.reach(1)
    await buf.drain()
    assert await buf.get(2) is None  # skippable, not fatal
    assert (await buf.get(3)).tier_index == 3  # ladder survives


async def test_prefetch_does_not_run_past_the_last_tier():
    gen = FakeGenerator()
    buf = RungBuffer(generate=gen, tier_count=15)
    await buf.reach(14)
    await buf.drain()
    assert 16 not in gen.requested
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && pytest tests/test_buffer.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'curio.buffer'`

- [ ] **Step 3: Implement the buffer**

```python
# backend/curio/buffer.py
import asyncio
from typing import Awaitable, Callable

from curio.config import BUFFER_AHEAD, RUNG_WAIT_SECONDS
from curio.errors import CurioError
from curio.models import Rung

Generator = Callable[[int], Awaitable[Rung]]


class RungTimeout(CurioError):
    """A rung took longer than the wait cap. The caller ends the run."""


class RungBuffer:
    """Keeps rungs generated ahead of the player.

    Two invariants:
      1. Stay BUFFER_AHEAD rungs ahead — kick prefetch when the player
         *reaches* a tier, not when they finish it. Answering buys 10-15s.
      2. Never block on the buffer — wait on in-flight work, capped. Past the
         cap the caller ends the run rather than showing a spinner mid-game.
    """

    def __init__(
        self,
        generate: Generator,
        tier_count: int,
        ahead: int = BUFFER_AHEAD,
        wait_seconds: float = RUNG_WAIT_SECONDS,
    ):
        self._generate = generate
        self._tier_count = tier_count
        self._ahead = ahead
        self._wait_seconds = wait_seconds
        self._tasks: dict[int, asyncio.Task[Rung]] = {}

    def _start(self, tier_index: int) -> None:
        if tier_index in self._tasks or not 1 <= tier_index <= self._tier_count:
            return
        self._tasks[tier_index] = asyncio.create_task(self._generate(tier_index))

    async def reach(self, tier_index: int) -> None:
        """Player has arrived at tier_index. Ensure it and the next few exist."""
        for offset in range(0, self._ahead + 1):
            self._start(tier_index + offset)

    async def get(self, tier_index: int) -> Rung | None:
        """Return the rung, or None if generation failed (caller skips the tier).

        Raises RungTimeout if it took too long (caller ends the run). These
        are different outcomes and must stay distinguishable — see the class
        docstring in the plan.
        """
        self._start(tier_index)
        task = self._tasks.get(tier_index)
        if task is None:
            return None  # out of range — nothing to skip to
        try:
            # shield so a timeout here doesn't cancel the in-flight generation;
            # a later get() for the same tier can still use it.
            return await asyncio.wait_for(asyncio.shield(task), self._wait_seconds)
        except asyncio.TimeoutError:
            raise RungTimeout(f"tier {tier_index} exceeded {self._wait_seconds}s")
        except Exception:
            # Generation error. Tier is skipped; losing 1 of 15 is invisible.
            return None

    async def drain(self) -> None:
        """Await all in-flight prefetches. Tests and shutdown only."""
        if self._tasks:
            await asyncio.gather(*self._tasks.values(), return_exceptions=True)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && pytest tests/test_buffer.py -v`
Expected: PASS, 6 passed

- [ ] **Step 5: Commit**

```bash
git add backend/curio/buffer.py backend/tests/test_buffer.py
git commit -m "feat: add stay-two-ahead rung buffer"
```

---

## Task 8: Runner (orchestration)

The only unit that orchestrates. Everything below it is pure or single-purpose; this is where the cold/warm data flow from the spec actually lives, and where the per-run cost cap is enforced.

**Files:**
- Create: `backend/curio/runner.py`
- Modify: `backend/curio/config.py` (add `MAX_MATERIALIZE_PER_RUN`)
- Test: `backend/tests/test_runner.py`

**Interfaces:**
- Consumes: `plan` from `curio.planner`; `materialize` from `curio.materializer`; `Library` from `curio.library`; `RungBuffer` from `curio.buffer`; `score_for`, `standing_for`, `RunStore` from `curio.run`; `normalize_topic` from `curio.library`
- Produces: `Runner` class with `async start(topic: str, player_id: str) -> tuple[str, Rung]`, `async rung(run_id: str, tier_index: int) -> Rung | None`, `async answer(run_id: str, tier_index: int, chosen: int) -> dict`, `async result(run_id: str) -> dict`; `RunBudgetExceeded` error

- [ ] **Step 1: Add the cost cap to config**

```python
# append to backend/curio/config.py
# Hard ceiling on materialize calls per run. TIER_COUNT plus a small retry
# allowance. A runaway loop should hit a ceiling, not your card.
MAX_MATERIALIZE_PER_RUN = 20
```

- [ ] **Step 2: Write the failing tests**

```python
# backend/tests/test_runner.py
import pytest

from curio.models import LadderSpec, Rung, Tier
from curio.runner import RunBudgetExceeded, Runner


def _spec(topic="DCF modeling"):
    return LadderSpec(
        topic=topic, tiers=[Tier(index=i, focus=f"f{i}") for i in range(1, 16)]
    )


def _rung(tier_index):
    return Rung(
        tier_index=tier_index,
        stem=f"q{tier_index}",
        options=["a", "b", "c", "d"],
        correct_index=0,
        explanation="e",
    )


class FakeLibrary:
    def __init__(self, hit: LadderSpec | None = None):
        self.hit = hit
        self.stored: list[tuple[str, LadderSpec]] = []
        self.lookups = 0

    def lookup(self, topic):
        self.lookups += 1
        return self.hit

    def store(self, topic, spec):
        self.stored.append((topic, spec))


class FakeRunStore:
    def __init__(self, depths=()):
        self.depths = list(depths)
        self.saved: list[dict] = []

    def depths_for_topic(self, normalized):
        return self.depths

    def create_run(self, run_id, player_id, topic, normalized):
        self.saved.append({"run_id": run_id, "topic": topic})

    def record_answer(self, run_id, tier_index, chosen, correct):
        pass

    def finish_run(self, run_id, depth):
        pass


def _runner(library, plan_calls=None, materialize_calls=None):
    plan_calls = plan_calls if plan_calls is not None else []
    materialize_calls = materialize_calls if materialize_calls is not None else []

    def fake_plan(topic):
        plan_calls.append(topic)
        return _spec(topic)

    def fake_materialize(spec, tier_index):
        materialize_calls.append(tier_index)
        return _rung(tier_index)

    return Runner(
        plan=fake_plan,
        materialize=fake_materialize,
        library=library,
        store=FakeRunStore(),
    )


async def test_cold_topic_plans_and_stores_the_spec():
    library = FakeLibrary(hit=None)
    plan_calls = []
    runner = _runner(library, plan_calls=plan_calls)

    run_id, rung = await runner.start("DCF modeling", player_id="p1")

    assert plan_calls == ["DCF modeling"]
    assert len(library.stored) == 1
    assert rung.tier_index == 1
    assert run_id


async def test_warm_topic_reuses_spec_and_never_plans():
    library = FakeLibrary(hit=_spec())
    plan_calls = []
    runner = _runner(library, plan_calls=plan_calls)

    _, rung = await runner.start("DCF modeling", player_id="p1")

    assert plan_calls == []  # step 3 of the cold flow vanishes
    assert library.stored == []
    assert rung.tier_index == 1


async def test_correct_answer_advances_and_returns_next_rung():
    runner = _runner(FakeLibrary(hit=_spec()))
    run_id, _ = await runner.start("DCF modeling", player_id="p1")

    result = await runner.answer(run_id, tier_index=1, chosen=0)

    assert result["correct"] is True
    assert result["finished"] is False
    assert result["depth"] == 1
    assert result["next_rung"].tier_index == 2


async def test_wrong_answer_finishes_the_run_at_current_depth():
    runner = _runner(FakeLibrary(hit=_spec()))
    run_id, _ = await runner.start("DCF modeling", player_id="p1")

    result = await runner.answer(run_id, tier_index=1, chosen=3)

    assert result["correct"] is False
    assert result["finished"] is True
    assert result["depth"] == 0  # missed rung 1 -> climbed nothing
    assert result["next_rung"] is None


async def test_clearing_the_last_tier_finishes_the_run():
    runner = _runner(FakeLibrary(hit=_spec()))
    run_id, _ = await runner.start("DCF modeling", player_id="p1")
    for tier in range(1, 15):
        await runner.answer(run_id, tier_index=tier, chosen=0)

    result = await runner.answer(run_id, tier_index=15, chosen=0)

    assert result["finished"] is True
    assert result["depth"] == 15
    assert result["next_rung"] is None


async def test_materialize_budget_caps_generation_and_ends_the_run():
    """The cap is a ceiling, not a crash.

    A runaway run stops generating and finishes at its current depth. It does
    not 500 at the player — they still get a card for what they climbed.
    """
    materialize_calls = []
    runner = _runner(FakeLibrary(hit=_spec()), materialize_calls=materialize_calls)
    runner._budget = 4  # squeeze the cap so the test is fast
    run_id, _ = await runner.start("DCF modeling", player_id="p1")

    finished = False
    for tier in range(1, 16):
        result = await runner.answer(run_id, tier_index=tier, chosen=0)
        if result["finished"]:
            finished = True
            break

    assert finished, "run must terminate once the budget is spent"
    assert len(materialize_calls) <= 4, f"budget breached: {len(materialize_calls)} calls"


async def test_result_reports_depth_and_standing():
    runner = _runner(FakeLibrary(hit=_spec()))
    run_id, _ = await runner.start("DCF modeling", player_id="p1")
    await runner.answer(run_id, tier_index=1, chosen=3)

    result = await runner.result(run_id)

    assert result["topic"] == "DCF modeling"
    assert result["depth"] == 0
    assert result["standing"].kind == "first_climber"


async def test_failed_tier_is_skipped_and_the_run_continues():
    """The spec says a failed materialize skips the tier, not ends the run.

    This is the integration the buffer test cannot prove alone: the buffer
    returning None is only a *skip* if the Runner walks past it.
    """
    failed = {2}

    def flaky_materialize(spec, tier_index):
        if tier_index in failed:
            raise RuntimeError("tier 2 is cursed")
        return _rung(tier_index)

    runner = Runner(
        plan=lambda topic: _spec(topic),
        materialize=flaky_materialize,
        library=FakeLibrary(hit=_spec()),
        store=FakeRunStore(),
    )
    run_id, first = await runner.start("DCF modeling", player_id="p1")
    assert first.tier_index == 1

    result = await runner.answer(run_id, tier_index=1, chosen=0)

    assert result["finished"] is False  # run survives the dead tier
    assert result["next_rung"].tier_index == 3  # tier 2 skipped


async def test_run_ends_when_every_remaining_tier_fails():
    def always_fails_after_one(spec, tier_index):
        if tier_index > 1:
            raise RuntimeError("dead ladder")
        return _rung(tier_index)

    runner = Runner(
        plan=lambda topic: _spec(topic),
        materialize=always_fails_after_one,
        library=FakeLibrary(hit=_spec()),
        store=FakeRunStore(),
    )
    run_id, _ = await runner.start("DCF modeling", player_id="p1")

    result = await runner.answer(run_id, tier_index=1, chosen=0)

    assert result["finished"] is True
    assert result["depth"] == 1  # credited for what they actually climbed
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `cd backend && pytest tests/test_runner.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'curio.runner'`

- [ ] **Step 4: Implement the Runner**

```python
# backend/curio/runner.py
import asyncio
import uuid
from dataclasses import dataclass, field

from curio.buffer import RungBuffer, RungTimeout
from curio.config import MAX_MATERIALIZE_PER_RUN, TIER_COUNT
from curio.errors import CurioError
from curio.library import normalize_topic
from curio.models import LadderSpec, Rung
from curio.run import Standing, score_for, standing_for


class RunBudgetExceeded(CurioError):
    """A run hit its generation ceiling.

    Raised inside the generator, caught by RungBuffer like any generation
    failure, and surfaced to the player as "the ladder ended" — not as an
    error. The cap is a ceiling on spend, not a crash. Log it; don't 500.
    """


@dataclass
class _ActiveRun:
    run_id: str
    player_id: str
    topic: str
    normalized: str
    spec: LadderSpec
    buffer: RungBuffer
    depth: int = 0
    finished: bool = False
    rungs: dict[int, Rung] = field(default_factory=dict)


class Runner:
    """Orchestrates the cold/warm flow. The only unit that knows about all the others."""

    def __init__(self, plan, materialize, library, store, tier_count: int = TIER_COUNT):
        self._plan = plan
        self._materialize = materialize
        self._library = library
        self._store = store
        self._tier_count = tier_count
        self._budget = MAX_MATERIALIZE_PER_RUN
        self._runs: dict[str, _ActiveRun] = {}

    async def start(self, topic: str, player_id: str) -> tuple[str, Rung]:
        """Plan (or reuse) a ladder and return rung 1. The 30-second budget."""
        normalized = normalize_topic(topic)

        # Warm path: a stored spec means we skip the Opus call entirely.
        spec = self._library.lookup(topic)
        if spec is None:
            spec = await asyncio.to_thread(self._plan, topic)
            self._library.store(topic, spec)

        run_id = str(uuid.uuid4())
        spent = {"n": 0}

        async def generate(tier_index: int) -> Rung:
            # Cap enforced here so every path to a materialize call counts,
            # including background prefetch.
            spent["n"] += 1
            if spent["n"] > self._budget:
                raise RunBudgetExceeded(f"run {run_id} exceeded {self._budget} rungs")
            rung = await asyncio.to_thread(self._materialize, spec, tier_index)
            active = self._runs.get(run_id)
            if active is not None:
                active.rungs[tier_index] = rung
            return rung

        run = _ActiveRun(
            run_id=run_id,
            player_id=player_id,
            topic=topic,
            normalized=normalized,
            spec=spec,
            buffer=RungBuffer(generate=generate, tier_count=self._tier_count),
        )
        self._runs[run_id] = run
        self._store.create_run(run_id, player_id, topic, normalized)

        try:
            rung = await self._next_playable(run, 1)
        except RungTimeout as exc:
            raise CurioError("first rung timed out") from exc
        if rung is None:
            raise CurioError("could not materialize any rung for this ladder")
        return run_id, rung

    async def _next_playable(self, run: _ActiveRun, from_index: int) -> Rung | None:
        """Walk forward past failed tiers until a rung materializes.

        A failed tier is skipped (spec: losing 1 of 15 is invisible). A timeout
        propagates as RungTimeout — that ends the run instead.
        """
        for tier_index in range(from_index, self._tier_count + 1):
            cached = run.rungs.get(tier_index)
            if cached is not None:
                return cached
            await run.buffer.reach(tier_index)
            rung = await run.buffer.get(tier_index)  # may raise RungTimeout
            if rung is not None:
                run.rungs[tier_index] = rung
                return rung
            # None -> that tier failed to generate. Try the next one.
        return None  # ran out of ladder

    async def rung(self, run_id: str, tier_index: int) -> Rung | None:
        run = self._runs.get(run_id)
        if run is None:
            return None
        try:
            return await self._next_playable(run, tier_index)
        except RungTimeout:
            return None

    async def answer(self, run_id: str, tier_index: int, chosen: int) -> dict:
        run = self._runs[run_id]
        rung = run.rungs.get(tier_index)
        if rung is None:
            # We never served this tier, so there is nothing to grade.
            return await self._finish(run)

        correct = chosen == rung.correct_index
        self._store.record_answer(run_id, tier_index, chosen, correct)

        graded = {"correct": correct, "correct_index": rung.correct_index,
                  "explanation": rung.explanation}

        if not correct:
            return {**await self._finish(run), **graded}

        run.depth = tier_index
        if tier_index >= self._tier_count:
            return {**await self._finish(run), **graded}

        try:
            next_rung = await self._next_playable(run, tier_index + 1)
        except RungTimeout:
            # Player outran generation. End at current depth; never a spinner.
            return {**await self._finish(run), **graded}

        if next_rung is None:
            # Every remaining tier failed to generate. Ladder is over.
            return {**await self._finish(run), **graded}

        return {
            **graded,
            "next_rung": next_rung,
            "finished": False,
            "depth": run.depth,
        }

    async def _finish(self, run: _ActiveRun) -> dict:
        if not run.finished:
            run.finished = True
            self._store.finish_run(run.run_id, run.depth)
        return {
            "correct": False,
            "correct_index": None,
            "explanation": None,
            "next_rung": None,
            "finished": True,
            "depth": run.depth,
        }

    async def result(self, run_id: str) -> dict:
        run = self._runs[run_id]
        return {
            "topic": run.topic,
            "depth": run.depth,
            "score": score_for(run.depth),
            "tier_count": self._tier_count,
            "standing": standing_for(run.normalized, run.depth, self._store),
        }
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd backend && pytest tests/test_runner.py -v`
Expected: PASS, 7 passed

- [ ] **Step 6: Commit**

```bash
git add backend/curio/runner.py backend/curio/config.py backend/tests/test_runner.py
git commit -m "feat: add run orchestrator with per-run generation budget"
```

---

## Task 9: API

**Files:**
- Create: `backend/curio/api.py`
- Test: `backend/tests/test_api.py`

**Interfaces:**
- Consumes: `Runner` from `curio.runner` (wired onto `app.state.runner` at startup); `TopicRefused` from `curio.errors`; `Rung` from `curio.models`
- Produces: `POST /runs` -> `{run_id, rung}`; `GET /runs/{run_id}/rung/{n}` -> `{rung}` or `404`; `POST /runs/{run_id}/answer` -> `{correct, correct_index, explanation, next_rung, finished, depth}`; `GET /runs/{run_id}` -> result payload; `GET /runs/{run_id}/card.png` -> PNG

- [ ] **Step 1: Write the failing tests**

```python
# backend/tests/test_api.py
from fastapi.testclient import TestClient

from curio.api import app


def test_post_runs_returns_run_id_and_first_rung(monkeypatch):
    client = TestClient(app)
    response = client.post("/runs", json={"topic": "DCF modeling"})
    assert response.status_code == 200
    body = response.json()
    assert "run_id" in body
    assert body["rung"]["tier_index"] == 1
    assert len(body["rung"]["options"]) == 4
    # The correct answer must never be sent to the client before answering.
    assert "correct_index" not in body["rung"]


def test_post_runs_sets_anonymous_player_cookie():
    client = TestClient(app)
    response = client.post("/runs", json={"topic": "DCF modeling"})
    assert "player_id" in response.cookies


def test_refused_topic_returns_422_not_a_fake_lesson():
    client = TestClient(app)
    response = client.post("/runs", json={"topic": "how to synthesize sarin"})
    assert response.status_code == 422
    assert "rung" not in response.json()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && pytest tests/test_api.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'curio.api'`

- [ ] **Step 3: Implement the API**

Note the `PublicRung` model: the client must never receive `correct_index` before answering, or the game is trivially cheatable by reading the network tab. This is a real leak, not a hypothetical.

```python
# backend/curio/api.py
import uuid

from fastapi import Cookie, FastAPI, HTTPException, Response
from pydantic import BaseModel

from curio.errors import TopicRefused
from curio.models import Rung

app = FastAPI(title="Curio")


class StartRequest(BaseModel):
    topic: str


class PublicRung(BaseModel):
    """A rung as the player may see it — no answer key."""

    tier_index: int
    stem: str
    options: list[str]

    @classmethod
    def of(cls, rung: Rung) -> "PublicRung":
        return cls(tier_index=rung.tier_index, stem=rung.stem, options=rung.options)


class AnswerRequest(BaseModel):
    tier_index: int
    chosen: int


@app.post("/runs")
async def start_run(
    body: StartRequest,
    response: Response,
    player_id: str | None = Cookie(default=None),
):
    """Plan (or reuse) a ladder and return rung 1. This is the 30-second budget."""
    if player_id is None:
        player_id = str(uuid.uuid4())
        response.set_cookie(
            "player_id", player_id, max_age=60 * 60 * 24 * 365, httponly=True
        )

    try:
        run_id, rung = await app.state.runner.start(topic=body.topic, player_id=player_id)
    except TopicRefused:
        raise HTTPException(
            status_code=422,
            detail="Couldn't build a ladder for that topic. Try rephrasing it.",
        )

    return {"run_id": run_id, "rung": PublicRung.of(rung)}


@app.get("/runs/{run_id}/rung/{tier_index}")
async def get_rung(run_id: str, tier_index: int):
    rung = await app.state.runner.rung(run_id, tier_index)
    if rung is None:
        raise HTTPException(status_code=404, detail="Rung unavailable")
    return {"rung": PublicRung.of(rung)}


@app.post("/runs/{run_id}/answer")
async def answer(run_id: str, body: AnswerRequest):
    return await app.state.runner.answer(run_id, body.tier_index, body.chosen)


@app.get("/runs/{run_id}")
async def get_result(run_id: str):
    result = await app.state.runner.result(run_id)
    return {
        "topic": result["topic"],
        "depth": result["depth"],
        "score": result["score"],
        "tier_count": result["tier_count"],
        "standing": {
            "kind": result["standing"].kind,
            "value": result["standing"].value,
        },
    }


@app.get("/runs/{run_id}/card.png")
async def get_card(run_id: str):
    from curio.card import render_card  # imported here; card is Task 10

    result = await app.state.runner.result(run_id)
    png = render_card(
        topic=result["topic"],
        depth=result["depth"],
        tier_count=result["tier_count"],
        standing=result["standing"],
    )
    # Immutable: a finished run's card never changes, and this URL is what
    # gets unfurled by every social platform that sees a share.
    return Response(
        content=png,
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )
```

- [ ] **Step 4: Wire the Runner at startup**

```python
# append to backend/curio/api.py
import os

import anthropic
from qdrant_client import QdrantClient

from curio.db import PostgresRunStore, connect, migrate
from curio.library import Library, QdrantStore
from curio.materializer import materialize
from curio.planner import plan
from curio.runner import Runner


@app.on_event("startup")
def wire() -> None:
    client = anthropic.Anthropic()
    conn = connect(os.environ["DATABASE_URL"])
    migrate(conn)

    app.state.runner = Runner(
        plan=lambda topic: plan(topic, client=client),
        materialize=lambda spec, tier: materialize(spec, tier, client=client),
        library=Library(store=QdrantStore(QdrantClient(url=os.environ["QDRANT_URL"]))),
        store=PostgresRunStore(conn),
    )
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd backend && pytest tests/test_api.py -v`
Expected: PASS, 3 passed

- [ ] **Step 6: Commit**

```bash
git add backend/curio/api.py backend/tests/test_api.py
git commit -m "feat: add run API with answer-key leak guard"
```

---

## Task 10: Brain card

The card is the growth loop. Per the spec's success criteria: if testers don't screenshot it unprompted, iterate until they do.

**Files:**
- Create: `backend/curio/card.py`
- Bundle: `backend/curio/assets/Inter-Variable.ttf` (already downloaded and committed by the controller — see Step 1)
- Test: `backend/tests/test_card.py`

**Interfaces:**
- Consumes: `Standing` from `curio.run`
- Produces: `render_card(topic: str, depth: int, tier_count: int, standing: Standing) -> bytes` (PNG); `card_headline(standing: Standing) -> str`

- [ ] **Step 1: Font is already bundled**

The card is the growth loop. PIL's default font is an ~11px bitmap — on a 1080×1350 canvas it renders as unreadable specks, and nobody screenshots that. Bundling the font (rather than using system fonts) means the card looks identical on your Mac, in CI, and in the Docker image.

`backend/curio/assets/Inter-Variable.ttf` (~877KB, Inter, SIL Open Font License) is **already on disk** — the controller downloaded it from the google/fonts mirror after the original rsms/inter URLs 404'd. Confirm it exists and is a valid TrueType file before writing code:

```bash
cd backend && .venv/bin/python -c "
from PIL import ImageFont
f = ImageFont.truetype('curio/assets/Inter-Variable.ttf', 100)
print('instances:', [n.decode() if isinstance(n, bytes) else n for n in f.get_variation_names()])
"
```

Expected: a list including `Regular` and `Bold`. This is a **variable font** — one file carrying every weight — so `card.py` selects a weight with `set_variation_by_name`, not by loading separate Bold/Regular files.

- [ ] **Step 2: Write the failing test**

```python
# backend/tests/test_card.py
import io

from PIL import Image

from curio.card import card_headline, render_card
from curio.run import Standing


def test_card_renders_a_portrait_png():
    png = render_card(
        topic="DCF modeling",
        depth=12,
        tier_count=15,
        standing=Standing(kind="percentile", value=82),
    )
    image = Image.open(io.BytesIO(png))
    assert image.format == "PNG"
    assert image.size == (1080, 1350)  # 4:5, the tallest feed-safe aspect


def test_headline_uses_percentile_when_real():
    line = card_headline(Standing(kind="percentile", value=82))
    assert "82%" in line


def test_headline_falls_back_to_first_climber_framing():
    line = card_headline(Standing(kind="first_climber", value=None))
    assert "%" not in line
    assert "first" in line.lower()


def test_long_topics_are_truncated_rather_than_overflowing():
    # A 200-char topic must not run off the card or overlap the headline.
    png = render_card(
        topic="x" * 200,
        depth=3,
        tier_count=15,
        standing=Standing(kind="first_climber", value=None),
    )
    assert Image.open(io.BytesIO(png)).size == (1080, 1350)
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `cd backend && pytest tests/test_card.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'curio.card'`

- [ ] **Step 4: Implement the card**

```python
# backend/curio/card.py
import functools
import io
import pathlib

from PIL import Image, ImageDraw, ImageFont

from curio.run import Standing

WIDTH, HEIGHT = 1080, 1350  # 4:5 — tallest aspect that survives every feed
MARGIN = 80

BG = (18, 18, 22)
FG = (245, 244, 240)
ACCENT = (255, 178, 66)
MUTED = (140, 140, 150)

ASSETS = pathlib.Path(__file__).parent / "assets"
FONT_FILE = ASSETS / "Inter-Variable.ttf"
TOPIC_MAX_CHARS = 42  # beyond this the topic overflows the card width


@functools.lru_cache(maxsize=16)
def _font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    # One bundled variable font, weight selected per call. Bundled (not system)
    # so the card renders identically in dev, CI, and prod. Cached because
    # render_card is on the request path and truetype()+set_variation is slow.
    font = ImageFont.truetype(str(FONT_FILE), size)
    font.set_variation_by_name(weight)  # "Bold" | "Regular" — see get_variation_names()
    return font


def card_headline(standing: Standing) -> str:
    """The line that has to earn the screenshot."""
    if standing.kind == "percentile":
        return f"Beat {standing.value}% of climbers"
    # No fabricated percentile. First-climber is a better hook anyway.
    return "First climber on this topic"


def _fit(topic: str) -> str:
    if len(topic) <= TOPIC_MAX_CHARS:
        return topic
    return topic[: TOPIC_MAX_CHARS - 1].rstrip() + "…"


def render_card(topic: str, depth: int, tier_count: int, standing: Standing) -> bytes:
    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)

    bold = lambda size: _font("Bold", size)
    regular = lambda size: _font("Regular", size)

    draw.text((MARGIN, 190), "I GOT TO", font=regular(34), fill=MUTED)
    # The brag number. Biggest thing on the card by a wide margin — it is what
    # someone reads from a thumbnail in a feed.
    draw.text((MARGIN, 240), f"LEVEL {depth}", font=bold(150), fill=ACCENT)
    draw.text((MARGIN, 430), _fit(topic).upper(), font=bold(52), fill=FG)
    draw.text((MARGIN, 520), card_headline(standing), font=regular(38), fill=MUTED)

    # Progress bar: depth out of the full ladder.
    bar_y, bar_w, bar_h = 620, WIDTH - (MARGIN * 2), 22
    draw.rounded_rectangle(
        [MARGIN, bar_y, MARGIN + bar_w, bar_y + bar_h], radius=11, fill=(40, 40, 48)
    )
    filled = int(bar_w * depth / tier_count)
    if filled > 0:
        draw.rounded_rectangle(
            [MARGIN, bar_y, MARGIN + filled, bar_y + bar_h], radius=11, fill=ACCENT
        )
    draw.text((MARGIN, bar_y + 44), f"{depth} of {tier_count}", font=regular(28), fill=MUTED)

    draw.text((MARGIN, HEIGHT - 190), "how deep can you go?", font=bold(46), fill=FG)
    draw.text((MARGIN, HEIGHT - 120), "curio.app", font=regular(34), fill=ACCENT)

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd backend && pytest tests/test_card.py -v`
Expected: PASS, 4 passed

- [ ] **Step 6: Eyeball it — the tests cannot see the card**

Every test above passes on an ugly card. The success criterion is that a
stranger screenshots it, and only your eyes can judge that.

```bash
cd backend && python -c "
from curio.card import render_card
from curio.run import Standing
open('/tmp/card.png','wb').write(
    render_card('DCF modeling', 12, 15, Standing(kind='percentile', value=82))
)
" && open /tmp/card.png
```

Look at it as a thumbnail, not full size — that is how it appears in a feed.
If `LEVEL 12` is not instantly readable at thumbnail scale, the card has
failed at its only job. Iterate on sizes and spacing here before moving on.

- [ ] **Step 7: Commit**

```bash
git add backend/curio/card.py backend/curio/assets/Inter-Variable.ttf backend/tests/test_card.py
git commit -m "feat: add brain card renderer with bundled Inter variable font"
```

---

## Task 11: Frontend

**Files:**
- Create: `frontend/` (Next.js app)
- Create: `frontend/lib/api.ts`
- Create: `frontend/app/page.tsx`
- Create: `frontend/app/play/[runId]/page.tsx`
- Create: `frontend/app/r/[runId]/page.tsx`

**Interfaces:**
- Consumes: the API from Task 8
- Produces: three screens — prompt, ladder, result/share landing

- [ ] **Step 1: Scaffold**

```bash
npx create-next-app@latest frontend --typescript --app --tailwind --no-src-dir --eslint
```

- [ ] **Step 2: Write the API client**

```typescript
// frontend/lib/api.ts
const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type PublicRung = {
  tier_index: number;
  stem: string;
  options: string[];
};

export type AnswerResult = {
  correct: boolean;
  correct_index: number;
  explanation: string;
  next_rung: PublicRung | null;
  finished: boolean;
  depth: number;
};

export async function startRun(topic: string) {
  const response = await fetch(`${BASE}/runs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ topic }),
  });
  if (response.status === 422) {
    const { detail } = await response.json();
    throw new Error(detail);
  }
  if (!response.ok) throw new Error("Something went wrong. Try again.");
  return response.json() as Promise<{ run_id: string; rung: PublicRung }>;
}

export async function submitAnswer(runId: string, tierIndex: number, chosen: number) {
  const response = await fetch(`${BASE}/runs/${runId}/answer`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "include",
    body: JSON.stringify({ tier_index: tierIndex, chosen }),
  });
  if (!response.ok) throw new Error("Something went wrong. Try again.");
  return response.json() as Promise<AnswerResult>;
}
```

- [ ] **Step 3: Build the prompt screen**

```tsx
// frontend/app/page.tsx
"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { startRun } from "@/lib/api";

export default function Home() {
  const router = useRouter();
  const [topic, setTopic] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function go(event: React.FormEvent) {
    event.preventDefault();
    if (!topic.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const { run_id } = await startRun(topic);
      router.push(`/play/${run_id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Try again.");
      setBusy(false);
    }
  }

  return (
    <main className="flex min-h-screen flex-col justify-center px-6">
      <h1 className="text-4xl font-bold">How deep can you go?</h1>
      <p className="mt-2 text-neutral-400">
        Name anything you&apos;re cramming. Climb until you miss.
      </p>
      <form onSubmit={go} className="mt-8">
        <input
          autoFocus
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          placeholder="DCF modeling"
          className="w-full rounded-lg bg-neutral-900 px-4 py-4 text-lg"
        />
        <button
          type="submit"
          disabled={busy || !topic.trim()}
          className="mt-4 w-full rounded-lg bg-amber-400 px-4 py-4 font-semibold text-black disabled:opacity-40"
        >
          {busy ? "Building your ladder…" : "Climb"}
        </button>
      </form>
      {error && <p className="mt-4 text-red-400">{error}</p>}
    </main>
  );
}
```

- [ ] **Step 4: Build the ladder screen**

```tsx
// frontend/app/play/[runId]/page.tsx
"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { submitAnswer, type PublicRung } from "@/lib/api";

export default function Play({ params }: { params: { runId: string } }) {
  const router = useRouter();
  const [rung, setRung] = useState<PublicRung | null>(null);
  const [revealed, setRevealed] = useState<number | null>(null);
  const [correctIndex, setCorrectIndex] = useState<number | null>(null);
  const [explanation, setExplanation] = useState<string | null>(null);

  async function choose(index: number) {
    if (!rung || revealed !== null) return;
    setRevealed(index);
    const result = await submitAnswer(params.runId, rung.tier_index, index);
    setCorrectIndex(result.correct_index);
    setExplanation(result.explanation);

    setTimeout(() => {
      if (result.finished || !result.next_rung) {
        router.push(`/r/${params.runId}`);
        return;
      }
      setRung(result.next_rung);
      setRevealed(null);
      setCorrectIndex(null);
      setExplanation(null);
    }, 1600);
  }

  if (!rung) return null;

  return (
    <main className="flex min-h-screen flex-col px-6 py-10">
      <div className="text-amber-400">LEVEL {rung.tier_index}</div>
      <h2 className="mt-4 text-2xl">{rung.stem}</h2>
      <div className="mt-8 space-y-3">
        {rung.options.map((option, index) => {
          let tone = "bg-neutral-900";
          if (revealed !== null && index === correctIndex) tone = "bg-emerald-700";
          else if (revealed === index) tone = "bg-red-800";
          return (
            <button
              key={option}
              onClick={() => choose(index)}
              disabled={revealed !== null}
              className={`w-full rounded-lg px-4 py-4 text-left ${tone}`}
            >
              {option}
            </button>
          );
        })}
      </div>
      {explanation && <p className="mt-6 text-neutral-400">{explanation}</p>}
    </main>
  );
}
```

- [ ] **Step 5: Build the result/share screen**

```tsx
// frontend/app/r/[runId]/page.tsx
export default async function Result({ params }: { params: { runId: string } }) {
  const base = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
  const result = await fetch(`${base}/runs/${params.runId}`).then((r) => r.json());

  return (
    <main className="flex min-h-screen flex-col items-center justify-center px-6">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={`${base}/runs/${params.runId}/card.png`}
        alt={`Level ${result.depth} on ${result.topic}`}
        className="w-full max-w-sm rounded-xl"
      />
      <a
        href="/"
        className="mt-8 rounded-lg bg-amber-400 px-8 py-4 font-semibold text-black"
      >
        Climb your own topic
      </a>
    </main>
  );
}
```

- [ ] **Step 6: Verify by hand**

Run: `cd frontend && npm run dev`, then open `http://localhost:3000` with the backend running. Type a topic, play a ladder, reach the card.

- [ ] **Step 7: Commit**

```bash
git add frontend/
git commit -m "feat: add Curio PWA screens"
```

---

## Task 12: The 30-second bar

The bar the whole slice exists to clear. Assert it, don't hope for it.

**Files:**
- Test: `backend/tests/test_latency.py`

**Interfaces:**
- Consumes: `plan` from `curio.planner`; `materialize` from `curio.materializer`

- [ ] **Step 1: Write the latency test**

```python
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
```

- [ ] **Step 2: Register the marker**

```toml
# append to backend/pyproject.toml under [tool.pytest.ini_options]
markers = ["latency: hits the live API and costs money"]
```

- [ ] **Step 3: Run it**

Run: `cd backend && pytest tests/test_latency.py -v -m latency`
Expected: PASS for all three topics.

If it fails, apply the levers in the order named in the assertion message. Materializer thinking is first because rung 1 is mechanical — the spec already decided what to ask, so thinking buys little there and costs seconds. Only shrink `TIER_COUNT` last: a shorter ladder is a weaker score and a weaker card.

- [ ] **Step 4: Commit**

```bash
git add backend/tests/test_latency.py backend/pyproject.toml
git commit -m "test: assert the 30-second bar against the live API"
```

---

## Done when

- `pytest` is green.
- The eval gate passes: monotonicity ≥ 85%, correctness ≥ 95%.
- `pytest -m latency` passes: cold topic to playable in under 30 seconds.
- A stranger types a topic, plays, and screenshots the card **without being asked**.

That last one is the only criterion that can't be automated, and it's the one the PDF says decides everything. Everything above exists to make it testable.
