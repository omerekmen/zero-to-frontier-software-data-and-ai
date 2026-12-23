"""Two copies of a server want to give away the same drivers. Each of them has a lock."""

import sqlite3
from collections.abc import Callable
from contextlib import closing
from multiprocessing import Barrier, Pool
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier as Meeting
from threading import Lock

type Way = Callable[[sqlite3.Connection, int, str], bool]

DRIVERS = 500
lock = Lock()  # every process has its own
meeting: Meeting


def look_and_act(database: sqlite3.Connection, driver: int, rider: str) -> bool:
    with lock:
        question = "SELECT rider FROM drivers WHERE driver = ?"
        (taken,) = database.execute(question, (driver,)).fetchone()
        if taken is not None:
            return False
        order = "UPDATE drivers SET rider = ? WHERE driver = ?"
        database.execute(order, (rider, driver))
        return True


def in_one_step(database: sqlite3.Connection, driver: int, rider: str) -> bool:
    order = "UPDATE drivers SET rider = ? WHERE driver = ? AND rider IS NULL"
    return database.execute(order, (rider, driver)).rowcount == 1


def server(file: Path, way: Way, rider: str) -> set[int]:
    """Asks for every driver, and returns those that this server has given away."""
    with closing(sqlite3.connect(file, autocommit=True)) as database:
        given = set()
        for driver in range(DRIVERS):
            meeting.wait()  # both servers ask at the same moment
            if way(database, driver, rider):
                given.add(driver)
        return given


def start(barrier: Meeting) -> None:
    global meeting
    meeting = barrier


if __name__ == "__main__":
    for way in look_and_act, in_one_step:
        with TemporaryDirectory() as folder, Pool(2, start, [Barrier(2)]) as servers:
            file = Path(folder) / "drivers.db"
            with closing(sqlite3.connect(file)) as database, database:
                database.execute(
                    "CREATE TABLE drivers (driver INTEGER PRIMARY KEY, rider)"
                )
                numbers = [(driver,) for driver in range(DRIVERS)]
                database.executemany("INSERT INTO drivers (driver) VALUES (?)", numbers)
            jobs = [(file, way, "Maya"), (file, way, "Tom")]
            maya, tom = servers.starmap(server, jobs, chunksize=1)
        print(
            f"{way.__name__:13}{len(maya & tom):4} of {DRIVERS} drivers given away twice"
        )
