"""Two servers, and one umbrella. In chapter 6.1, both of them have said yes.

Eight servers get the same wish at the same moment, a thousand times. Only one of them may say yes.
"""

import threading
import time
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from itertools import count

from psycopg.errors import DeadlockDetected, SerializationFailure

from own import House, Line, house

THINGS, SERVERS = 1_000, 8
TABLES = """
CREATE TABLE things (thing integer PRIMARY KEY, promised_by integer);
CREATE TABLE notes (thing integer NOT NULL, server integer NOT NULL);
CREATE TABLE promises (thing integer PRIMARY KEY, server integer NOT NULL);
INSERT INTO things SELECT n FROM generate_series(1, 1000) AS n;
VACUUM ANALYZE things;
"""
type Way = Callable[[Line, int, int], bool]


def ask_then_write(line: Line, thing: int, server: int) -> bool:
    """Is there already a note about it? If not, we write one."""
    asked = line.execute("SELECT FROM notes WHERE thing = %s", [thing])
    if asked.fetchone() is not None:
        return False
    line.execute("INSERT INTO notes VALUES (%s, %s)", [thing, server])
    return True


def hold_it(line: Line, thing: int, server: int) -> bool:
    """First we take the thing into our hand. Whoever comes later has to wait."""
    line.execute("SELECT FROM things WHERE thing = %s FOR UPDATE", [thing])
    return ask_then_write(line, thing, server)


def one_statement(line: Line, thing: int, server: int) -> bool:
    """Question and change are one and the same statement."""
    mine = "UPDATE things SET promised_by = %s WHERE thing = %s AND promised_by IS NULL"
    return line.execute(mine, [server, thing]).rowcount == 1


def a_key(line: Line, thing: int, server: int) -> bool:
    """The table itself does not allow a second one."""
    mine = "INSERT INTO promises VALUES (%s, %s) ON CONFLICT DO NOTHING"
    return line.execute(mine, [thing, server]).rowcount == 1


WAYS: dict[str, tuple[str, Way]] = {
    "ask, then write": ("READ COMMITTED", ask_then_write),
    "the same, REPEATABLE READ": ("REPEATABLE READ", ask_then_write),
    "the same, SERIALIZABLE": ("SERIALIZABLE", ask_then_write),
    "hold it: FOR UPDATE": ("READ COMMITTED", hold_it),
    "one statement: UPDATE ... WHERE": ("READ COMMITTED", one_statement),
    "a key: INSERT ... ON CONFLICT": ("READ COMMITTED", a_key),
}


def begin_again(line: Line, level: str, deed: Callable[[], bool]) -> tuple[bool, int]:
    """If somebody was faster, we do everything again, from the first look on. How often?"""
    for tries in count():
        try:
            with line.transaction():
                line.execute(f"SET TRANSACTION ISOLATION LEVEL {level}".encode())
                return deed(), tries
        except SerializationFailure, DeadlockDetected:
            continue
    raise AssertionError("nobody can come here")


def work(
    server: House, number: int, name: str, start: threading.Barrier
) -> tuple[list[int], int]:
    """One of the servers. For each thing, it tries until it knows."""
    level, way = WAYS[name]
    said, again = [], 0
    with server.line() as line:
        for thing in range(1, THINGS + 1):
            start.wait()  # all of them ask at the same moment
            yes, tries = begin_again(line, level, partial(way, line, thing, number))
            again += tries
            if yes:
                said.append(thing)
    return said, again


def main() -> None:
    """All ways, one after the other."""
    print(f"{'1,000 things, 8 servers want each':<34}", end="")
    print(f"{'one yes':>8} {'more':>5} {'none':>5} {'again':>6} {'ms':>6}")
    for name in WAYS:
        with house() as server, ThreadPoolExecutor(SERVERS) as pool:
            with server.line() as line:
                for statement in TABLES.strip().split(";\n"):
                    line.execute(statement.rstrip(";").encode())
            before, start = time.perf_counter(), threading.Barrier(SERVERS)
            jobs = [pool.submit(work, server, n, name, start) for n in range(SERVERS)]
            answers = [job.result() for job in jobs]
            ms = (time.perf_counter() - before) * 1_000 / THINGS
        times = Counter(thing for said, _ in answers for thing in said)
        one = sum(n == 1 for n in times.values())
        more, none = len(times) - one, THINGS - len(times)
        again = sum(again for _, again in answers)
        print(f"{name:<34}{one:>8} {more:>5} {none:>5} {again:>6,} {ms:>6.2f}")


if __name__ == "__main__":
    main()
