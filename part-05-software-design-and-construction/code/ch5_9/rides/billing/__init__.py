"""Prices and bills. This is the front door."""

from pathlib import Path

from .books import Books

BASE, PER_KM = 325, 95  # cents


class Billing:
    def __init__(self, path: Path) -> None:
        self.books = Books(path)

    def price(self, km: float) -> int:
        return BASE + round(PER_KM * km)

    def write(self, ride: int, guest: str, cents: int) -> None:
        """One bill for each ride, even if somebody asks twice."""
        self.books.add(ride, guest, cents)
