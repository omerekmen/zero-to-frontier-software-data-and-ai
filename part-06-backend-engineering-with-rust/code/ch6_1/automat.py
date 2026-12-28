"""Either the guest waits for the pie, or the pie waits for the guest.

A wall with little doors, and a kitchen behind it. A new piece of pie needs ten minutes,
and nobody may leave it behind the glass for more than twenty. How many pieces should be
ready, or on their way?
"""

import heapq
import random
from collections import deque
from typing import NamedTuple

COOKING = 10.0  # minutes, from the empty door to the next piece
FRESH = 20.0  # minutes behind the glass, and then it is thrown away
AHEAD = (0, 1, 2, 3, 4, 6, 8, 12, 16, 20)


class Evening(NamedTuple):
    waited: float  # of 100 guests, so many found an empty door
    minutes: float  # and this is how long they waited, on average
    thrown_away: float  # of 100 pieces, so many


def evening(per_minute: float, ahead: int, guests: int = 200_000) -> Evening:
    """The kitchen always keeps `ahead` pieces behind the doors or on their way."""
    dice = random.Random(61)
    coming = [0.0] * ahead  # when will they be finished? The earliest one comes first
    ready: deque[float] = deque()  # since when does each piece stand there?
    now, waits, thrown_away, taken = 0.0, [], 0, 0

    def clock(until: float) -> None:
        """What the kitchen does while nobody comes."""
        nonlocal thrown_away
        while True:
            next_pie = coming[0] if coming else float("inf")
            too_old = ready[0] + FRESH if ready else float("inf")
            if min(next_pie, too_old) > until:
                return
            if next_pie <= too_old:
                ready.append(heapq.heappop(coming))
            else:
                ready.popleft()
                thrown_away += 1
                heapq.heappush(coming, too_old + COOKING)

    for _ in range(guests):
        now += dice.expovariate(per_minute)
        clock(now)
        heapq.heappush(coming, now + COOKING)  # an empty door: somebody has to cook
        if ready:
            ready.popleft()
        else:
            waits.append(heapq.heappop(coming) - now)  # this piece is already promised
        taken += 1
    share = 100 * thrown_away / (taken + thrown_away)
    return Evening(100 * len(waits) / guests, sum(waits) / max(1, len(waits)), share)


def main() -> None:
    print("One guest in a minute. A new piece needs 10 minutes, and is good for 20.\n")
    print("ahead   of 100 guests wait   for so long   of 100 pieces thrown away")
    for ahead in (0, 5, 10, 12, 15, 20, 25, 30):
        one = evening(1, ahead)
        print(
            f"{ahead:5}   {one.waited:18.0f}   {one.minutes:7.1f} min   "
            f"{one.thrown_away:25.0f}"
        )

    print("\nThree doors. Of 100 guests who wait, and of 100 pieces thrown away:\n")
    print("guests in an hour   ", "   ".join(f"{n:>2} ahead" for n in AHEAD))
    for per_hour in (6, 20, 60):
        many = [evening(per_hour / 60, ahead) for ahead in AHEAD]
        pairs = [f"{one.waited:.0f} / {one.thrown_away:.0f}" for one in many]
        print(f"{per_hour:17}   ", "   ".join(f"{pair:>8}" for pair in pairs))

    print("\nAt most one of 100 guests may find an empty door. What does this cost?\n")
    print("guests in an hour   pieces ahead   of 100 pieces thrown away")
    for per_hour in (6, 20, 60, 200, 600):
        ahead = int(per_hour / 60 * COOKING)  # so many are always on their way
        while (one := evening(per_hour / 60, ahead)).waited > 1:
            ahead += 1
        print(f"{per_hour:17}   {ahead:12}   {one.thrown_away:25.0f}")


if __name__ == "__main__":
    main()
