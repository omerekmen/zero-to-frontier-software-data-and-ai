"""Ends a ride: works out the price, takes the money, and writes it down."""

from typing import Protocol

from .price import price
from .shelf import Ride


class NeedsShelf(Protocol):
    def ride(self, number: int) -> Ride: ...
    def finish(self, number: int, cents: int) -> None: ...


class NeedsBank(Protocol):
    def charge(self, card: str, cents: int) -> None: ...


class Desk:
    def __init__(self, shelf: NeedsShelf, bank: NeedsBank) -> None:
        self.shelf = shelf
        self.bank = bank

    def finish(self, number: int, km: int, hour: int) -> int:
        ride = self.shelf.ride(number)
        cents = price(km, hour)
        self.bank.charge(ride.card, cents)
        self.shelf.finish(number, cents)
        return cents
