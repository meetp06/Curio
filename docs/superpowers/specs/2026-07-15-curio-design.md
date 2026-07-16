# Curio — Stage 1 Design

**Date:** 2026-07-15
**Status:** Approved, ready for implementation planning
**Source:** `Curio_ An AI-Native Generative Learning Game for Solo Founders.pdf`

## Scope

This spec covers **Stage 1 only**: the generation engine, one game mode, and the share card.

The PDF describes 8–12 weeks of work across independent subsystems (generation engine, game
client, social loops, retention infrastructure, monetization). That is too large for one spec.
Stage 1 is the first sub-project; each later piece gets its own spec → plan → build cycle.

**In scope:** topic in → playable escalating-ladder game → shareable brain card.

**Out of scope (later stages):** friend duels, streaks, leagues, push notifications, real
accounts, payments, creator/UGC flywheel.

### Why this slice

It tests the two assumptions everything else depends on:

1. Can we generate a genuinely good lesson in under 30 seconds?
2. Will people screenshot the result unprompted?

If either fails, duels and streaks are worthless. The PDF's own Stage 1 bar: *"a stranger
prompts a topic and is playing within 30 seconds. If they don't screenshot it unprompted,
iterate the brain card until they do."*

## Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Wedge audience | Exam/interview cramming (finance/tech/med, certifications) | PDF's own pick. High intent, high willingness to pay, natural peer-group sharing. Critically: generation quality is **checkable** — a quant-interview answer is right or wrong, unlike "Renaissance art". |
| Game mode | Escalating ladder | Questions get harder each rung; climb until you miss. Score = depth reached. Adaptive by construction, yields one brag-number that begs a screenshot, and difficulty ranking is gradeable. |
| Platform | Next.js PWA, web-first | A share card links to a URL a stranger plays instantly. Install friction would poison the 30-second measurement. Expo comes at Stage 2 with duels and push. |
| Identity | Anonymous, server-issued cookie | No signup wall before the magic moment. Still supports stored runs, real percentiles, and D7 retention. Cleared cookies lose the run; acceptable now. |
| Architecture | Plan-then-materialize | See below. |
| Percentile cold-start | First-climber framing below 20 runs/topic | No fabricated percentile. Switches to a real percentile once the data exists. |

## Architecture

### The core constraint

The ladder needs ~15 rungs of escalating difficulty, but the bar is *playing within 30
seconds*. Generating 15 calibrated questions up front does not fit in 30 seconds. The
architecture is an answer to that.

**Plan-then-materialize:** one cheap call produces a `LadderSpec` — the topic broken into ~15
difficulty tiers, each a one-line description ("tier 7: terminal value assumptions"), no
questions yet. Rung 1 materializes immediately; later rungs materialize in the background while
the player answers.

Why this over alternatives:

- The spec is what makes difficulty **ordered** rather than 15 independently-generated questions
  that happen to sit in a list — which is the entire premise of the mode.
- It is the natural cache unit. A second player on the same topic reuses the spec and skips
  planning entirely.
- It degrades gracefully: if generation falls behind a fast player, serve the rung you have.

*Rejected — batch generate + stream:* simpler (one call, one cache entry, no background
orchestration), but it bets the 30-second bar on time-to-first-token of a large structured
response and gives no lever when a topic generates slowly.

*Rejected — pre-generated packs only:* instant and near-free, but it makes Curio a fixed
catalog — exactly what the PDF says Imprint/BeFreed already are and why they don't win. Kills
the type-anything magic moment. Retained only as cache warm-start for seeded topics.

### Components

| Unit | Responsibility | Depends on |
|---|---|---|
| `planner` | topic → `LadderSpec` (~15 ordered difficulty tiers, one line each) | Claude (Opus 4.8) |
| `materializer` | (`LadderSpec`, tier N) → `Rung` (stem, 4 options, correct index, explanation) | Claude (Sonnet 5) |
| `library` | Embed topic, find near-duplicate spec, store specs + rungs | Qdrant |
| `run` | Game state: current rung, answers, score, percentile | Postgres, `planner`, `materializer`, `library` |
| `card` | Run result → share image | `run` |

`planner` and `materializer` are pure functions over Claude — no database, no cache, no HTTP.
Deliberate: they are the two units whose output *quality* decides the product, and quality
iteration is only fast if you can call them from a script and eyeball the JSON. `run` is the
only unit that orchestrates.

### Model and API usage

Both LLM units use structured outputs (`output_config.format` with a JSON schema), so the model
is constrained to the shape and retries on mismatch rather than returning prose to parse.

Model split is **by task, not by topic**:

- **Opus 4.8** (`claude-opus-4-8`, $5/$25 per MTok) writes the spec — needs real judgment about
  what "harder" means in a domain. Small output, so the expensive call is also the short one.
- **Sonnet 5** (`claude-sonnet-5`, $3/$15; intro $2/$10 through 2026-08-31) materializes
  questions from an already-decided tier — mechanical and schema-bound.

This matches the PDF's "cheap model for generation, premium model for hard topics" but splits by
task rather than topic, which is more defensible.

**Update (2026-07-16):** the materializer was switched from Sonnet 5 to `claude-opus-4-8` at the
user's request — both units now run Opus 4.8. This raises per-question quality and cost, and
tightens the 30-second bar (Opus is slower than Sonnet); the materializer omits `thinking`, so on
Opus 4.8 it runs without thinking, which keeps that call as fast as the tier allows. Revisit if
the latency test (Task 12) fails.

**Prompt caching:** the `LadderSpec` is the stable prefix of every materialize call for a topic.
Cache the spec; vary only the tier number after the breakpoint. Rungs 2–15 read the spec at
~0.1× instead of re-sending it 14 times. Verify with `usage.cache_read_input_tokens` — if it is
zero across rungs, a silent invalidator is present.

### Frontend

Three Next.js screens: prompt, ladder, result+card. The share card is a server-rendered image at
a stable URL so it unfurls correctly when posted.

### Storage

- **Postgres** — runs and answers. Needed for real percentiles and D7 retention.
- **Qdrant** — spec embeddings and reuse.

Both via Docker Compose locally.

## Data flow

### Cold topic, first-time player

1. User types "DCF modeling" → `POST /runs`.
2. `library.lookup` embeds topic, searches Qdrant. Miss.
3. `planner.plan(topic)` → `LadderSpec`, ~15 tiers. `library.store` writes spec + embedding.
4. `materializer.materialize(spec, 1)` → rung 1. Response returns `{run_id, rung_1}`.
   **This is the 30-second budget** — plan + one rung. Nothing else blocks.
5. Background: materialize tiers 2 and 3.
6. Player answers rung N → `POST /runs/{id}/answer`. Record it. Kick background materialize of
   tier N+2. Return `{correct, explanation, next_rung}`.
7. Player misses → run ends. Score = depth. Card renders.

### Warm topic (second player)

Step 3 vanishes — spec reused from Qdrant, materialized rungs reused when present. First rung is
a cache read, near-instant.

### Invariants

- **Stay two rungs ahead.** Materialize N+2 when the player *reaches* N, not when they finish
  it. Answering buys 10–15 seconds; two rungs of buffer means one slow generation never stalls
  play.
- **Never block on the buffer.** If the player outruns generation, `GET /rung/{n}` waits on the
  in-flight task rather than starting a new one. Bounded wait, then fall back.

## Error handling

| Failure | Response |
|---|---|
| Materialize fails (API error, schema retry exhausted) | Skip tier — serve tier N+1. Losing one of 15 rungs is invisible to the player. |
| Plan fails | Real failure. Retry once, then surface honestly ("couldn't build a ladder for that — try rephrasing"). **Do not fake a lesson.** |
| Player outruns buffer | `GET /rung/{n}` waits on the in-flight task, 3s cap. Past that, end the run at current depth and card it as a completed climb. Never show a spinner mid-game. |
| Claude refuses (`stop_reason: "refusal"`) | Topic out of bounds. Same honest path as plan-failure. **Check `stop_reason` before reading content** — refusals return HTTP 200, so an unguarded `content[0]` crashes. |
| Qdrant false-positive reuse | "DCF" matching a stored "DCF for banks" spec serves subtly wrong questions. Store normalized topic text alongside the vector to reject near-misses. The cosine threshold is **calibrated against the eval set**, not picked up front — start strict (reuse rarely) and loosen only while correctness holds. A false reuse is worse than a cache miss: a miss costs one plan call, a false reuse serves wrong questions under a confident score. |
| Cost runaway | Per-run cap on materialize calls (15 + small retry allowance). A runaway loop hits a ceiling, not the card. |

## Testing

Testing splits in two.

### Deterministic units — ordinary tests, written first

`run` state machine, scoring, depth, percentile switchover at 20 runs, `library` cache hit/miss,
buffer-ahead logic. Buffer logic especially: fake the clock and the generator, assert the player
never waits.

### Generative units — schema assertions plus an eval set

Unit tests cannot answer "is this a good question." What they *can* assert, cheaply and worth
having: schema validity, exactly one correct index, four distinct options, no duplicate stems
across a ladder.

Quality needs an eval set, not tests: ~20 seed topics from the beachhead (DCF, options greeks,
org-chem mechanisms). Generate ladders, grade by hand on two axes:

1. **Correctness** — is the marked answer actually right? (This is why the exam wedge was the
   right pick — it is checkable.)
2. **Monotonicity** — is tier 12 genuinely harder than tier 7? **This is the axis that decides
   whether the mode works.** A ladder that is not ordered is a quiz with a misleading score, and
   the share card becomes a lie.

**Run this eval before wiring any UI.** If monotonicity does not hold, no frontend polish saves
it — and it is far cheaper to learn that from a script than from a stranger.

### The bar itself

The 30-second bar gets its own test: cold topic, time from `POST /runs` to first rung returned.
Assert it, don't hope for it.

## Success criteria

Stage 1 is done when:

- A stranger types a topic and is playing within 30 seconds (asserted by test, verified with a
  real person).
- The eval set passes on correctness and monotonicity.
- The brain card is good enough that testers screenshot it without being asked.

The PDF's Stage 2 gate (D7 retention ≥ 25%, k-factor > 0.3) is measured *after* this slice
ships, and gates whether to build duels and streaks at all.

## Open questions

None blocking. Deferred to Stage 2 by design: real accounts, duels, streaks, push, payments.
