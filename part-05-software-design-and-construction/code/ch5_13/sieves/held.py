"""Which sieve has held back which mistake? The table mistakes.csv comes from break_it.py."""

import csv
from collections import Counter, defaultdict
from pathlib import Path

NAMES = {
    "plain": "Python, everything is an int",
    "own types": "Python, with types of its own",
    "rust": "Rust, with types of its own",
}
SIEVES = ("types", "happy", "strict", "nobody")


def main() -> None:
    with (Path(__file__).parent / "mistakes.csv").open(newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["kind"] != "none"]
    for version, name in NAMES.items():
        kinds: defaultdict[str, Counter[str]] = defaultdict(Counter)
        for row in rows:
            if row["version"] == version:
                kinds[row["kind"]][row["held back by"]] += 1
        print(f"{name:32} types   happy tests   strict tests   nobody")
        for kind, held in sorted(
            kinds.items(), key=lambda item: -item[1]["types"] / item[1].total()
        ):
            print(
                f"   {kind:18}{held.total():6} {held['types']:9}{held['happy']:14}{held['strict']:15}{held['nobody']:9}"
            )
        held = sum(kinds.values(), Counter[str]())
        print(
            f"   {'all of them':18}{held.total():6} {held['types']:9}{held['happy']:14}{held['strict']:15}{held['nobody']:9}\n"
        )
    print("What it had forgotten, in Python with types of its own:")
    for row in rows:
        if row["version"] == "own types" and row["kind"] == "forgotten":
            print(f"   {row['what']:40} held back by: {row['held back by']}")


if __name__ == "__main__":
    main()
