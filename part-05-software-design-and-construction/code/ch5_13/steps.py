"""What a sieve is worth, for one step and for twenty."""

import csv
from pathlib import Path


def after(right: float, through: float) -> float:
    """A draft has passed the sieve. How likely is it that it is right? This is Bayes' rule, chapter 1.7."""
    return right / (right + (1 - right) * through)


def drafts(right: float, through: float) -> float:
    """So many drafts are needed on average, until one passes."""
    return 1 / (right + (1 - right) * through)


def measured() -> dict[str, float]:
    """How much of our typical mistakes gets through, from sieves/mistakes.csv."""
    with (Path(__file__).parent / "sieves" / "mistakes.csv").open(newline="") as file:
        held = [
            r["held back by"]
            for r in csv.DictReader(file)
            if r["version"] == "own types" and r["kind"] != "none"
        ]
    types = 1 - held.count("types") / len(held)
    return {
        "no sieve": 1.0,
        "types": types,
        "types, happy tests": types - held.count("happy") / len(held),
    }


def main() -> None:
    for right in (0.7, 0.9):
        print(f"A draft is right in {100 * right:.0f} of 100 cases:")
        print(
            "sieves                  lets through   then right   drafts   20 steps all right"
        )
        for name, through in {**measured(), "and some strict ones": 0.02}.items():
            good = after(right, through)
            print(
                f"{name:23}{100 * through:10.0f} %{100 * good:11.1f} %{drafts(right, through):9.2f}{100 * good**20:15.0f} %"
            )
        print()


if __name__ == "__main__":
    main()
