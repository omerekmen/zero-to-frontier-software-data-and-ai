"""The programs and numbers behind the answers."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from functools import reduce

from fatma import EVENING, Ride, price


def add(km: int, evening: list[int] = []) -> list[int]:  # noqa: B006, the trap of exercise 6
    evening.append(km)
    return evening


def add_repaired(km: int, evening: tuple[int, ...] = ()) -> tuple[int, ...]:
    return (*evening, km)


@dataclass(frozen=True)
class Shift:
    """Exercise 7: frozen like a lake in winter."""

    driver: str
    kilometres: list[int]


def step(state: tuple[int, int], ride: Ride) -> tuple[int, int]:
    """Exercise 5: from the old state and a ride to the new state."""
    total, number = state
    if ride.end != "done":
        return state
    return total + price(ride), number + 1


def new_tariffs() -> list[Callable[[int], int]]:
    """Exercise 8: three functions, and all of them look at the same `start`."""
    return [lambda km: start + 95 * km for start in (300, 325, 350)]  # noqa: B023


def new_tariff(start: int) -> Callable[[int], int]:
    return lambda km: start + 95 * km


def prices() -> Iterator[int]:
    return (price(ride) for ride in EVENING if ride.end == "done")


if __name__ == "__main__":
    print("5. ", reduce(step, EVENING, (0, 0)))

    print("6. ", add(5))
    print("   ", add(12))
    print("    repaired:", add_repaired(5), add_repaired(12))

    shift = Shift("Ben", [5, 12])
    shift.kilometres.append(3)
    print("7. ", shift)

    print("8. ", [tariff(10) for tariff in new_tariffs()])
    print("   ", [new_tariff(start)(10) for start in (300, 325, 350)])

    belt = prices()
    print("9. ", sum(belt), sum(belt))
