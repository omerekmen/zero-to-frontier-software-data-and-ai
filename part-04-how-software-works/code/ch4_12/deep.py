"""How deep can a function call itself, and what if a stranger decides about the depth?"""

import json
import resource
import sys

type Box = list[Box]  # a box that may contain other boxes


def queue(people: int) -> int:
    """How many stand before me? I ask the next one, and add one to his answer."""
    if people == 0:
        return 0
    return queue(people - 1) + 1


def count(box: Box) -> int:
    """This box, and all boxes in it."""
    return 1 + sum(count(inside) for inside in box)


def count_with_a_pile(box: Box) -> int:
    number, pile = 0, [box]
    while pile:
        pile += pile.pop()  # out with one box, and in with everything inside
        number += 1
    return number


def brackets(text: str) -> int:
    """How deep are the brackets? One walk, before anybody reads the letter."""
    depth = deepest = 0
    for letter in text:
        depth += (letter in "[{") - (letter in "]}")
        deepest = max(deepest, depth)
    return deepest


if __name__ == "__main__":
    print("the limit of Python:", sys.getrecursionlimit())
    print("a queue of   900:", queue(900))
    try:
        queue(5_000)
    except RecursionError as error:
        print("a queue of 5,000: RecursionError,", error)
    sys.setrecursionlimit(1_000_100)
    before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss  # in KiB
    print(f"with a higher limit: {queue(1_000_000):,}", end=", ")
    more = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - before
    print(f"and about {round(more * 1_024 / 1e7) * 10} bytes for each call")
    sys.setrecursionlimit(1_000)

    letter = "[" * 20_000 + "]" * 20_000
    print(
        f"\na letter with 40,000 bytes, and {brackets(letter):,} boxes in each other:"
    )
    boxes: Box = json.loads(letter)
    print(f"json can read it, and with a pile we count {count_with_a_pile(boxes):,}")
    try:
        count(boxes)
    except RecursionError as error:
        print("with calls: RecursionError,", error)
