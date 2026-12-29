"""What if it stops exactly here? We kill the database in the middle of the work, again and again.

Eight people write at the same time. For each of them, two things belong together: something is on its
way, and the bag of a courier has one thing more. Whoever has his answer, writes it down here.
"""

import random
import threading
import time
from itertools import count

import psycopg

from own import House, Line, house

FALLS, WRITERS = 20, 8
TABLES = """
CREATE TABLE deliveries (thing integer PRIMARY KEY, courier integer NOT NULL);
CREATE TABLE bags (courier integer PRIMARY KEY, things integer NOT NULL);
INSERT INTO bags SELECT n, 0 FROM generate_series(1, 8) AS n;
"""


def deliver(line: Line, thing: int, courier: int) -> None:
    """Two rows change, and they belong together."""
    with line.transaction():
        line.execute("INSERT INTO deliveries VALUES (%s, %s)", [thing, courier])
        more = "UPDATE bags SET things = things + 1 WHERE courier = %s"
        line.execute(more, [courier])


def write(server: House, courier: int, numbers: count[int], told: list[int]) -> None:
    """Brings one thing after the other, until the house falls."""
    try:
        with server.line() as line:
            while True:
                thing = next(numbers)
                deliver(line, thing, courier)
                told.append(thing)  # now he has his answer
    except psycopg.OperationalError:
        pass  # there is nobody any more at the other end of the line


def fall(server: House, numbers: count[int], told: list[int], after: float) -> float:
    """Everybody works, and in the middle, everything stops. How long until it answers again?"""
    writers = [
        threading.Thread(target=write, args=(server, courier, numbers, told))
        for courier in range(1, WRITERS + 1)
    ]
    for writer in writers:
        writer.start()
    time.sleep(after)
    server.fall()
    for writer in writers:
        writer.join()
    start = time.perf_counter()
    server.open()
    return time.perf_counter() - start


def main() -> None:
    """The same with two settings: does it wait for the disk before it says yes?"""
    print(
        f"{'synchronous_commit':<20} {'told':>7} {'lost':>5} {'half':>5} {'not told':>9} {'open again':>11}"
    )
    for setting in ("on", "off"):
        dice, numbers = random.Random(65), count(1)
        told: list[int] = []
        half = 0
        slowest = 0.0
        with house(synchronous_commit=setting) as server:
            with server.line() as line:
                line.execute(TABLES)
            for _ in range(FALLS):
                after = fall(server, numbers, told, dice.uniform(0.2, 0.5))
                slowest = max(slowest, after)
                with server.line() as line:
                    half += len(
                        line.execute(
                            "SELECT courier FROM bags LEFT JOIN deliveries USING (courier)"
                            " GROUP BY courier, things HAVING count(thing) <> things"
                        ).fetchall()
                    )
            with server.line() as line:
                stored = {
                    row[0] for row in line.execute("SELECT thing FROM deliveries")
                }
        lost, silent = set(told) - stored, stored - set(told)
        print(
            f"{setting:<20} {len(told):>7,} {len(lost):>5,} {half:>5} {len(silent):>9} {slowest:>9.1f} s"
        )


if __name__ == "__main__":
    main()
