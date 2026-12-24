"""Oscar writes objects: each one keeps its own numbers, and answers questions about them."""

from abc import ABC, abstractmethod


class Ride(ABC):
    def __init__(self, km: int, end: str = "done") -> None:
        self.km = km
        self.end = end

    @abstractmethod
    def price(self) -> int:
        """In cents."""


class City(Ride):
    def price(self) -> int:
        return 325 + 95 * self.km


class Airport(Ride):
    def price(self) -> int:
        return 2000


class Statement:
    """The evening of one driver. Nobody else changes the two numbers inside."""

    def __init__(self) -> None:
        self._total = 0
        self._number = 0

    def add(self, ride: Ride) -> None:
        if ride.end == "done":
            self._total += ride.price()
            self._number += 1

    def payout(self) -> int:
        bonus = 1000 if self._number >= 5 else 0
        return self._total * 80 // 100 + bonus


EVENING = [City(5), Airport(12), City(9, "cancelled"), City(3), City(7), Airport(14)]


def payout(rides: list[Ride]) -> int:
    statement = Statement()
    for ride in rides:
        statement.add(ride)
    return statement.payout()


if __name__ == "__main__":
    print(f"{payout(EVENING) / 100:.2f} euros")
