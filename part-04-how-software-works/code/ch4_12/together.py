"""Ten people ask for a car in the same moment, and ten cars are free. Who gets which one?"""

import random
from functools import cache

type Minutes = list[list[int]]  # person by person: how far is each car away?


def one_by_one(minutes: Minutes) -> list[int]:
    """Everybody gets the nearest car that is still free, in the order of the requests."""
    free, chosen = set(range(len(minutes))), []
    for row in minutes:
        chosen.append(min(free, key=lambda car: row[car]))
        free.remove(chosen[-1])
    return chosen


def together(minutes: Minutes) -> list[int]:
    """The smallest sum of all waiting times. Which cars are free says everything."""

    @cache
    def rest(free: frozenset[int]) -> tuple[int, list[int]]:
        person = len(minutes) - len(free)
        if not free:
            return 0, []
        ways = ((minutes[person][car], car, rest(free - {car})) for car in free)
        return min((now + later, [car, *cars]) for now, car, (later, cars) in ways)

    return rest(frozenset(range(len(minutes))))[1]


def waiting(minutes: Minutes, cars: list[int]) -> list[int]:
    return [row[car] for row, car in zip(minutes, cars, strict=True)]


def a_moment(number: int, dice: random.Random) -> Minutes:
    """Everybody stands somewhere in a city of 8 by 8 kilometres. A kilometre needs 2 minutes."""
    people, cars = (
        [(dice.uniform(0, 8), dice.uniform(0, 8)) for _ in range(number)] for _ in "12"
    )
    return [[round(2 * (abs(x - a) + abs(y - b))) for a, b in cars] for x, y in people]


if __name__ == "__main__":
    two = [[2, 4], [4, 13]]  # Ana asks first, then Maya
    for name, choose in (("one by one", one_by_one), ("together", together)):
        print(f"{name:11}", waiting(two, choose(two)))

    dice = random.Random(1)
    moments = [a_moment(10, dice) for _ in range(1_000)]
    print("\n1,000 moments with 10 people:  on average   the longest")
    for name, choose in (("one by one", one_by_one), ("together", together)):
        waits = [waiting(minutes, choose(minutes)) for minutes in moments]
        mean = sum(map(sum, waits)) / 10_000
        longest = sum(map(max, waits)) / 1_000
        print(f"{name:27}{mean:10.1f} min{longest:10.1f} min")
