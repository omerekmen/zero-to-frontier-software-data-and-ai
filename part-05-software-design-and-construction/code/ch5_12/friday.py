"""Selim says Friday. What do his last twelve jobs say?"""

import random
from collections import Counter
from collections.abc import Sequence

# days: what he had said, and how long it took
PAST = [(1, 1), (2, 2), (1, 3), (3, 3), (4, 5), (1, 1),
        (5, 4), (2, 5), (1, 1), (3, 4), (2, 2), (2, 3)]  # fmt: skip
STEPS = [1, 1, 1, 1, 1]  # five steps, one for each day until Friday
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]


def play(
    steps: Sequence[float], past: Sequence[tuple[float, float]], rounds: int = 10_000
) -> list[float]:
    """For every step, draw one of the old jobs: it goes wrong just as that one did."""
    rng = random.Random(512)
    factors = [real / said for said, real in past]
    return sorted(
        sum(step * rng.choice(factors) for step in steps) for _ in range(rounds)
    )


def weekday(days: float) -> str:
    """Day 5 is Friday, and day 6 is the next Monday."""
    whole = max(1, -int(-days // 1))
    weeks, day = divmod(whole - 1, 5)
    return DAYS[day] + (f" of week {weeks + 1}" if weeks else "")


def main() -> None:
    print(f"five steps, each on time in 8 of 10 cases: all of them in {0.8**5:.0%}")
    on_time = sum(real <= said for said, real in PAST)
    print(f"Selim was on time {on_time} times out of {len(PAST)}\n")
    futures = play(STEPS, PAST)
    calendar = Counter(weekday(days) for days in futures)
    so_far = 0
    for day in range(5, 13):
        so_far = sum(days <= day for days in futures)
        bar = "#" * round(calendar[weekday(day)] / 100)
        print(f"{weekday(day):13} {so_far / len(futures):4.0%}  {bar}")


if __name__ == "__main__":
    main()
