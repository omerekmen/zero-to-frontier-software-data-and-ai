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


class City(Ride):
    def __init__(self, km: int) -> None:
        self.km = km

    def price(self) -> int:
        return 325 + 95 * self.km

    def minutes(self) -> int:
        return 3 * self.km

    def line(self) -> str:
        return f"in the city, {self.km} km"


class Airport(Ride):
    def __init__(self, km: int) -> None:
        self.km = km

    def price(self) -> int:
        return 2000

    def minutes(self) -> int:
        return 2 * self.km

    def line(self) -> str:
        return f"to the airport, {self.km} km"


class Hourly(Ride):
    def __init__(self, hours: int) -> None:
        self.hours = hours

    def price(self) -> int:
        return 2800 * self.hours

    def minutes(self) -> int:
        return 60 * self.hours

    def line(self) -> str:
        return f"by the hour, {self.hours} h"
