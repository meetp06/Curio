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
