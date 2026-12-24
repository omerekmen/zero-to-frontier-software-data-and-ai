"""The city of chapter 4.11 again, but now some streets are slow. Which way is the quickest?"""

import math
import random
from collections.abc import Hashable
from heapq import heappop, heappush
from itertools import pairwise

type Crossing = tuple[int, int]
type City[C] = dict[C, dict[C, int]]  # how many minutes to each neighbour?

WIDTH, HEIGHT = 28, 12
BEN, ANA = (3, 9), (24, 3)

SMALL: City[str] = {  # the example for the pencil
    "Ben": {"C": 7, "D": 2},
    "C": {"Ben": 7, "D": 3, "E": 1},
    "D": {"Ben": 2, "C": 3, "E": 8},
    "E": {"C": 1, "D": 8, "Ana": 4},
    "Ana": {"E": 4},
}


def build(width: int, height: int, closed: float, seed: int) -> City[Crossing]:
    """The same streets as in chapter 4.11. Each of them takes from one to nine minutes."""
    dice, clock = random.Random(seed), random.Random(74 + seed)
    city: City[Crossing] = {(x, y): {} for y in range(height) for x in range(width)}
    for x, y in city:
        for there in ((x + 1, y), (x, y + 1)):
            if there in city and dice.random() >= closed:
                minutes = clock.choice([1, 1, 2, 2, 3, 5, 9])
                city[x, y][there] = city[there][x, y] = minutes
    return city


def quickest[C: Hashable](city: City[C], start: C) -> tuple[dict[C, int], dict[C, C]]:
    """After how many minutes can we be at every crossing, and from where do we come?"""
    minutes, came_from = {start: 0}, {start: start}
    waiting: list[tuple[int, C]] = [(0, start)]
    while waiting:
        now, here = heappop(waiting)  # who is next?
        if now > minutes[here]:
            continue  # an old note: we have been here already, and earlier
        for there, takes in city[here].items():
            if now + takes < minutes.get(there, math.inf):
                minutes[there] = now + takes
                came_from[there] = here
                heappush(waiting, (now + takes, there))
    return minutes, came_from


def way[C](came_from: dict[C, C], goal: C) -> list[C]:
    """From the goal back to the start, always to the crossing before."""
    steps = [goal]
    while came_from[steps[-1]] != steps[-1]:
        steps.append(came_from[steps[-1]])
    return steps[::-1]


def takes[C](city: City[C], steps: list[C]) -> int:
    return sum(city[a][b] for a, b in pairwise(steps))


if __name__ == "__main__":
    minutes, back = quickest(SMALL, "Ben")
    print("The small city:", minutes)
    print(" -> ".join(way(back, "Ana")))

    city = build(WIDTH, HEIGHT, 0.35, 5)
    quick = way(quickest(city, BEN)[1], ANA)
    # The wave of chapter 4.11 is the same function, if every street takes one minute.
    same = {here: dict.fromkeys(there, 1) for here, there in city.items()}
    short = way(quickest(same, BEN)[1], ANA)
    print(f"\n{len(city)} crossings, {sum(map(len, city.values())) // 2} streets")
    for name, steps in (("the fewest streets", short), ("the quickest way", quick)):
        print(f"{name}: {len(steps) - 1} streets, {takes(city, steps)} minutes")
