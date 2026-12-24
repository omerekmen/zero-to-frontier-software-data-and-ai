"""Which of 100,000 cars is the nearest one? All of them move every few seconds."""

import math
import random
import time
from collections import defaultdict
from collections.abc import Callable
from itertools import count

type Place = tuple[float, float]  # metres to the east, and to the north
type Square = tuple[int, int]


def distance(a: Place, b: Place) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


class Map:
    """The city is cut into squares. For each square, we know the cars that stand in it."""

    def __init__(self, side: float) -> None:
        self.side = side  # of one square, in metres
        self.places: dict[int, Place] = {}
        self.squares: defaultdict[Square, set[int]] = defaultdict(set)

    def square(self, place: Place) -> Square:
        return int(place[0] // self.side), int(place[1] // self.side)

    def move(self, car: int, place: Place) -> None:
        if car in self.places:
            self.squares[self.square(self.places[car])].discard(car)
        self.places[car] = place
        self.squares[self.square(place)].add(car)

    def nearest(self, here: Place) -> int:
        """First our own square, then the ring around it, and so on."""
        if not self.places:
            raise LookupError("there are no cars")
        x, y = self.square(here)
        best, nearest = math.inf, -1
        for ring in count():
            for dx, dy in around(ring):
                for car in self.squares.get((x + dx, y + dy), ()):
                    if (metres := distance(here, self.places[car])) < best:
                        best, nearest = metres, car
            if best <= ring * self.side:  # whoever stands further outside is not nearer
                return nearest
        raise AssertionError


def around(ring: int) -> list[Square]:
    """All squares that are exactly so many steps away."""
    side = range(-ring, ring + 1)
    return [(dx, dy) for dx in side for dy in side if max(abs(dx), abs(dy)) == ring]


def look_at_all(places: dict[int, Place], here: Place) -> int:
    return min(places, key=lambda car: distance(here, places[car]))


def microseconds(work: Callable[[], object], times: int) -> float:
    begin = time.perf_counter()
    for _ in range(times):
        work()
    return (time.perf_counter() - begin) / times * 1e6


def measure(cars: int, side: float, dice: random.Random) -> None:
    def somewhere() -> Place:
        return dice.uniform(0, side), dice.uniform(0, side)

    city = Map(side * math.sqrt(2 / cars))  # about two cars in each square
    for car in range(cars):
        city.move(car, somewhere())
    moves = microseconds(lambda: city.move(dice.randrange(cars), somewhere()), 20_000)
    quick = microseconds(lambda: city.nearest(somewhere()), 5_000)
    slow = microseconds(lambda: look_at_all(city.places, somewhere()), 50)
    print(f"{cars:9,}{slow:11,.0f} µs{quick:12.0f} µs{moves:13.1f} µs")


if __name__ == "__main__":
    print("     cars   look at all   with squares   one car moves")
    for cars in (200, 5_000, 100_000):
        measure(cars, 40_000, random.Random(1))
