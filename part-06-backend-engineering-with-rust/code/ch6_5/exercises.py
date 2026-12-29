"""The numbers behind some answers to the exercises."""

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from math import ceil

from asks import ask
from clara import Names, Rules, closure, names, split
from own import House, Line, house
from year import fill


def number(line: Line, question: str, *values: object) -> int:
    """One number."""
    row = line.execute(question.encode(), values or None).fetchone()
    assert row is not None
    return int(str(row[0]))


def a_rule_without_a_table() -> None:
    """A courier works in one district only. A guest has one courier in each district."""
    everything = names("guest district courier")
    rules: Rules = [
        (names("guest district"), names("courier")),
        (names("courier"), names("district")),
    ]
    tables: list[Names] = split(everything, rules)
    print("the tables:", *(sorted(table) for table in tables))
    for left, right in rules:
        inside = any(left | right <= table for table in tables)
        print(
            f"    {sorted(left)} -> {sorted(right)}: one table can guard it: {inside}"
        )
    print(
        "    known from guest and courier:",
        sorted(closure(names("guest courier"), rules)),
    )


def how_high() -> None:
    """366 names on a leaf, 285 signposts on every other page."""
    print("\nhow high is the tree?")
    for n in (10**6, 10**8, 10**9, 10**10):
        steps = [ceil(n / 366)]
        while steps[0] > 1:
            steps.insert(0, ceil(steps[0] / 285))
        print(f"    {n:>14,} names: {len(steps)} steps, {steps}")


def share_of_pages(line: Line) -> None:
    """If a row is wanted with the chance p, a page with 157 rows is needed with 1 - (1 - p) ** 157."""
    print("\nhow many pages do scattered rows need?")
    line.execute("CREATE INDEX rides_guest ON rides (guest)")
    line.execute("VACUUM ANALYZE")
    for last in (1, 10, 50, 100):
        rows = number(line, "SELECT count(*) FROM rides WHERE guest <= %s", last)
        by_hand = 6_370 * (1 - (1 - rows / 1e6) ** 157)
        asked = "SELECT sum(length(district)) FROM rides WHERE guest <= %s"
        found = number(
            line,
            "SELECT count(DISTINCT (ctid::text::point)[0]) FROM rides WHERE guest <= %s",
            last,
        )
        assert ask(line, asked, last).found == 1
        print(
            f"    {rows:>6,} rows: {by_hand:>6,.0f} pages by hand, {found:>6,} in truth"
        )


def which_list(line: Line) -> None:
    """The harbour in December, with two lists that hold the same columns in another order."""
    print("\nthe rides from the harbour in the last week of the year")
    question = "SELECT count(*) FROM rides WHERE district = %s AND day >= '2026-12-25'"
    for columns in ("(day)", "(day, district)", "(district, day)"):
        line.execute(f"CREATE INDEX mine ON rides {columns}".encode())
        line.execute("VACUUM ANALYZE rides")
        node = ask(line, question, "Harbour", cold=True)
        print(f"    {columns:<16} {node.pages:>5} pages   {node.way()}")
        line.execute("DROP INDEX mine")


def a_reference_without_a_list(line: Line) -> None:
    """If a guest goes, somebody has to look whether a ride still points to her."""
    print("\na hundred guests without a ride are deleted")
    line.execute("DROP INDEX rides_guest")
    for name in ("no list by guest", "a list by guest"):
        rows = "SELECT n, 'new-' || n, 0 FROM generate_series(20001, 20100) AS n"
        line.execute(f"INSERT INTO guests {rows}".encode())
        start = time.perf_counter()
        line.execute("DELETE FROM guests WHERE guest > 20000")
        print(f"    {name:<18} {(time.perf_counter() - start) * 1_000:>8,.0f} ms")
        line.execute("CREATE INDEX IF NOT EXISTS rides_guest ON rides (guest)")


def a_small_list(line: Line) -> None:
    """Only fifty deliveries have no courier yet. Why should the others stand in the list?"""
    print("\nwhich deliveries have no courier yet?")
    line.execute(
        "UPDATE deliveries SET courier = NULL"
        " WHERE thing IN (SELECT thing FROM deliveries ORDER BY thing DESC LIMIT 50)"
    )
    for name, statement in (
        ("all deliveries", "CREATE INDEX open ON deliveries (courier, thing)"),
        (
            "only the open ones",
            "CREATE INDEX open ON deliveries (thing) WHERE courier IS NULL",
        ),
    ):
        line.execute(statement.encode())
        line.execute("VACUUM ANALYZE deliveries")
        size = number(line, "SELECT pg_relation_size('open') / 8192")
        asked = ask(
            line, "SELECT thing FROM deliveries WHERE courier IS NULL ORDER BY thing"
        )
        print(f"    a list of {name:<20} {size:>4} pages, {asked.looks} looks")
        line.execute("DROP INDEX open")


def take_a_job(server: House, question: str) -> tuple[int, int]:
    """Takes the first open job, works on it for two milliseconds, and goes home if there is none."""
    done = empty = 0
    with server.line() as line:
        while True:
            with line.transaction():
                job = line.execute(question.encode()).fetchone()
                if job is None:
                    if number(line, "SELECT count(*) FROM jobs WHERE NOT done") == 0:
                        return done, empty
                    empty += 1
                    continue
                time.sleep(0.002)
                line.execute("UPDATE jobs SET done = true WHERE job = %s", [job[0]])
                done += 1


def many_workers(server: House) -> None:
    """Eight workers, four hundred jobs, and two words."""
    print("\n8 workers, 400 jobs of 2 ms")
    first = "SELECT job FROM jobs WHERE NOT done ORDER BY job LIMIT 1 FOR UPDATE"
    for words_ in ("", " SKIP LOCKED"):
        with server.line() as line, ThreadPoolExecutor(8) as pool:
            line.execute("DROP TABLE IF EXISTS jobs")
            line.execute(
                "CREATE TABLE jobs (job integer PRIMARY KEY, done boolean NOT NULL)"
            )
            line.execute(
                "INSERT INTO jobs SELECT n, false FROM generate_series(1, 400) AS n"
            )
            start = time.perf_counter()
            workers = [
                pool.submit(take_a_job, server, first + words_) for _ in range(8)
            ]
            answers = [worker.result() for worker in workers]
            ms = (time.perf_counter() - start) * 1_000
        empty = sum(answer[1] for answer in answers)
        print(
            f"    FOR UPDATE{words_:<12} {ms:>6.0f} ms, {empty:>4} times nothing, although jobs are left"
        )


def who_keeps_them(server: House) -> None:
    """Three people have fallen asleep in the middle of a transaction."""
    print("\nwho keeps old versions alive? 1,000 rows, changed 10 times")
    sleepers: dict[str, Callable[[Line], object]] = {
        "nobody sleeps": lambda _: None,
        "READ COMMITTED, has only read": lambda line: line.execute(
            "SELECT * FROM guests"
        ),
        "READ COMMITTED, has written": lambda line: line.execute(
            "INSERT INTO other VALUES (1)"
        ),
        "REPEATABLE READ, has only read": lambda line: line.execute(
            "SELECT * FROM guests"
        ),
    }
    for name, falls_asleep in sleepers.items():
        with server.line() as line, server.line() as sleeper:
            line.execute("DROP TABLE IF EXISTS few, other")
            line.execute(
                "CREATE TABLE few AS SELECT n, 0 AS value FROM generate_series(1, 1000) n"
            )
            line.execute("CREATE TABLE other (n integer)")
            level = "REPEATABLE READ" if "REPEATABLE" in name else "READ COMMITTED"
            sleeper.execute(f"BEGIN ISOLATION LEVEL {level}".encode())
            falls_asleep(sleeper)
            for _ in range(10):
                line.execute("UPDATE few SET value = value + 1")
            line.execute("VACUUM few")
            kept = number(line, "SELECT dead_tuple_count FROM pgstattuple('few')")
            print(f"    {name:<32} {kept:>6,} old versions are still there")


def one_sync_for_many(server: House) -> None:
    """So many transactions end at the same time, and one sync is enough for all of them."""
    print("\nhow many transactions share one sync?")

    def write(count: int) -> None:
        with server.line() as line:
            for _ in range(count):
                line.execute("INSERT INTO other VALUES (1)")

    syncs = "SELECT fsyncs FROM pg_stat_io WHERE object = 'wal' AND backend_type = 'client backend'"
    syncs += " AND context = 'normal'"
    for writers in (1, 4, 16, 64):
        with server.line() as line, ThreadPoolExecutor(writers) as pool:
            before, start = number(line, syncs), time.perf_counter()
            for job in [pool.submit(write, 3_200 // writers) for _ in range(writers)]:
                job.result()
            seconds = time.perf_counter() - start
            line.execute("SELECT pg_stat_force_next_flush()")
            share = 3_200 / (number(line, syncs) - before)
        print(
            f"    {writers:>3} writers: {share:>5.1f} for each sync, {3_200 / seconds:>7,.0f} a second"
        )


def main() -> None:
    """All of them, one after the other."""
    a_rule_without_a_table()
    how_high()
    with house(autovacuum="off", max_connections=100) as server:
        with server.line() as line:
            fill(line)
            line.execute("CREATE EXTENSION pgstattuple")
            share_of_pages(line)
            which_list(line)
            a_reference_without_a_list(line)
            a_small_list(line)
        many_workers(server)
        who_keeps_them(server)
        one_sync_for_many(server)


if __name__ == "__main__":
    main()
