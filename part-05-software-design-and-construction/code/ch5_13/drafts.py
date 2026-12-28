"""The third draft is green at last. How much is this worth?

python3.15 drafts.py FOLDER     (the folder of long_tasks.py)
"""

import math
import random
import sys
from collections import Counter
from itertools import product
from pathlib import Path

from long_tasks import load, tasks


def worth(draft: int, through: float, a: float = 1.0, b: float = 1.0) -> float:
    """The chance that the first green draft is right, if it is the first, second, third ... one.

    With a = b = 1, we know nothing about the assistant, and the odds are 1 : (draft * through).
    """
    odds = a / (through * (b + draft - 1))
    return odds / (1 + odds)


def dice(through: float, rounds: int = 400_000) -> dict[int, float]:
    """The same with dice. Every task has its own chance, and nobody knows it."""
    random.seed(13)
    green, right = Counter[int](), Counter[int]()
    for _ in range(rounds):
        chance = random.random()
        for draft in range(1, 11):
            if random.random() < chance:
                green[draft] += 1
                right[draft] += 1
                break
            if random.random() < through:
                green[draft] += 1
                break
    return {draft: right[draft] / green[draft] for draft in range(1, 11)}


def fit(results: list[tuple[int, int]]) -> tuple[float, float]:
    """Which a and b explain best how often each task was right, and how often it was tried?"""

    def fits(a: float, b: float) -> float:
        whole = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        return sum(
            whole
            + math.lgamma(a + right)
            + math.lgamma(b + tries - right)
            - math.lgamma(a + b + tries)
            for right, tries in results
        )

    a, b, width = 1.0, 1.0, 2.0
    while width > 0.0005:  # look around on a grid, and then with a finer one
        around = [math.exp(width * step / 4) for step in range(-4, 5)]
        a, b = max(
            ((a * x, b * y) for x, y in product(around, around)),
            key=lambda pair: fits(*pair),
        )
        width /= 2
    return a, b


def main(folder: Path) -> None:
    print("Nobody knows how good the assistant is with this kind of task.")
    print("Of 100 drafts that are green for the first time, so many are right:")
    print("green at draft      " + "".join(f"{draft:5}" for draft in range(1, 11)))
    for through in (0.3, 0.1, 0.02):
        thrown = dice(through)
        print(
            f"lets through {100 * through:3.0f} %  "
            + "".join(f"{100 * worth(d, through):5.0f}" for d in range(1, 11))
        )
        print(
            "   with dice        "
            + "".join(f"{100 * thrown[d]:5.0f}" for d in range(1, 11))
        )

    newest = tasks(
        [run for run in load(folder) if run.who == "Claude Opus 4.6 (Inspect)"]
    )
    long = [tries for tries in newest.values() if tries[0].minutes >= 60]
    a, b = fit([(sum(run.right for run in tries), len(tries)) for tries in long])
    print(f"\nReal tasks of more than one hour ({len(long)}): a = {a:.2f}, b = {b:.2f}")
    print("right at the next try, after 0, 1, 2 and 3 red ones: ", end="")
    print("  ".join(f"{100 * a / (a + b + red):.0f}" for red in range(4)))
    for through in (0.3, 0.1, 0.02):
        print(
            f"lets through {100 * through:3.0f} %  "
            + "".join(f"{100 * worth(d, through, a, b):5.0f}" for d in range(1, 11))
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
