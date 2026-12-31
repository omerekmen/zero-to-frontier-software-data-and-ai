"""We remember an answer. How many walks do we save, and how often is the answer wrong?

python3.15 hotel.py
"""

import random
from bisect import bisect_right
from collections.abc import Sequence

DAY = 24 * 60 * 60
FOREVER = float("inf")
TIMES = {
    "not at all": 0.0,
    "for 10 seconds": 10.0,
    "for 1 minute": 60.0,
    "for 10 minutes": 600.0,
    "for 1 hour": 3600.0,
    "until the bell rings": FOREVER,
}


def day(
    questions: Sequence[float], changes: Sequence[float], good_for: float
) -> tuple[int, int, float]:
    """So many walks to the shelf, so many wrong answers, and the longest time that one was wrong.

    If a note is good for ever, somebody rings for every change, and then we wipe it.
    """
    walks = wrong = 0
    longest, written = 0.0, -FOREVER
    for now in questions:
        first = bisect_right(changes, written)  # the first change after our note
        changed = first < len(changes) and changes[first] <= now
        if now - written >= good_for or (good_for == FOREVER and changed) or not walks:
            walks += 1
            written = now
        elif changed:
            wrong += 1
            longest = max(longest, now - changes[first])
    return walks, wrong, longest


def show(name: str, questions: Sequence[float], changes: Sequence[float]) -> None:
    """One table for one page."""
    print(f"{name}: {len(questions):,} questions a day, and {len(changes):,} changes")
    print(
        f"{'  we remember it':24}{'walks':>10}{'wrong answers':>16}{'oldest mistake':>18}"
    )
    for how, good_for in TIMES.items():
        walks, wrong, longest = day(questions, changes, good_for)
        print(f"  {how:22}{walks:>10,}{wrong:>16,}{longest:>16,.0f} s")


if __name__ == "__main__":
    dice = random.Random(68)
    clock = [5.0 * n for n in range(DAY // 5)]
    show(
        "what the hotel has lost", clock, sorted(dice.uniform(0, DAY) for _ in range(9))
    )
    print()
    guests = sorted(dice.uniform(0, DAY) for _ in range(40_000))
    cars = sorted(dice.uniform(0, DAY) for _ in range(20_000))
    show("how many cars are free at the harbour", guests, cars)
