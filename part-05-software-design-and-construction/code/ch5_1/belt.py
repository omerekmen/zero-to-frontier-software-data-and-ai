"""Two ways to send rides through two stations: all at once, or one after the other."""

import time
import tracemalloc
from collections.abc import Iterable, Iterator

from fatma import EVENING, City, Ride, price

NUMBER = {ride: place for place, ride in enumerate(EVENING, start=1)}


def look(ride: Ride) -> bool:
    print(f"look {NUMBER[ride]}", end="  ")
    return ride.end == "done"


def count(ride: Ride) -> int:
    print(f"PRICE {NUMBER[ride]}", end="  ")
    return price(ride)


def rides(number: int) -> Iterator[Ride]:
    """As many as we like, one at a time. The kilometres go round from 1 to 50."""
    for i in range(number):
        yield City(i % 50 + 1, "cancelled" if i % 10 == 0 else "done")


def with_lists(evening: Iterable[Ride]) -> int:
    everything = list(evening)
    driven = [ride for ride in everything if ride.end == "done"]
    prices = [price(ride) for ride in driven]
    return sum(prices)


def with_a_belt(evening: Iterable[Ride]) -> int:
    driven = (ride for ride in evening if ride.end == "done")
    prices = (price(ride) for ride in driven)
    return sum(prices)


if __name__ == "__main__":
    print("lists:  ", end="")
    driven = [ride for ride in EVENING if look(ride)]
    print("\n        sum:", sum([count(ride) for ride in driven]))

    print("a belt: ", end="")
    belt = (ride for ride in EVENING if look(ride))
    print("\n        sum:", sum(count(ride) for ride in belt))

    print("only until the first one above 10 euros:\n        ", end="")
    belt = (ride for ride in EVENING if look(ride))
    first = next(cents for cents in (count(ride) for ride in belt) if cents > 1000)
    print("->", first)

    print("\na million rides   the sum in cents   memory at the peak   time")
    for name, way in (("lists", with_lists), ("a belt", with_a_belt)):
        seconds = float("inf")
        for _ in range(4):
            begin = time.perf_counter()
            total = way(rides(1_000_000))
            seconds = min(seconds, time.perf_counter() - begin)
        tracemalloc.start()
        way(rides(1_000_000))
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        print(f"{name:<15}{total:>19,}{peak / 1e6:>18.3f} MB{seconds:>8.2f} s")
