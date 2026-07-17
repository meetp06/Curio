"""Generate ladders for the seed topics and write them to JSONL for grading.

Usage: python -m evals.run_eval
Provider follows LLM_PROVIDER (default "groq", free). ~20 plan + 60 materialize
calls. Free on Groq's tier (but slow — the 8000 TPM free limit rate-limits the
batch), a few dollars on Anthropic.

Env knobs:
  EVAL_MAX_TOPICS=5   grade a fast sample instead of all 20 (free tier is slow)
"""
import json
import os
import pathlib
import time

from curio.materializer import materialize
from curio.planner import plan
from curio.providers import make_client
from evals.seed_topics import SEED_TOPICS

OUT = pathlib.Path(__file__).parent / "out"
# Grade three widely-spaced tiers per topic. If 3/8/14 are correctly ordered,
# the ladder is ordered; grading all 15 costs 5x for little extra signal.
SAMPLE_TIERS = [3, 8, 14]


def main() -> None:
    OUT.mkdir(exist_ok=True)
    client = make_client()  # Groq or Anthropic per LLM_PROVIDER
    path = OUT / "ladders.jsonl"

    limit = int(os.getenv("EVAL_MAX_TOPICS", "0")) or len(SEED_TOPICS)
    topics = SEED_TOPICS[:limit]
    print(f"generating {len(topics)} of {len(SEED_TOPICS)} topics\n")

    with path.open("w") as f:
        for topic in topics:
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
            f.flush()  # durable per topic — a rate-limit death loses nothing
            print(f"  ok ({plan_seconds:.1f}s to plan)")

    print(f"\nwrote {path}")
    print("now run: python -m evals.grade")


if __name__ == "__main__":
    main()
