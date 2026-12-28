"""A helper that cannot read, understands nothing, and never gets tired.

It knows five things: the number of minutes *m*, and the numbers 0, 1, 3 and 30. It builds every program
out of them, beginning with the shortest ones, and keeps those that behave differently.
"""

from collections.abc import Callable, Iterator
from functools import cache
from operator import add, gt, mul, sub

MINUTES = range(21)  # we look at 0 to 20 minutes of waiting
NUMBERS = (0, 1, 3, 30)
type Values = tuple[int, ...]  # what a program answers for 0, 1, 2, ... 20 minutes


def right(minutes: int) -> int:
    """What Lena really wants: three minutes are free, and then every minute costs 30 cents."""
    return 30 * max(0, minutes - 3)


RIGHT: Values = tuple(right(minutes) for minutes in MINUTES)


@cache
def programs(largest: int = 5) -> dict[Values, str]:
    """All programs with at most `largest` pieces, the shortest first. What does the same counts once."""
    known: dict[Values, str] = {}
    sizes: list[dict[Values, str]] = [{}]
    for size in range(1, largest + 1):
        sizes.append({})
        for values, text in build(size, sizes):
            if values not in known and max(map(abs, values)) < 1_000_000:
                known[values] = sizes[size][values] = text
    return known


def build(size: int, sizes: list[dict[Values, str]]) -> Iterator[tuple[Values, str]]:
    if size == 1:
        yield tuple(MINUTES), "m"
        yield from ((tuple([number] * len(MINUTES)), str(number)) for number in NUMBERS)
    for left in range(1, size):
        for a, x in [*sizes[left].items()]:
            for b, y in [*sizes[size - left].items()]:
                yield both(sub, a, b), f"({x} - {y})"
                if left <= size - left:  # for the others, the order does not matter
                    yield both(add, a, b), f"({x} + {y})"
                    yield both(mul, a, b), f"({x} * {y})"
                    yield both(max, a, b), f"max({x}, {y})"
                    yield both(min, a, b), f"min({x}, {y})"
    for left in range(1, size - 2):  # two pieces are needed for the question itself
        for asked, question in questions(sizes[1]).items():
            for a, x in [*sizes[left].items()]:
                for b, y in [*sizes[size - 2 - left].items()]:
                    chosen = tuple(
                        p if yes else q for yes, p, q in zip(asked, a, b, strict=True)
                    )
                    yield chosen, f"({x} if {question} else {y})"


def both(change: Callable[[int, int], int], a: Values, b: Values) -> Values:
    return tuple(map(change, a, b))


def questions(pieces: dict[Values, str]) -> dict[tuple[bool, ...], str]:
    """All questions such as `m > 3` that are not answered in the same way every time."""
    found: dict[tuple[bool, ...], str] = {}
    for a, x in pieces.items():
        for b, y in pieces.items():
            asked = tuple(map(gt, a, b))
            if any(asked) and not all(asked):
                found.setdefault(asked, f"{x} > {y}")
    return found


def passing(tests: dict[int, int]) -> list[tuple[Values, str]]:
    """Every program for which all these tests are green, the shortest first."""
    return [
        (values, text)
        for values, text in programs().items()
        if all(values[minutes] == cents for minutes, cents in tests.items())
    ]
