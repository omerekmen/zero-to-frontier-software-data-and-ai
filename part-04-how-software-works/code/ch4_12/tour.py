"""Ben brings lost things back to their owners. In which order should he visit them?"""

import math
import random
import time
from functools import cache
from itertools import pairwise, permutations

type Place = tuple[float, float]  # kilometres to the east and to the north
type Tour = list[int]  # numbers of places; Ben starts and ends at the office, number 0


def length(places: list[Place], tour: Tour) -> float:
    circle = [*tour, tour[0]]
    return sum(math.dist(places[a], places[b]) for a, b in pairwise(circle))


def try_all(places: list[Place]) -> Tour:
    """Every order of all places behind the office."""
    others = range(1, len(places))
    return min(
        ([0, *order] for order in permutations(others)),
        key=lambda tour: length(places, tour),
    )


def with_memory(places: list[Place]) -> Tour:
    """Only two things matter: where is Ben now, and who is still waiting?"""

    @cache
    def rest(here: int, waiting: frozenset[int]) -> float:
        """The shortest way from here to all who are waiting, and back to the office."""
        if not waiting:
            return math.dist(places[here], places[0])
        return min(over(here, there, waiting) for there in waiting)

    def over(here: int, there: int, waiting: frozenset[int]) -> float:
        return math.dist(places[here], places[there]) + rest(there, waiting - {there})

    tour, waiting = [0], frozenset(range(1, len(places)))
    while waiting:
        ways = {there: over(tour[-1], there, waiting) for there in waiting}
        tour.append(min(ways, key=lambda there: ways[there]))
        waiting -= {tour[-1]}
    return tour


def always_the_nearest(places: list[Place]) -> Tour:
    """From every place to the nearest one that Ben has not visited yet."""
    tour, left = [0], set(range(1, len(places)))
    while left:
        here = places[tour[-1]]
        tour.append(min(left, key=lambda place: math.dist(here, places[place])))
        left.remove(tour[-1])
    return tour


def improve(places: list[Place], tour: Tour) -> Tour:
    """Turns a part of the tour around, as long as this makes it shorter."""
    tour, n, better = tour[:], len(tour), True
    while better:
        better = False
        for i in range(n - 1):
            for j in range(i + 2, n if i else n - 1):
                a, b, c, d = (places[tour[k % n]] for k in (i, i + 1, j, j + 1))
                old = math.dist(a, b) + math.dist(c, d)
                if math.dist(a, c) + math.dist(b, d) < old - 1e-9:
                    tour[i + 1 : j + 1] = tour[i + 1 : j + 1][::-1]
                    better = True
    return tour


def a_city(number: int, seed: int) -> list[Place]:
    dice = random.Random(seed)
    return [(dice.uniform(0, 10), dice.uniform(0, 10)) for _ in range(number)]


if __name__ == "__main__":
    places = a_city(10, seed=281)
    for name, solve in (
        ("all 362,880 orders", try_all),
        ("with a memory", with_memory),
        ("always the nearest", always_the_nearest),
        ("and then improved", lambda p: improve(p, always_the_nearest(p))),
    ):
        begin = time.perf_counter()
        tour = solve(places)
        milliseconds = (time.perf_counter() - begin) * 1e3
        way = " ".join(map(str, tour))
        print(f"{name:20}{way}  {length(places, tour):5.1f} km{milliseconds:9.1f} ms")
