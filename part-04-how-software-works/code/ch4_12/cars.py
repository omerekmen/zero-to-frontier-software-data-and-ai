"""The question of the interview: how many cars were on the road at the same time, at most?"""

import random
import time
from itertools import accumulate

type Ride = tuple[int, int]  # start and end, in minutes after midnight


def at_every_start(rides: list[Ride]) -> int:
    """The number can only grow when a ride starts. So we count at every start."""
    return max(
        (sum(start <= now < end for start, end in rides) for now, _ in rides), default=0
    )


def one_walk(rides: list[Ride]) -> int:
    """Sorts all starts and ends together, and walks once through the day."""
    events = [(start, +1) for start, _ in rides] + [(end, -1) for _, end in rides]
    on_the_road = accumulate(change for _, change in sorted(events))
    return max(on_the_road, default=0)


def a_day(rides: int, dice: random.Random) -> list[Ride]:
    starts = [dice.randrange(1_380) for _ in range(rides)]
    return [(start, start + dice.randrange(5, 60)) for start in starts]


if __name__ == "__main__":
    for example in ([(0, 30), (10, 20), (20, 40), (35, 50)], [(0, 10), (10, 20)], []):
        print(example, "->", one_walk(example))
        assert at_every_start(example) == one_walk(example)

    dice = random.Random(1)
    print("\n  rides   at every start      one walk")
    for number in (1_000, 2_000, 4_000):
        rides = a_day(number, dice)
        times = []
        for solve in (at_every_start, one_walk):
            begin = time.perf_counter()
            answer = solve(rides)
            times.append((time.perf_counter() - begin) * 1e3)
        assert answer == at_every_start(rides)
        print(f"{number:7,}{times[0]:14.0f} ms{times[1]:11.1f} ms")
