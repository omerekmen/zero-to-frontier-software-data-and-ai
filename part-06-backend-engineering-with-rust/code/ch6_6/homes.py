"""Opens the new house. Its shelf stands in PostgreSQL, and the evening is the one of chapter 6.4.

Everything else that a test needs, the tests of chapter 6.4 have already: how to ask, how to listen,
and what has to come back.
"""

import subprocess
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import date
from itertools import count
from pathlib import Path
from tempfile import TemporaryDirectory

import psycopg

from shelf import HERE, address

sys.path.append(str(HERE.parent / "ch6_4"))

import houses
import own
from houses import House

EVENING = houses.HERE / "evening"
TODAY = date(2026, 12, 12)
MIGRATIONS = HERE / "rides/crates/shelf/migrations"

__all__ = ["House", "Shelves", "fill", "houses", "opened", "own", "shelves"]

type Shelves = Callable[[], str]


def fill(line: own.Line) -> None:
    """The evening of chapter 6.4 moves from its three files into the tables.

    We make the tables by hand, as Clara and Oscar did. So the house has to find out for itself that
    its first migration is done already.
    """
    line.execute((MIGRATIONS / "1_shelf.sql").read_bytes())
    for row in (EVENING / "accounts.txt").read_text().splitlines():
        badge, guest, metres = row.split()
        line.execute("INSERT INTO guests VALUES (%s, %s, %s)", (guest, badge, metres))
    for row in (EVENING / "trips.txt").read_text().splitlines():
        line.execute(
            "INSERT INTO rides VALUES (%s, %s, '2026-12-10', 'Harbour')", row.split()
        )
    for row in (EVENING / "day.log").read_text().splitlines():
        _, thing, ride, day, what = row.split(maxsplit=4)
        found = (thing, ride, TODAY.replace(day=int(day)), what)
        line.execute("INSERT INTO things VALUES (%s, %s, %s, %s)", found)
    line.execute("INSERT INTO couriers VALUES ('Inês', '2'), ('Rui', '1')")


@contextmanager
def shelves(**settings: object) -> Iterator[Shelves]:
    """A server of our own. Whoever calls it gets the address of a new shelf with this evening."""
    with own.house(max_connections=300, **settings) as here:
        with here.line() as line:
            line.execute("CREATE DATABASE evening")
        with psycopg.connect(address(here, "evening"), autocommit=True) as line:
            fill(line)
        number = count(1)

        def new() -> str:
            name = f"shelf_{next(number)}"
            with here.line() as line:
                line.execute(f"CREATE DATABASE {name} TEMPLATE evening")
            return address(here, name)

        yield new


@contextmanager
def opened(shelf: str, bank: int = 250) -> Iterator[House]:
    """Opens a house in front of this shelf, and closes it at the end, if it is still open."""
    program = houses.build(HERE / "rides") / "house"
    call = [str(program), "server", shelf, "0", TODAY.isoformat(), str(bank)]
    with TemporaryDirectory(prefix="house-") as name:
        log = Path(name) / "house.log"
        with (
            log.open("w") as out,
            subprocess.Popen(
                call, stdin=subprocess.PIPE, stdout=out, stderr=out
            ) as process,
        ):
            try:
                assert process.stdin is not None
                port = houses.port_of(process, log, "open at")
                yield House("rust", port, port, process, process.stdin, log)
            finally:
                process.kill()
