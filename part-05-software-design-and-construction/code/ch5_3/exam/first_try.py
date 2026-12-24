"""Three shelves as one writes them on the first day. The text shelf is in parts."""

import sqlite3
from contextlib import closing
from dataclasses import astuple
from pathlib import Path

from parts.ride import Ride


class DatabaseShelf:
    def __init__(self, path: Path) -> None:
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS rides"
                " (number INTEGER PRIMARY KEY, guest, driver, price)"
            )

    def add(self, ride: Ride) -> None:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO rides VALUES (?, ?, ?, ?)", astuple(ride))

    def rides(self) -> list[Ride]:
        with closing(sqlite3.connect(self.path)) as db:
            return [Ride(*row) for row in db.execute("SELECT * FROM rides")]


class MemoryShelf:
    def __init__(self) -> None:
        self.kept: list[Ride] = []

    def add(self, ride: Ride) -> None:
        self.kept.append(ride)

    def rides(self) -> list[Ride]:
        return self.kept
