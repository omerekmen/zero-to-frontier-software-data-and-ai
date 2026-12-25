"""Do these pairs always say the same? Looks at all small numbers first, and then throws dice."""

import random
from collections.abc import Callable, Iterator
from itertools import product
from typing import NamedTuple


def fee(cents: int) -> int:
    return int(cents * 0.2)


class Pair(NamedTuple):
    before: str
    after: str
    names: str
    old: Callable[..., object]
    new: Callable[..., object]


PAIRS = [
    Pair(
        "if rides > 9",
        "if rides >= 10",
        "rides",
        lambda rides: rides > 9,
        lambda rides: rides >= 10,
    ),
    Pair(
        "if m > 0: ... if m < 0: ...",
        "if m > 0: ... else: ...",
        "m",
        lambda m: ["bank"] * (m > 0) + ["debts"] * (m < 0),
        lambda m: ["bank"] if m > 0 else ["debts"],
    ),
    Pair(
        "fee(a) + fee(b)",
        "fee(a + b)",
        "a b",
        lambda a, b: fee(a) + fee(b),
        lambda a, b: fee(a + b),
    ),
    Pair(
        "+ 5 euros, then + 10 percent",
        "+ 10 percent, then + 5 euros",
        "m",
        lambda m: m + 500 + int((m + 500) * 0.1),
        lambda m: m + int(m * 0.1) + 500,
    ),
    Pair(
        "sorted(['a', 'b'])",
        "sorted([a, b])",
        "a b",
        lambda a, b: [int(text) for text in sorted([str(a), str(b)])],
        lambda a, b: sorted([a, b]),
    ),
    Pair(
        "int(cents * 0.2)",
        "cents // 5",
        "cents",
        lambda cents: int(cents * 0.2),
        lambda cents: cents // 5,
    ),
    Pair(
        "int(-debt * 0.1)",
        "-debt // 10",
        "debt",
        lambda debt: int(-debt * 0.1),
        lambda debt: -debt // 10,
    ),
]


def cases(size: int) -> Iterator[tuple[int, ...]]:
    """All numbers from 0 to 30, and then 100,000 larger ones by lot."""
    yield from product(range(31), repeat=size)
    dice = random.Random(1)
    for _ in range(100_000):
        yield tuple(dice.randrange(1_000_000) for _ in range(size))


def counterexample(pair: Pair) -> tuple[int, ...] | None:
    size = len(pair.names.split())
    return next((c for c in cases(size) if pair.old(*c) != pair.new(*c)), None)


def main() -> None:
    for pair in PAIRS:
        case = counterexample(pair)
        if case is None:
            says = "always the same"
        else:
            numbers = zip(pair.names.split(), case, strict=True)
            where = ", ".join(f"{name} = {number}" for name, number in numbers)
            says = f"{where}: {pair.old(*case)} against {pair.new(*case)}"
        print(f"{pair.before:28} {pair.after:28} {says}")


if __name__ == "__main__":
    main()
