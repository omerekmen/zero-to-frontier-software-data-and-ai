"""Five wishes, and three people want to begin with the same one. Which comes first?"""

from collections.abc import Iterable
from itertools import permutations

from three_jobs import all_at_once

# weeks of work for the team, and how many euros every week without it costs
type Wishes = dict[str, tuple[int, int]]
WISHES: Wishes = {
    "hotels pay once a month": (3, 900),
    "a tip in the app": (1, 400),
    "lost umbrellas": (1, 150),
    "a second language": (2, 700),
    "dark mode": (2, 100),
}


def cost(order: Iterable[str]) -> int:
    """One after the other: what have we lost when the last one is finished?"""
    week = lost = 0
    for name in order:
        weeks, euros = WISHES[name]
        week += weeks
        lost += week * euros
    return lost


def by_rule(wishes: Wishes = WISHES) -> list[str]:
    """First the wish that brings the most euros for each week of work."""
    return sorted(wishes, key=lambda name: wishes[name][1] / wishes[name][0])[::-1]


def together() -> float:
    """All five are begun on the same Monday, and get equal parts of the team."""
    names = sorted(WISHES, key=lambda name: WISHES[name][0])
    ends = all_at_once([WISHES[name][0] for name in names])
    return sum(end * WISHES[name][1] for name, end in zip(names, ends, strict=True))


def main() -> None:
    print("the rule:", ", ".join(by_rule()))
    orders = sorted(map(cost, permutations(WISHES)))
    loudest = ["hotels pay once a month"]
    loudest += [name for name in by_rule() if name not in loudest]
    print(f"\nby the rule            {cost(by_rule()):7,} euros lost")
    print(f"the best of {len(orders)} orders {orders[0]:7,}")
    print(f"first the hotels       {cost(loudest):7,}")
    print(f"the worst order        {orders[-1]:7,}")
    print(f"all five at once       {together():7,.0f}")


if __name__ == "__main__":
    main()
