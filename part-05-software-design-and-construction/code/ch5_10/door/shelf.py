"""Where the rides lie. Nobody outside of this folder has to know the names of the columns."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple

TABLES = """
CREATE TABLE IF NOT EXISTS rides (
    number INTEGER PRIMARY KEY, start TEXT, goal TEXT, cents INTEGER,
    state TEXT DEFAULT 'waiting', asked_at TEXT, cancelled_at TEXT
) STRICT;
CREATE TABLE IF NOT EXISTS keys (
    key TEXT PRIMARY KEY, question TEXT, status INTEGER, body TEXT, headers TEXT
) STRICT;
"""


class Row(NamedTuple):
    number: int
    start: str
    goal: str
    cents: int
    state: str
    asked_at: str
    cancelled_at: str | None


class Shelf:
    def __init__(self, path: Path | str) -> None:
        self.db = sqlite3.connect(path, autocommit=True)
        self.db.executescript(TABLES)

    @contextmanager
    def together(self) -> Iterator[None]:
        """All of it, or nothing."""
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        self.db.execute("COMMIT")

    def add(self, start: str, goal: str, cents: int, now: str) -> int:
        entry = "INSERT INTO rides (start, goal, cents, asked_at) VALUES (?, ?, ?, ?)"
        number = self.db.execute(entry, (start, goal, cents, now)).lastrowid
        assert number is not None
        return number

    def find(self, number: int) -> Row | None:
        row = self.db.execute("SELECT * FROM rides WHERE number = ?", (number,))
        return next(map(Row._make, row), None)

    def before(self, number: int, limit: int) -> list[Row]:
        """The newest rides that are older than this one."""
        question = "SELECT * FROM rides WHERE number < ? ORDER BY number DESC LIMIT ?"
        return list(map(Row._make, self.db.execute(question, (number, limit))))

    def move(self, number: int, state: str, cancelled_at: str | None = None) -> None:
        entry = "UPDATE rides SET state = ?, cancelled_at = ? WHERE number = ?"
        self.db.execute(entry, (state, cancelled_at, number))
