"""Extras for a ride, once by inheritance and once by composition."""

from collections.abc import Callable
from itertools import combinations


class City:
    def price(self) -> int:
        return 990


class Seat(City):
    """A child seat costs two euros more."""

    def price(self) -> int:
        return super().price() + 200


class Museum(City):
    """The museum pays ten percent less."""

    def price(self) -> int:
        return super().price() * 90 // 100


class SeatMuseum(Seat, Museum):
    pass


class MuseumSeat(Museum, Seat):
    pass


type Rule = Callable[[int], int]


def seat(cents: int) -> int:
    return cents + 200


def museum(cents: int) -> int:
    return cents * 90 // 100


def price(cents: int, rules: list[Rule]) -> int:
    for rule in rules:
        cents = rule(cents)
    return cents


def classes_for(extras: int) -> int:
    """One class for every choice of extras, counted one after the other."""
    return sum(1 for k in range(extras + 1) for _ in combinations(range(extras), k))


if __name__ == "__main__":
    print("SeatMuseum", SeatMuseum().price(), " MuseumSeat", MuseumSeat().price())
    print("museum, then seat:", price(990, [museum, seat]))
    print("seat, then museum:", price(990, [seat, museum]))
    print("extras  classes  rules")
    for extras in (2, 3, 5, 10):
        print(f"{extras:6}{classes_for(extras):9}{extras:7}")
