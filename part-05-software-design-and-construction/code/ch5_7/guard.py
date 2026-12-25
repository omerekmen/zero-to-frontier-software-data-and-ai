"""Which rules need a guard at all? Two people change something at once, and neither knows it.

Each change keeps the rule. Then both are put together. Is the rule still true? The program tries
all small beginnings and all pairs of changes, and shows the smallest pair that breaks the rule.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from itertools import chain, combinations

type Fact = tuple[str, int]  # a text for us, and a number for the rule
type State = frozenset[Fact]


@dataclass(frozen=True)
class Rule:
    name: str
    facts: list[Fact]
    holds: Callable[[State], bool]
    delete: bool = False  # may a fact also go away again?


def total(state: State) -> int:
    return sum(number for _, number in state)


def all_different(state: State) -> bool:
    return len({number for _, number in state}) == len(state)


def bills_have_trips(state: State) -> bool:
    return all((f"trip {n}", n) in state for text, n in state if text == f"bill {n}")


GUESTS = [(name, 1) for name in ("Ana", "Carl", "Dana", "Eva", "Finn")]
PAPERS = [("trip 1", 1), ("bill 1", 1), ("trip 2", 2), ("bill 2", 2)]
RULES = [
    Rule("never more than 4 guests in a car", GUESTS, lambda s: total(s) <= 4),
    Rule("a driver has one trip at a time", PAPERS[::2], lambda s: len(s) <= 1),
    Rule(
        "a wallet never goes below zero, and money goes out",
        [("10 in", 10), ("10 out", -10), ("another 10 out", -10)],
        lambda state: total(state) >= 0,
    ),
    Rule(
        "a wallet never goes below zero, and money only comes in",
        [("10 in", 10), ("another 10 in", 10), ("5 in", 5)],
        lambda state: total(state) >= 0,
    ),
    Rule(
        "every rating has one to five stars",
        [("Ana 5", 5), ("Carl 1", 1), ("Dana 9", 9)],
        lambda state: all(1 <= stars <= 5 for _, stars in state),
    ),
    Rule(
        "no two bills have the same number: 1, 2, 3 ...",
        [("Marta writes 1", 1), ("Lena writes 1", 1), ("Marta writes 2", 2)],
        all_different,
    ),
    Rule(
        "the same, but Marta has the even numbers, and Lena the odd ones",
        [("Marta writes 2", 2), ("Lena writes 1", 1), ("Lena writes 3", 3)],
        all_different,
    ),
    Rule("every bill has a trip, and nothing is deleted", PAPERS, bills_have_trips),
    Rule(
        "every bill has a trip, and trips may be deleted",
        PAPERS,
        bills_have_trips,
        delete=True,
    ),
]


def subsets(facts: list[Fact]) -> Iterator[State]:
    sizes = range(len(facts) + 1)
    return map(frozenset, chain.from_iterable(combinations(facts, n) for n in sizes))


def together(before: State, one: State, other: State) -> State:
    """What anybody has added comes in, and what anybody has deleted is gone."""
    return (one | other) - (before - one) - (before - other)


def broken(rule: Rule) -> tuple[State, State, State] | None:
    """A beginning and two changes that keep the rule, and break it together."""
    allowed = [state for state in subsets(rule.facts) if rule.holds(state)]
    found = [
        (before, one, other)
        for before in allowed
        for one, other in combinations(allowed, 2)
        if (rule.delete or before <= one & other)
        and not rule.holds(together(before, one, other))
    ]
    return min(found, key=lambda f: len(f[0] ^ f[1]) + len(f[0] ^ f[2]), default=None)


def say(before: State, after: State) -> str:
    new = [f"+ {text}" for text, _ in sorted(after - before)]
    return ", ".join(new + [f"- {text}" for text, _ in sorted(before - after)])


def main() -> None:
    for rule in RULES:
        found = broken(rule)
        print(f"{'GUARD' if found else 'free':6}{rule.name}")
        if found:
            before, one, other = found
            start = ", ".join(text for text, _ in sorted(before))
            changes = f"{say(before, one)} | {say(before, other)}"
            print(f"         {start or 'nothing yet'} | {changes}")


if __name__ == "__main__":
    main()
