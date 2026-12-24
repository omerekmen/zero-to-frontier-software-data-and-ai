"""The map of a small city as a graph, and the way with the fewest streets from Ben to Ana."""

import random
from collections import deque
from itertools import pairwise

type Crossing = tuple[int, int]
type City = dict[Crossing, list[Crossing]]  # which crossings are one street away?

WIDTH, HEIGHT = 28, 12
BEN, ANA = (3, 9), (24, 3)


def build(width: int, height: int, closed: float, seed: int) -> City:
    """Streets like a chessboard. Some of them are closed, for both directions."""
    dice = random.Random(seed)
    city: City = {(x, y): [] for y in range(height) for x in range(width)}
    for x, y in city:
        for there in ((x + 1, y), (x, y + 1)):
            if there in city and dice.random() >= closed:
                city[x, y].append(there)
                city[there].append((x, y))
    return city


def wave(city: City, start: Crossing) -> dict[Crossing, Crossing]:
    """From where does the wave reach each crossing for the first time?"""
    came_from = {start: start}
    queue = deque([start])
    while queue:
        here = queue.popleft()
        for there in city[here]:
            if there not in came_from:
                came_from[there] = here
                queue.append(there)
    return came_from


def way(came_from: dict[Crossing, Crossing], goal: Crossing) -> list[Crossing]:
    """From the goal back to the start, always to the crossing before."""
    steps = [goal]
    while came_from[steps[-1]] != steps[-1]:
        steps.append(came_from[steps[-1]])
    return steps[::-1]


def draw(city: City, steps: list[Crossing]) -> str:
    """The map as text: o is a crossing, and # stands on our way."""
    streets = {way for a, b in pairwise(steps) for way in ((a, b), (b, a))}
    lines = []
    for y in range(HEIGHT):
        row, below = "", ""
        for x in range(WIDTH):
            here, right, down = (x, y), (x + 1, y), (x, y + 1)
            row += "#" if here in steps else "o"
            row += (
                "#" if (here, right) in streets else "-" if right in city[here] else " "
            )
            below += (
                "#" if (here, down) in streets else "|" if down in city[here] else " "
            )
            below += " "
        lines += [row, below]
    return "\n".join(line.rstrip() for line in lines if line.strip())


if __name__ == "__main__":
    city = build(WIDTH, HEIGHT, 0.35, 5)
    came_from = wave(city, BEN)
    steps = way(came_from, ANA)
    print(
        f"{len(city)} crossings, and {sum(map(len, city.values())) // 2} open streets"
    )
    print(
        f"The wave reaches {len(came_from)} crossings. Ana is {len(steps) - 1} streets away."
    )
    print(draw(city, steps))
