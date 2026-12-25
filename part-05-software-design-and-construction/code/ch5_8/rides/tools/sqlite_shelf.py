"""A shelf in a database. It remembers what it has given out, and puts all of it back at once."""

import sqlite3
from collections.abc import Callable
from pathlib import Path
from types import TracebackType

from ..model.billing import Bill
from ..model.booking import Request
from ..model.driving import Trip
from ..model.money import Money
from ..needs import Line
from . import packing

TABLES = """
CREATE TABLE IF NOT EXISTS requests (number INTEGER PRIMARY KEY, box TEXT) STRICT;
CREATE TABLE IF NOT EXISTS guests   (number INTEGER PRIMARY KEY, box TEXT) STRICT;
CREATE TABLE IF NOT EXISTS trips    (number INTEGER PRIMARY KEY, box TEXT) STRICT;
CREATE TABLE IF NOT EXISTS bills    (number INTEGER PRIMARY KEY, box TEXT) STRICT;
CREATE UNIQUE INDEX IF NOT EXISTS one_trip_at_a_time
    ON trips (box ->> 'driver') WHERE NOT box ->> 'over';
"""

BOARD = """
SELECT request.box ->> 'driver', count(*), sum(bill.box ->> 'cents')
FROM bills bill JOIN requests request USING (number)
WHERE bill.box ->> 'reason' = 'a trip'
GROUP BY 1 ORDER BY 1
"""


class Table[Box: Request | str | Trip | Bill]:
    """For the office, it looks like a dictionary."""

    def __init__(
        self, db: sqlite3.Connection, name: str, unpack: Callable[[int, str], Box]
    ) -> None:
        self.db, self.name, self.unpack = db, name, unpack
        self.out: dict[int, Box] = {}  # everything that somebody has in his hands
        self.before: dict[int, str] = {}  # and how it looked when he took it

    def __len__(self) -> int:
        [stored] = self.db.execute(f"SELECT count(*) FROM {self.name}").fetchone()
        return int(stored) + sum(not self.stored(number) for number in self.out)

    def __contains__(self, number: object) -> bool:
        return number in self.out or self.stored(number)

    def stored(self, number: object) -> bool:
        question = f"SELECT 1 FROM {self.name} WHERE number = ?"
        return self.db.execute(question, (number,)).fetchone() is not None

    def __getitem__(self, number: int) -> Box:
        if number not in self.out:
            question = f"SELECT box FROM {self.name} WHERE number = ?"
            row = self.db.execute(question, (number,)).fetchone()
            if row is None:
                raise KeyError(number)
            self.before[number] = row[0]
            self.out[number] = self.unpack(number, row[0])
        return self.out[number]

    def __setitem__(self, number: int, box: Box) -> None:
        self.out[number] = box

    def put_back(self) -> None:
        """Only what has changed."""
        texts = {number: packing.pack(box) for number, box in self.out.items()}
        self.db.executemany(
            f"INSERT INTO {self.name} VALUES (?, ?)"
            " ON CONFLICT (number) DO UPDATE SET box = excluded.box",
            [new for new in texts.items() if new[1] != self.before.get(new[0])],
        )


class Tables:
    def __init__(self, db: sqlite3.Connection) -> None:
        self.db = db
        self.requests = Table(db, "requests", packing.request)
        self.guests = Table(db, "guests", packing.guest)
        self.trips = Table(db, "trips", packing.trip)
        self.bills = Table(db, "bills", packing.bill)

    def open_trip(self, driver: int) -> Trip | None:
        question = (
            "SELECT number FROM trips WHERE box ->> 'driver' = ? AND NOT box ->> 'over'"
        )
        row = self.db.execute(question, (driver,)).fetchone()
        return self.trips[row[0]] if row else None

    def unpaid(self) -> list[int]:
        rows = self.db.execute("SELECT number FROM bills WHERE NOT box ->> 'over'")
        return [number for (number,) in rows]


class SqliteShelf:
    def __init__(self, path: Path | str) -> None:
        self.db = sqlite3.connect(path, autocommit=True)
        self.db.executescript(TABLES)

    def __enter__(self) -> Tables:
        self.db.execute("BEGIN IMMEDIATE")  # from here on, all others have to wait
        self.tables = Tables(self.db)
        return self.tables

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        try:
            if error is None:
                for table in ("requests", "guests", "trips", "bills"):
                    getattr(self.tables, table).put_back()
                self.db.execute("COMMIT")
        finally:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")

    def close(self) -> None:
        self.db.close()

    def today(self) -> list[Line]:
        """The board asks the database directly. No box is unpacked, and no rule is asked."""
        return [Line(a, b, Money(c)) for a, b, c in self.db.execute(BOARD)]
