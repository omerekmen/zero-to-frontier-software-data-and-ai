"""The programs behind some of the answers.

python3.15 exercises.py
"""

import random
from collections import Counter, OrderedDict
from math import cos, exp, log, radians, sqrt

from old import formula
from scenes import CASTS, Paper, Steps, World, all_orders, looks, wipes_before

ASKED = "abcddcefdc"


def small_rooms() -> None:
    """Room for three notes. Big letters find one."""

    def longest_quiet() -> str:
        here: OrderedDict[str, None] = OrderedDict()
        told = ""
        for page in ASKED:
            told += page.upper() if page in here else page
            here[page] = None
            here.move_to_end(page)
            if len(here) > 3:
                here.popitem(last=False)
        return told

    def with_a_hand() -> str:
        row: list[str] = []  # the oldest one first
        marks: set[str] = set()
        hand, told = 0, ""
        for page in ASKED:
            if page in row:
                marks.add(page)
                told += page.upper()
                continue
            told += page
            if len(row) == 3:
                while row[hand] in marks:
                    marks.remove(row[hand])
                    hand = (hand + 1) % 3
                del row[hand]
                hand %= 3
            row.append(page)
        return told

    print(f"6. LRU {longest_quiet()}, with a hand {with_a_hand()}")


def squares() -> None:
    """The place of a guest stands in the key. How many different keys are there in Lisbon?"""
    for step in (0.001, 0.01):
        north = 111_000 * step  # metres
        east = north * cos(radians(38.7))
        keys = 100e6 / (north * east)  # Lisbon has 100 square kilometres
        hits, _, _ = formula(40_000 / keys / (24 * 60), 1)
        print(
            f"7. {step} degrees: {north:,.0f} by {east:,.0f} metres, {keys:,.0f} keys, {100 * hits:.1f} hits"
        )


def wipes_twice(world: World, name: str) -> Steps:
    """Once before the change, and once after it."""
    world.wipe()
    yield None
    world.change()
    yield None
    world.wipe()


def twice() -> None:
    """Is it better to wipe a note twice?"""
    # Whoever falls after the change has only done what the second line of the table says.
    ways = {"nobody falls": wipes_twice, "he falls after the change": wipes_before}
    for name, way in ways.items():
        orders = all_orders(Paper, {"R": looks, "W": way}, CASTS["one change"])
        ends = Counter(played.right for played in orders)
        print(f"9. {name}: {ends[False]} of {ends.total()} orders are wrong")


def early(asks: float, walk: float, beta: float = 1.0) -> float:
    """Every guest throws dice. How often is there no new note when the old one gets too old?"""
    dice = random.Random(68)
    late, rounds = 0, 20_000
    for _ in range(rounds):
        gap = 40 * walk  # so long before the end, we begin to look
        while gap > 0:
            if -walk * beta * log(1 - dice.random()) > gap:
                break  # he goes for a new one
            gap -= dice.expovariate(asks)
        else:
            late += 1
    return late / rounds


if __name__ == "__main__":
    print(f"4. {1 + 0.01 * 20:.2f} ms and {0.01 + 0.05 * 20:.2f} ms")
    print(f"5. {100 * formula(9, 3 / 24)[2]:.1f} of 100 are wrong")
    small_rooms()
    squares()
    twice()
    for beta in (1, 2):
        print(
            f"13. beta = {beta}: in {100 * early(200, 0.012, beta):.1f} of 100 cases, nobody goes before the"
            f" end; the formula says {100 * exp(-200 * 0.012 * beta):.1f}"
        )
    for asks, price in ((200, 10), (800, 10), (200, 1_000)):
        best = sqrt(2 * 12_000 / (asks * 900 / 86_400 * price))
        print(
            f"16. {asks} questions a second, {price} µs for a wrong answer: {best:.1f} s"
        )
