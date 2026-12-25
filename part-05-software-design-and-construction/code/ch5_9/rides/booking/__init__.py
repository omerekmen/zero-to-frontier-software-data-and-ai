"""Wishes of the guests. This is the front door."""

import sqlite3
from collections.abc import Callable
from pathlib import Path

type Way = Callable[[str, str], float]
type Price = Callable[[float], int]
type Arrived = Callable[[int, str, int], None]


class Booking:
    """It needs a way, a price, and somebody who listens. It does not know where they live."""

    def __init__(self, path: Path, way: Way, price: Price, arrived: Arrived) -> None:
        self.way, self.price, self.arrived = way, price, arrived
        self.db = sqlite3.connect(path, autocommit=True)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS rides"
            " (number INTEGER PRIMARY KEY, guest TEXT, cents INTEGER) STRICT"
        )

    def ask(self, guest: str, start: str, goal: str) -> tuple[int, int]:
        """A car, please. The answer is a number and a price."""
        cents = self.price(self.way(start, goal))
        entry = "INSERT INTO rides (guest, cents) VALUES (?, ?) RETURNING number"
        [number] = self.db.execute(entry, (guest, cents)).fetchone()
        return number, cents

    def arrive(self, number: int) -> None:
        """The car has arrived. What happens now, others know."""
        question = "SELECT guest, cents FROM rides WHERE number = ?"
        guest, cents = self.db.execute(question, (number,)).fetchone()
        self.arrived(number, guest, cents)
