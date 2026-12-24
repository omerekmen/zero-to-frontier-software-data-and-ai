"""The same three shelves after the exam."""

import sqlite3
from contextlib import closing
from dataclasses import astuple
from pathlib import Path

from exam import first_try
from parts import text_shelf
from parts.ride import Ride


class TextShelf(text_shelf.TextShelf):
    def __init__(self, path: Path) -> None:
        super().__init__(path)
        path.touch()


class DatabaseShelf:
    def __init__(self, path: Path) -> None:
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS rides (number, guest, driver, price)"
            )

    def add(self, ride: Ride) -> None:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO rides VALUES (?, ?, ?, ?)", astuple(ride))

    def rides(self) -> list[Ride]:
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute("SELECT * FROM rides ORDER BY rowid")
            return [Ride(*row) for row in rows]


class MemoryShelf(first_try.MemoryShelf):
    def rides(self) -> list[Ride]:
        return list(self.kept)
