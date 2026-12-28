"""What do people mean when they say "probably"? 5,174 of them have named a number."""

import csv
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
ASKED = (
    "almost certain",
    "highly likely",
    "likely",
    "probable",
    "better than even",
    "realistic possibility",
    "may happen",
    "unlikely",
    "highly unlikely",
)

type Answers = dict[int, int]  # how many people have said this number


def read() -> dict[str, Answers]:
    found: dict[str, Answers] = defaultdict(dict)
    with (HERE / "words" / "answers.csv").open(newline="") as file:
        for row in csv.DictReader(file):
            found[row["words"]][int(row["percent"])] = int(row["people"])
    return found


def border(answers: Answers, share: float) -> int:
    """The smallest number that at least this share of the people does not exceed."""
    needed = share * sum(answers.values())
    for percent in sorted(answers):
        needed -= answers[percent]
        if needed <= 0:
            return percent
    raise ValueError(share)


def far_apart(answers: Answers, points: int = 20) -> float:
    """Take two of the people. How often are their numbers further apart than this?"""
    everybody = sum(answers.values())
    pairs = sum(
        one * other
        for a, one in answers.items()
        for b, other in answers.items()
        if abs(a - b) > points
    )
    return pairs / everybody**2


def again(one: str, other: str) -> tuple[int, int]:
    """The same two words came back later. How many people chose the other one now?"""
    with (HERE / "words" / "again.csv").open(newline="") as file:
        for row in csv.DictReader(file):
            if (row["one"], row["other"]) == (one, other):
                return int(row["people"]), int(row["changed"])
    raise KeyError(one, other)


def main() -> None:
    answers = read()
    print(f"what do {sum(answers['likely'].values()):,} people mean, in percent?")
    print(f"{'':24}nine of ten say   the middle   two of them are far apart")
    for words in ASKED:
        heard = answers[words]
        low, middle, high = (border(heard, share) for share in (0.05, 0.5, 0.95))
        far = f"{far_apart(heard):.0%}".rjust(18)
        print(f"  {words:22}{low:5} to {high:3}{middle:13}{far}")
    people, changed = again("likely", "probable")
    print("\nlikely or probable, what is more? The same question came back later,")
    print(f"and {changed} of {people} people chose the other one")


if __name__ == "__main__":
    main()
