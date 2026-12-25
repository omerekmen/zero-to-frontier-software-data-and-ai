"""Keeps the rides in a database."""

import sqlite3
from pathlib import Path
from typing import NamedTuple

TABLE = """CREATE TABLE IF NOT EXISTS rides
    (number INTEGER PRIMARY KEY, guest TEXT, card TEXT, cents INTEGER)"""


class Ride(NamedTuple):
    guest: str
    card: str
    cents: int | None = None  # nobody knows the price before the end


class Shelf:
    def __init__(self, path: Path) -> None:
        self.db = sqlite3.connect(path)
        self.db.execute(TABLE)

    def order(self, guest: str, card: str) -> int:
        new = "INSERT INTO rides (guest, card) VALUES (?, ?) RETURNING number"
        with self.db:
            return int(self.db.execute(new, (guest, card)).fetchone()[0])

    def ride(self, number: int) -> Ride:
        find = "SELECT guest, card, cents FROM rides WHERE number = ?"
        for row in self.db.execute(find, (number,)):
            return Ride(*row)
        raise LookupError(f"there is no ride {number}")

    def finish(self, number: int, cents: int) -> None:
        with self.db:
            self.db.execute(
                "UPDATE rides SET cents = ? WHERE number = ?", (cents, number)
            )
