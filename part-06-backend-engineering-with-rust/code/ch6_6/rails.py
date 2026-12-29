"""What does it cost to change a table with a million rides, while the guests come and go?

For every change we write down how long it takes, and how long the unluckiest guest had to wait. One
guest only reads, and another one also writes. Has PostgreSQL written the whole table anew? Then the
table lies in another file afterwards.

    uv run --frozen rails.py
"""

import random
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from threading import Event, Thread
from time import perf_counter, sleep

from shelf import House, filled

RIDES = 1_000_000
READ = "SELECT day FROM rides WHERE ride = %s"
WRITE = "UPDATE rides SET district = district WHERE ride = %s"

# what we do, and how we take it back. If there are two lines for it, we do one after the other
CHANGES: list[tuple[str, list[str], str]] = [
    (
        "a new column, still empty",
        ["ALTER TABLE rides ADD COLUMN note text"],
        "ALTER TABLE rides DROP COLUMN note",
    ),
    (
        "a new column, the same for all",
        ["ALTER TABLE rides ADD COLUMN seats integer NOT NULL DEFAULT 4"],
        "ALTER TABLE rides DROP COLUMN seats",
    ),
    (
        "a new column, for each its own",
        ["ALTER TABLE rides ADD COLUMN code uuid NOT NULL DEFAULT uuidv7()"],
        "ALTER TABLE rides DROP COLUMN code",
    ),
    (
        "integer becomes bigint",
        ["ALTER TABLE rides ALTER COLUMN guest TYPE bigint"],
        "ALTER TABLE rides ALTER COLUMN guest TYPE integer",
    ),
    (
        "never empty, at once",
        [
            "ALTER TABLE rides ALTER COLUMN day DROP NOT NULL",
            "ALTER TABLE rides ALTER COLUMN day SET NOT NULL",
        ],
        "",
    ),
    (
        "never empty, first new rows",
        [
            "ALTER TABLE rides ALTER COLUMN day DROP NOT NULL",
            "ALTER TABLE rides ADD CONSTRAINT day_is_there NOT NULL day NOT VALID",
        ],
        "",
    ),
    (
        "... and then the old ones",
        ["ALTER TABLE rides VALIDATE CONSTRAINT day_is_there"],
        "",
    ),
    (
        "a reference, at once",
        [
            "ALTER TABLE rides DROP CONSTRAINT rides_guest_fkey",
            (
                "ALTER TABLE rides ADD CONSTRAINT rides_guest_fkey"
                " FOREIGN KEY (guest) REFERENCES guests"
            ),
        ],
        "",
    ),
    (
        "a reference, first new rows",
        [
            "ALTER TABLE rides DROP CONSTRAINT rides_guest_fkey",
            (
                "ALTER TABLE rides ADD CONSTRAINT rides_guest_fkey"
                " FOREIGN KEY (guest) REFERENCES guests NOT VALID"
            ),
        ],
        "",
    ),
    (
        "... and then the old ones",
        ["ALTER TABLE rides VALIDATE CONSTRAINT rides_guest_fkey"],
        "",
    ),
    (
        "a list",
        ["CREATE INDEX rides_day ON rides (day)"],
        "DROP INDEX rides_day",
    ),
    (
        "a list, CONCURRENTLY",
        ["CREATE INDEX CONCURRENTLY rides_day ON rides (day)"],
        "DROP INDEX rides_day",
    ),
    (
        "a column gets another name",
        ["ALTER TABLE rides RENAME COLUMN district TO area"],
        "ALTER TABLE rides RENAME COLUMN area TO district",
    ),
]


@dataclass
class Guest:
    """Asks again and again, and remembers his longest wait since we have looked last."""

    here: House
    sql: str
    longest: float = 0
    errors: int = 0
    done: Event = field(default_factory=Event)

    def __post_init__(self) -> None:
        self.dice = random.Random(66)
        self.thread = Thread(target=self.ask, daemon=True)
        self.thread.start()

    def ask(self) -> None:
        with self.here.line() as line:
            while not self.done.is_set():
                begin = perf_counter()
                try:
                    line.execute(self.sql, [self.dice.randint(1, RIDES)])
                except Exception:  # noqa: BLE001 - whatever it is, he has got no answer
                    self.errors += 1
                self.longest = max(self.longest, perf_counter() - begin)
                sleep(0.001)

    def look(self) -> str:
        """His longest wait in milliseconds, and it begins anew."""
        longest, self.longest = self.longest, 0
        return f"{longest * 1000:9.0f}"


@contextmanager
def guests(here: House) -> Iterator[list[Guest]]:
    """One of them reads, and the other one writes."""
    both = [Guest(here, READ), Guest(here, WRITE)]
    try:
        yield both
    finally:
        for guest in both:
            guest.done.set()
            guest.thread.join()


def changes(here: House) -> None:
    """Every change by itself, and between them, the table is as it was."""
    print(f"{'':32}{'takes':>9}{'reader':>9}{'writer':>9}  the table lies")
    with guests(here) as both, here.line() as line:
        for name, steps, back in CHANGES:
            *before, change = steps
            for step in before:
                line.execute(step)
            sleep(0.3)
            place = "SELECT pg_relation_filenode('rides')"
            there = line.execute(place).fetchone()
            for guest in both:
                guest.look()
            begin = perf_counter()
            line.execute(change)
            took = perf_counter() - begin
            sleep(0.02)
            waits = "".join(guest.look() for guest in both)
            moved = line.execute(place).fetchone() != there
            print(
                f"{name:32}{took * 1000:9.0f}{waits}  "
                f"{'in a new file' if moved else 'where it was'}"
            )
            if back:
                line.execute(back)


def pieces(here: House) -> None:
    """Every ride gets a note. How long does somebody wait who wants to change the same ride?"""
    print(f"\n{'a note for a million rides':32}{'takes':>9}{'reader':>9}{'writer':>9}")
    ways: dict[str, Callable[[], None]] = {}
    with guests(here) as both, here.line() as line:
        line.execute("ALTER TABLE rides ADD COLUMN IF NOT EXISTS note text")

        def write(piece: int) -> None:
            for first in range(1, RIDES + 1, piece):
                line.execute(
                    "UPDATE rides SET note = 'seen' WHERE ride BETWEEN %s AND %s",
                    [first, first + piece - 1],
                )

        ways["all at once"] = lambda: write(RIDES)
        ways["5,000 at a time"] = lambda: write(5_000)
        for name, way in ways.items():
            line.execute("VACUUM rides")
            for guest in both:
                guest.look()
            begin = perf_counter()
            way()
            took = perf_counter() - begin
            sleep(0.02)
            waits = "".join(guest.look() for guest in both)
            print(f"{name:32}{took * 1000:9.0f}{waits}")


if __name__ == "__main__":
    with filled() as ours:
        changes(ours)
        pieces(ours)
