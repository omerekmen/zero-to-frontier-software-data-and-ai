"""Who waits for whom? A change that needs no time, and a door that is closed for everybody.

Somebody reads for a long time. Somebody else wants to add a column. And then the guests come.
"""

import threading
import time
from collections.abc import Callable
from contextlib import suppress

import psycopg

from own import House, house

READS = 1.0  # seconds, for which somebody counts slowly
TABLES = """
CREATE TABLE things (thing integer PRIMARY KEY, what text NOT NULL);
INSERT INTO things SELECT n, 'grey hat' FROM generate_series(1, 1000) AS n;
"""


def long_reader(server: House) -> None:
    """Marta counts something, and it takes a second."""
    with server.line() as line, line.transaction():
        line.execute("SELECT count(*) FROM things")
        line.execute("SELECT pg_sleep(%s)", [READS])


def add_column(server: House) -> None:
    """Oscar adds a column. He needs the whole table for himself, but only for a moment."""
    with server.line() as line:
        line.execute("ALTER TABLE things ADD COLUMN colour text")


def patient_column(server: House) -> None:
    """The same, but he gives up after 20 milliseconds, and tries again a little later."""
    with server.line() as line:
        line.execute("SET lock_timeout = '20ms'")
        while True:
            with suppress(psycopg.errors.LockNotAvailable):
                line.execute("ALTER TABLE things ADD COLUMN colour text")
                return
            time.sleep(0.05)


def guests(server: House, seconds: float) -> list[tuple[float, float]]:
    """Every ten milliseconds, a guest asks for one thing. When did he come, and how long did he wait?"""
    waits: list[tuple[float, float]] = []
    start = time.perf_counter()

    def guest(at: float) -> None:
        with server.line() as line:
            time.sleep(max(0.0, start + at - time.perf_counter()))
            line.execute("SELECT * FROM things WHERE thing = 7").fetchone()
            waits.append((at, (time.perf_counter() - start - at) * 1_000))

    times = [n / 100 for n in range(round(seconds * 100))]
    people = [threading.Thread(target=guest, args=(at,)) for at in times]
    for person in people:
        person.start()
    for person in people:
        person.join()
    return sorted(waits)


def play(change: Callable[[House], None] | None) -> list[tuple[float, float]]:
    """The reader comes first, 0.2 seconds later the change, and all the time, guests."""
    with house(max_connections=300) as server:
        with server.line() as line:
            for statement in TABLES.strip().split(";\n"):
                line.execute(statement.rstrip(";").encode())
        others = [threading.Timer(0.1, long_reader, [server])]
        if change:
            others.append(threading.Timer(0.3, change, [server]))
        for other in others:
            other.start()
        waits = guests(server, 1.5)
        for other in others:
            other.join()
        return waits


def main() -> None:
    """Without a change, with one, and with a patient one."""
    print(
        f"{'150 guests':<32} {'median ms':>9} {'longest ms':>11} {'more than 100 ms':>17}"
    )
    longest = []
    for name, change in (
        ("somebody reads for a second", None),
        ("and somebody adds a column", add_column),
        ("with lock_timeout, and again", patient_column),
    ):
        played = play(change)
        waits = sorted(ms for _, ms in played)
        late = sum(ms > 100 for ms in waits)
        print(
            f"{name:<32} {waits[len(waits) // 2]:>9.1f} {waits[-1]:>11.0f} {late:>17}"
        )
        tenths = range(15)
        longest.append(
            [max(ms for at, ms in played if int(at * 10) == t) for t in tenths]
        )
    print(
        "\nthe longest wait of the ten guests who came in this tenth of a second, in ms"
    )
    print("came at      ", *(f"{t / 10:>4.1f}" for t in range(15)))
    for name, row in zip(
        ("reads", "adds a column", "lock_timeout"), longest, strict=True
    ):
        print(f"{name:<13}", *(f"{ms:>4.0f}" for ms in row))


if __name__ == "__main__":
    main()
