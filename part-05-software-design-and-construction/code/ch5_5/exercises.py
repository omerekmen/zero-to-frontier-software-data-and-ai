"""Checks the answers to the exercises that can be calculated."""

import calendar
import random
from collections import Counter
from collections.abc import Callable, Iterator
from itertools import combinations

import search
from flaky import false_alarm
from green import worst
from mutants import mutants

LARGE_CAR = "def large(guests, bags): return guests > 4 or bags > 5"
FREE = "def free(age, with_parent): return age < 6 and with_parent"


def fewest_tests(source: str, name: str, cases: list[tuple[object, ...]]) -> str:
    """The smallest set of cases in which every mutant answers differently somewhere."""

    def run(program: str, case: tuple[object, ...]) -> object:
        names: dict[str, Callable[..., object]] = {}
        exec(program, names)  # noqa: S102 - our own programs
        return names[name](*case)

    seen = [
        {c for c in cases if run(m.program, c) != run(source, c)}
        for m in mutants(source)
    ]
    for size in range(1, len(cases) + 1):
        for some in combinations(cases, size):
            if all(noticed & set(some) for noticed in seen):
                return f"{len(seen)} mistakes, and {size} tests are enough: {some}"
    raise ValueError("some mistakes cannot be noticed")


def with_random_steps(case: search.Case, lowest: search.Case) -> Iterator[search.Case]:
    """Exercise 9: when nothing else helps, try some smaller numbers by chance."""
    yield from old_smaller(case, lowest)
    dice = random.Random(sum(case))
    for _ in range(30):
        smaller = tuple(map(dice.randint, lowest, case))
        if smaller != case:
            yield smaller


old_smaller = search.smaller


def ends() -> dict[search.Case, int]:
    ways = (
        search.search(search.fair, (0, 1), (20_000, 50), seed) for seed in range(1000)
    )
    return dict(Counter(way[-1] for way in ways).most_common(2))


def is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def main() -> None:
    corner = [(age, parent) for age in range(3, 9) for parent in (True, False)]
    print(" 2.", fewest_tests(FREE, "free", list(corner)))
    grid = [(guests, bags) for guests in range(3, 7) for bags in range(4, 8)]
    print(" 8.", fewest_tests(LARGE_CAR, "large", list(grid)))
    print(" 9. before:", ends())
    search.smaller = with_random_steps
    print("    after: ", ends())
    search.smaller = old_smaller
    print(f"12. 300 green tests: at most {worst(300):.2%} are wrong")
    wrong = [y for y in range(1, 10_000) if is_leap(y) != calendar.isleap(y)]
    print(f"13. 9,999 years, and {len(wrong)} of them are wrong")
    print(f"15. false alarms: {false_alarm(2000, 1e-4):.1%} of the runs,")
    print(f"    {50 * false_alarm(2000, 1e-4):.1f} on a day with 50 runs")
    print(
        f"    for 1 percent, a test may lie once in {1 / (1 - 0.99 ** (1 / 2000)):,.0f} runs"
    )
    small, medium, large = 4000 * 0.0002, 300 * 0.004, 60 * 2.0
    print(f"16. {small:.1f} s, {medium:.1f} s and {large:.0f} s")


if __name__ == "__main__":
    main()
