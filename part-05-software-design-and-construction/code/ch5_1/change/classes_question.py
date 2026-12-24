"""Two kinds of rides and three questions, in the way of Oscar: each class knows everything
about its own kind."""

from abc import ABC, abstractmethod


class Ride(ABC):
    @abstractmethod
    def price(self) -> int:
        """In cents."""

    @abstractmethod
    def minutes(self) -> int:
        """So long is the car busy."""

    @abstractmethod
    def line(self) -> str:
        """For the receipt."""

    @abstractmethod
    def co2(self) -> int:
        """In grams."""


class City(Ride):
    def __init__(self, km: int) -> None:
        self.km = km

    def price(self) -> int:
        return 325 + 95 * self.km

    def minutes(self) -> int:
        return 3 * self.km

    def line(self) -> str:
        return f"in the city, {self.km} km"

    def co2(self) -> int:
        return 160 * self.km


class Airport(Ride):
    def __init__(self, km: int) -> None:
        self.km = km

    def price(self) -> int:
        return 2000

    def minutes(self) -> int:
        return 2 * self.km

    def line(self) -> str:
        return f"to the airport, {self.km} km"

    def co2(self) -> int:
        return 120 * self.km
