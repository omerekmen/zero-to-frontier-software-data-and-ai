"""A shop with 63,000 things. Before each new one, the program asks: is it already there?"""

import random
import time
from collections.abc import Callable

THINGS = 63_000


def with_a_list(things: list[int]) -> list[int]:
    shop: list[int] = []
    for thing in things:
        if thing not in shop:  # looks at everything that is already there
            shop.append(thing)
    return shop


def with_a_set(things: list[int]) -> list[int]:
    shop: list[int] = []
    known: set[int] = set()
    for thing in things:
        if thing not in known:  # goes to the right hook at once
            known.add(thing)
            shop.append(thing)
    return shop


def seconds(way: Callable[[list[int]], list[int]], things: list[int]) -> float:
    begin = time.perf_counter()
    assert way(things) == things  # there is nothing twice
    return time.perf_counter() - begin


if __name__ == "__main__":
    things = random.Random(1).sample(range(10**9), THINGS)
    print(f"{THINGS * (THINGS - 1) // 2:,} comparisons")
    for way in with_a_list, with_a_set:
        print(f"{way.__name__.replace('_', ' '):12}{seconds(way, things):8.3f} s")
