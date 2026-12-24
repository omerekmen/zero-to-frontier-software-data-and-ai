"""Fatma writes functions: they take values and return new ones, and nothing ever changes."""

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class City:
    km: int
    end: str = "done"


@dataclass(frozen=True)
class Airport:
    km: int
    end: str = "done"


type Ride = City | Airport


def price(ride: Ride) -> int:
    match ride:
        case City(km):
            return 325 + 95 * km
        case Airport():
            return 2000


def share(prices: list[int]) -> int:
    bonus = 1000 if len(prices) >= 5 else 0
    return sum(prices) * 80 // 100 + bonus


def payout(rides: Iterable[Ride]) -> int:
    return share([price(ride) for ride in rides if ride.end == "done"])


EVENING: tuple[Ride, ...] = (
    City(5),
    Airport(12),
    City(9, "cancelled"),
    City(3),
    City(7),
    Airport(14),
)

if __name__ == "__main__":
    print(f"{payout(EVENING) / 100:.2f} euros")
