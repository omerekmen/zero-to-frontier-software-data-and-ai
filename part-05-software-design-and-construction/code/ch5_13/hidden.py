"""Green, because it is right? Or green, because the helper has tried until it was green?"""

import math
import random
from functools import cache

from helper import MINUTES, RIGHT, Values, programs


@cache
def everything() -> tuple[list[Values], list[int]]:
    """All programs. And for every minute a long row of bits: which of them are right there?"""
    known = list(programs())
    return known, [
        sum(
            1 << place
            for place, values in enumerate(known)
            if values[minutes] == RIGHT[minutes]
        )
        for minutes in MINUTES
    ]


def first_green(seen: list[int]) -> Values:
    known, right = everything()
    green = -1
    for minutes in seen:
        green &= right[minutes]
    # the lowest bit is the shortest program
    return known[(green & -green).bit_length() - 1]


def round_of(tests: int, rng: random.Random) -> tuple[float, float]:
    """Draw tests, let the helper work, and draw just as many that it has not seen."""
    values = first_green(rng.choices(MINUTES, k=tests))
    red = sum(
        values[minutes] != RIGHT[minutes] for minutes in rng.choices(MINUTES, k=tests)
    )
    wrong = sum(a != b for a, b in zip(values, RIGHT, strict=True))
    return red / tests, wrong / len(MINUTES)


def needed(wrong: float, tried: int = 1, doubt: float = 0.05) -> int:
    """So many tests, drawn at random, until 'green' means: wrong in less than this share of all cases."""
    return math.ceil((math.log(tried) + math.log(1 / doubt)) / wrong)


def main() -> None:
    rng = random.Random(13)
    print("tests     the tests that it     as many tests that     in truth, it")
    print("          has seen: red         it has not seen: red   is wrong in")
    for tests in (1, 2, 3, 5, 10, 20):
        results = [round_of(tests, rng) for _ in range(4000)]
        new, truth = (
            100 * sum(column) / len(results) for column in zip(*results, strict=True)
        )
        print(f"{tests:5}{0:14} of 100{new:17.0f} of 100{truth:15.0f} of 100")

    print(
        "\nSo many tests have to be green, until it is wrong in less than 5 of 100 cases:"
    )
    print(
        f"for one program, written before anybody has seen a test:       {needed(0.05)}"
    )
    print(
        f"for the best of {len(programs()):,} programs, tried until it is green: {needed(0.05, len(programs()))}"
    )


if __name__ == "__main__":
    main()
