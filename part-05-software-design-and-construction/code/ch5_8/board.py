"""The screen on Maya's wall: what has every driver done today? Three ways to answer."""

import csv
import sqlite3
import sys
from collections.abc import Callable
from datetime import datetime, timedelta
from functools import partial
from pathlib import Path
from time import perf_counter

from rides.model.money import Money
from rides.needs import Line
from rides.office import Office
from rides.tools.paper_bank import PaperBank
from rides.tools.sqlite_shelf import SqliteShelf

FRIDAY = Path(__file__).parent.parent / "ch5_7" / "friday.csv"
NOON = datetime(2026, 12, 18, 12)


def at(clock: str) -> datetime:
    """After midnight, it is still Friday for us."""
    hours, minutes = map(int, clock.split(":"))
    return NOON + timedelta(hours=hours - 12 + 24 * (hours < 6), minutes=minutes)


def play_friday(shelf: SqliteShelf) -> None:
    """The Friday of chapter 5.7, once more, through the office."""
    times: list[datetime] = [NOON]
    office = Office(shelf, PaperBank(), lambda: times[-1])
    with FRIDAY.open() as file:
        for row in csv.DictReader(file):
            times.append(at(row["asked"]))
            km = (int(row["cents"] or 400) - 325) / 95
            number, _ = office.ask(row["guest"], km)
            if row["accepted"]:
                times.append(at(row["accepted"]))
                office.accept(number, int(row["driver"]), 9)
            if row["cancelled"]:
                times.append(at(row["cancelled"]))
                office.cancel(number)
            if row["got_in"]:
                office.get_in(number)
                office.get_out(number)


def through_the_model(shelf: SqliteShelf) -> list[Line]:
    """Takes every trip and every bill from the shelf, as the office would do."""
    lines: dict[int, Line] = {}
    with shelf as boxes:
        for number in range(1, len(boxes.trips) + 1):
            trip = boxes.trips[number]
            for guest in trip.arrived:
                old = lines.get(trip.driver, Line(trip.driver, 0, Money(0)))
                money = old.money + boxes.bills[guest].amount
                lines[trip.driver] = Line(trip.driver, old.guests + 1, money)
    return [lines[driver] for driver in sorted(lines)]


# A table that already looks like the screen. The database keeps it up to date by itself, in the
# same moment in which a bill is written.
KEPT = """
CREATE TABLE board (driver INTEGER PRIMARY KEY, guests INT, cents INT) STRICT;
CREATE TRIGGER keep_the_board AFTER INSERT ON bills WHEN new.box ->> 'reason' = 'a trip'
BEGIN
    INSERT INTO board
    SELECT box ->> 'driver', 1, new.box ->> 'cents' FROM requests WHERE number = new.number
    ON CONFLICT DO UPDATE SET guests = guests + 1, cents = cents + excluded.cents;
END;
"""


def from_the_table(shelf: SqliteShelf) -> list[Line]:
    rows = shelf.db.execute("SELECT * FROM board ORDER BY driver")
    return [Line(a, b, Money(c)) for a, b, c in rows]


def questions(db: sqlite3.Connection, job: Callable[[], object]) -> int:
    """How many commands does the database hear?"""
    heard: list[str] = []
    db.set_trace_callback(heard.append)
    job()
    db.set_trace_callback(None)
    return len(heard)


def milliseconds(job: Callable[[], object], rounds: int) -> float:
    """The best of several rounds."""
    times = []
    for _ in range(rounds):
        start = perf_counter()
        job()
        times.append(perf_counter() - start)
    return min(times) * 1000


WAYS: dict[str, Callable[[SqliteShelf], list[Line]]] = {
    "through the model": through_the_model,
    "one question": SqliteShelf.today,
    "a table of its own": from_the_table,
}


def main(*what: str) -> None:
    shelf = SqliteShelf(":memory:")
    shelf.db.executescript(KEPT)
    play_friday(shelf)
    if "times" in what:
        for name, way in WAYS.items():
            print(f"{name:20} {milliseconds(partial(way, shelf), 30):8.3f} ms")
        return
    board = through_the_model(shelf)
    print("driver  guests       money")
    for line in board[:3]:
        print(f"{line.driver:6} {line.guests:7} {line.money!s:>11}")
    print(f"... and {len(board) - 3} more\n")
    for name, way in WAYS.items():
        number = questions(shelf.db, partial(way, shelf))
        print(
            f"{name:20} {number:5,} questions   the same board: {way(shelf) == board}"
        )


if __name__ == "__main__":
    main(*sys.argv[1:])
