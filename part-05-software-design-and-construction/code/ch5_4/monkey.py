"""A monkey sits in the office, and presses buttons."""

import csv
import random
from collections import deque
from collections.abc import Callable
from itertools import product
from pathlib import Path

import states
import switches

BUTTONS: list[states.Button] = ["accept", "start", "finish", "cancel", "pay"]
SWITCHES = ["accepted", "driving", "finished", "cancelled", "paid"]
MAKES_SENSE = [
    set(),
    {"accepted"},
    {"accepted", "driving"},
    {"accepted", "finished"},
    {"accepted", "finished", "paid"},
    {"cancelled"},
    {"accepted", "cancelled"},
]


def is_on(ride: switches.Ride) -> frozenset[str]:
    return frozenset(name for name in SWITCHES if getattr(ride, name))


def play(rides: int, presses: int, seed: int) -> list[frozenset[str]]:
    """Every ride gets some random buttons. In which condition does it end?"""
    monkey = random.Random(seed)
    ends = []
    for _ in range(rides):
        ride = switches.Ride()
        for button in monkey.choices(BUTTONS, k=presses):
            getattr(ride, button)()
        ends.append(is_on(ride))
    return ends


def press(ride: switches.Ride, before: frozenset[str], button: str) -> frozenset[str]:
    for name in before:
        setattr(ride, name, True)
    getattr(ride, button)()
    return is_on(ride)


def all_ways(
    make: Callable[[], switches.Ride] = switches.Ride,
) -> dict[frozenset[str], list[str]]:
    """The shortest way to everything that can be reached (chapter 4.12)."""
    start: frozenset[str] = frozenset()
    ways: dict[frozenset[str], list[str]] = {start: []}
    waiting = deque([start])
    while waiting:
        here = waiting.popleft()
        for button in BUTTONS:
            there = press(make(), here, button)
            if there not in ways:
                ways[there] = [*ways[here], button]
                waiting.append(there)
    return ways


def play_with_states(rides: int, presses: int, seed: int) -> set[str]:
    monkey = random.Random(seed)
    ends: set[str] = set()
    for _ in range(rides):
        ride = states.Ride()
        for button in monkey.choices(BUTTONS, k=presses):
            try:
                ride.press(button)
            except ValueError:
                continue
        ends.add(ride.state)
    return ends


def words(on: frozenset[str]) -> str:
    return " + ".join(name for name in SWITCHES if name in on) or "nothing"


def save(ways: dict[frozenset[str], list[str]]) -> None:
    with Path("monkey.csv").open("w", newline="") as file:
        table = csv.writer(file)
        table.writerow([*SWITCHES, "makes_sense", "reached", "shortest_way"])
        for lamps in product([0, 1], repeat=len(SWITCHES)):
            on = frozenset(n for n, lamp in zip(SWITCHES, lamps, strict=True) if lamp)
            way = " ".join(ways.get(on, []))
            table.writerow([*lamps, int(on in MAKES_SENSE), int(on in ways), way])


if __name__ == "__main__":
    ends = play(rides=10_000, presses=6, seed=54)
    nonsense = [end for end in ends if end not in MAKES_SENSE]
    print("Five switches. 10,000 rides, and 6 random buttons for each of them:")
    print(f"  rides that cannot exist: {len(nonsense)}")

    ways = all_ways()
    wrong = {on: way for on, way in ways.items() if on not in MAKES_SENSE}
    print("All ways, with as many buttons as you like:")
    print(f"  combinations of five switches: {2 ** len(SWITCHES)}")
    print(f"  the monkey can reach:          {len(ways)}")
    print(f"  of them make sense:            {len(ways) - len(wrong)}")
    print("Some that do not:")
    for on in [
        frozenset({"accepted", "driving", "cancelled"}),
        frozenset({"accepted", "finished", "cancelled"}),
        frozenset({"accepted", "finished", "cancelled", "paid"}),
        frozenset({"accepted", "driving", "finished", "paid"}),
    ]:
        print(f"  {words(on)}: {', '.join(wrong[on])}")
    save(ways)

    print("One state. The same rides, and the same buttons:")
    print(f"  states: {', '.join(sorted(play_with_states(10_000, 6, 54)))}")
