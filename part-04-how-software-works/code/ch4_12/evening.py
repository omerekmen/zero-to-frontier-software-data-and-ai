"""Which rides should Ben accept, to earn the most in one evening? Four ways to find out."""

import random
from bisect import bisect_right
from collections.abc import Callable, Iterable
from functools import cache
from itertools import combinations, pairwise
from typing import NamedTuple


class Ride(NamedTuple):
    name: str
    start: int  # minutes after midnight
    end: int
    euros: int


type Rides = list[Ride]  # always sorted by their end


def clock(text: str) -> int:
    hours, minutes = text.split(":")
    return 60 * int(hours) + int(minutes)


EVENING = [
    Ride("A", clock("18:00"), clock("19:00"), 15),
    Ride("B", clock("18:30"), clock("19:30"), 11),
    Ride("C", clock("18:30"), clock("20:00"), 23),
    Ride("D", clock("19:30"), clock("21:00"), 21),
    Ride("E", clock("21:00"), clock("22:30"), 19),
    Ride("F", clock("22:00"), clock("23:00"), 14),
    Ride("G", clock("21:30"), clock("24:00"), 33),
]


def possible(chosen: Iterable[Ride]) -> bool:
    """Ben can only drive one ride at a time."""
    return all(a.end <= b.start for a, b in pairwise(chosen))


def try_all(rides: Rides) -> tuple[Ride, ...]:
    """Looks at every selection. This is slow, but certainly right."""
    selections = (c for n in range(len(rides) + 1) for c in combinations(rides, n))
    return max(filter(possible, selections), key=income)


def income(chosen: Iterable[Ride]) -> int:
    return sum(ride.euros for ride in chosen)


def by_rule(rides: Rides, rule: Callable[[Ride], int]) -> Rides:
    """Takes the first ride of the rule, then the next one that still fits, and so on."""
    chosen: Rides = []
    for ride in sorted(rides, key=rule):
        if possible(sorted([*chosen, ride], key=lambda other: other.end)):
            chosen.append(ride)
    return sorted(chosen, key=lambda other: other.end)


RULES: dict[str, Callable[[Ride], int]] = {
    "the most expensive one first": lambda ride: -ride.euros,
    "the shortest one first": lambda ride: ride.end - ride.start,
    "the one that ends first": lambda ride: ride.end,
}


def before(rides: Rides, ride: Ride) -> int:
    """How many rides are over when this one starts?"""
    return bisect_right(rides, ride.start, key=lambda other: other.end)


def best(rides: Rides, n: int) -> int:
    """The most that Ben can earn with the first n rides."""
    if n == 0:
        return 0
    last = rides[n - 1]
    leave = best(rides, n - 1)
    take = last.euros + best(rides, before(rides, last))
    return max(leave, take)


def best_with_memory(rides: Rides) -> tuple[int, int]:
    """The same function, but nobody asks the same question twice."""

    @cache
    def best(n: int) -> int:
        if n == 0:
            return 0
        last = rides[n - 1]
        return max(best(n - 1), last.euros + best(before(rides, last)))

    for n in range(len(rides)):  # from the small ones up, so the calls stay flat
        best(n)
    return best(len(rides)), best.cache_info().misses


def table(rides: Rides) -> list[int]:
    """The same again without a call: the best income with 0, 1, 2, ... rides."""
    best = [0]
    for ride in rides:
        best.append(max(best[-1], ride.euros + best[before(rides, ride)]))
    return best


def choose(rides: Rides) -> Rides:
    """Reads in the finished table which rides belong to the best evening."""
    best, chosen, n = table(rides), [], len(rides)
    while n > 0:
        if best[n] == best[n - 1]:
            n -= 1  # nothing is lost without this ride
        else:
            chosen.append(rides[n - 1])
            n = before(rides, rides[n - 1])
    return chosen[::-1]


def calls(rides: Rides) -> int:
    """How often does `best` run without a memory? We can count without waiting."""
    count = [1]
    for ride in rides:
        count.append(1 + count[-1] + count[before(rides, ride)])
    return count[-1]


def an_evening(rides: int, dice: random.Random) -> Rides:
    """Longer rides cost more, but not always."""
    evening = []
    for number in range(rides):
        start = clock("18:00") + 5 * dice.randrange(max(60, rides * 3))
        minutes = 5 * dice.randrange(2, 13)
        euros = round(minutes * dice.uniform(0.3, 0.7))
        evening.append(Ride(f"ride {number}", start, start + minutes, euros))
    return sorted(evening, key=lambda ride: ride.end)


if __name__ == "__main__":
    n = len(EVENING)
    good = sum(possible(c) for k in range(n + 1) for c in combinations(EVENING, k))
    print(f"{2**n} selections, and {good} of them are possible")
    found = try_all(EVENING)
    names = " ".join(ride.name for ride in found)
    print(f"{'the best one':32}{names:8}{income(found):3} euros")
    for name, rule in RULES.items():
        chosen = by_rule(EVENING, rule)
        names = " ".join(ride.name for ride in chosen)
        print(f"{name:32}{names:8}{income(chosen):3} euros")

    print("\nride  over before   leave it   take it   best")
    best_so_far = table(EVENING)
    for k, ride in enumerate(EVENING):
        earlier = before(EVENING, ride)
        take = ride.euros + best_so_far[earlier]
        print(
            f"{ride.name:4}{earlier:13}{best_so_far[k]:11}{take:10}{best_so_far[k + 1]:7}"
        )
    print("Ben takes", " ".join(ride.name for ride in choose(EVENING)))

    print("\nrides        selections   questions without memory   with memory")
    dice = random.Random(1)
    for n in (7, 20, 40, 60, 1_000):
        rides = EVENING if n == 7 else an_evening(n, dice)
        euros, questions = best_with_memory(rides)
        assert euros == table(rides)[-1] == income(choose(rides))
        assert n > 20 or euros == best(rides, n)
        exact = f"{2**n:,}" if n <= 40 else f"10^{len(str(2**n)) - 1}"
        slow = calls(rides)
        without = f"{slow:,}" if slow < 10**15 else f"10^{len(str(slow)) - 1}"
        print(f"{n:5,}{exact:>18}{without:>27}{questions:14,}")
