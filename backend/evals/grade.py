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
