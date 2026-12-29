"""Everything has a moment, and nobody ever changes it: points of time in PostgreSQL.

uv run --frozen clock.py
"""

import math
import random
from collections import Counter
from datetime import date, timedelta
from time import perf_counter

from shelf import Line, ask, house, quickly

CARS, DAYS = 100, 7
# A hundred cars say every ten seconds how warm it is.
POINTS = f"""
CREATE TABLE warmth (at timestamptz NOT NULL, car integer NOT NULL, degrees real NOT NULL);
INSERT INTO warmth
SELECT '2026-12-24'::timestamptz + n * interval '10 s', car, round((18 + 6 * random())::numeric, 1)
FROM generate_series(0, {DAYS} * 8640 - 1) AS n, generate_series(1, {CARS}) AS car
ORDER BY n, car;
"""
ONE_HOUR = "SELECT avg(degrees) FROM warmth WHERE at >= '2026-12-29 08:00' AND at < '2026-12-29 09:00'"


def one(line: Line, told: str, *values: object) -> float:
    """One question, and one number."""
    row = line.execute(told.encode(), values or None).fetchone()
    return float(str(row[0])) if row else math.nan


def lists(line: Line) -> None:
    """Two lists for the same column. One knows every row, and the other one only knows every heap."""
    rows, size = (
        one(line, "SELECT count(*) FROM warmth"),
        one(line, "SELECT pg_table_size('warmth')"),
    )
    print(f"{rows:,.0f} points, {size / rows:.0f} bytes for each of them")
    print(f"\n{'':22}{'size':>12}{'one hour':>12}{'pages':>10}")
    for name, told in (
        ("no list", "SELECT"),
        ("a tree (B-tree)", "CREATE INDEX moments ON warmth (at)"),
        ("a few words (BRIN)", "CREATE INDEX moments ON warmth USING brin (at)"),
    ):
        line.execute("DROP INDEX IF EXISTS moments")
        line.execute(told.encode())
        large = one(line, "SELECT pg_indexes_size('warmth')") / 1e3
        ms, pages = quickly(line, ONE_HOUR, times=5), ask(line, ONE_HOUR).looks
        print(f"{name:22}{large:>9,.0f} kB{ms:>9.0f} ms{pages:>10,}")


def forget(line: Line) -> None:
    """Whatever is older than six days may go. There are two ways to do this."""
    # The same points again. But every day has a table of its own, and together they look like one.
    line.execute("CREATE TABLE by_day (LIKE warmth) PARTITION BY RANGE (at)")
    for day in (date(2026, 12, 24) + timedelta(n) for n in range(DAYS)):
        line.execute(
            f"CREATE TABLE day_{day:%d} PARTITION OF by_day FOR VALUES FROM ('{day}') TO ('{day + timedelta(1)}')".encode()
        )
    line.execute("INSERT INTO by_day SELECT * FROM warmth")
    print(f"\n{'to forget one day':22}{'time':>12}{'log':>12}{'free again':>14}")
    for name, told in (
        ("DELETE", "DELETE FROM warmth WHERE at < '2026-12-25'"),
        ("DROP TABLE", "DROP TABLE day_24"),
    ):
        line.execute("CHECKPOINT")
        room = one(line, "SELECT pg_database_size('postgres')")
        log = line.execute("SELECT pg_current_wal_insert_lsn()").fetchone()
        begin = perf_counter()
        line.execute(told.encode())
        ms = (perf_counter() - begin) * 1e3
        wal = one(
            line,
            "SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(), %s)",
            *(log or ()),
        )
        free = room - one(line, "SELECT pg_database_size('postgres')")
        print(f"{name:22}{ms:>9.0f} ms{wal / 1e6:>9.1f} MB{free / 1e6:>11.0f} MB")


def waiting() -> list[list[float]]:
    """How many minutes did the guests wait yesterday, hour by hour? In the evening, there are many of them."""
    dice = random.Random(67)
    many = [40, 25, 15, 10, 10, 30, 90, 200, 260, 180, 120, 110]
    many += [130, 120, 110, 130, 180, 260, 300, 240, 180, 150, 120, 80]
    usual = [2.0] * 7 + [4.5, 5.5, 3.5] + [2.5] * 6 + [4.0, 7.0, 8.0, 5.0] + [3.0] * 4
    return [
        [dice.lognormvariate(math.log(minutes), 0.45) for _ in range(guests)]
        for guests, minutes in zip(many, usual)
    ]


def slowest(minutes: list[float], part: float = 0.95) -> float:
    """So long, 95 of 100 guests had to wait at most."""
    return sorted(minutes)[math.ceil(part * len(minutes)) - 1]


def buckets(hours: list[list[float]], wider: float = 1.1) -> float:
    """Each hour only counts how many waited for so long. Such numbers can be added up later."""
    all_day: Counter[int] = Counter()
    for hour in hours:
        all_day += Counter(math.ceil(math.log(one, wider)) for one in hour)
    left = math.ceil(0.95 * all_day.total())
    for bucket in sorted(all_day):
        left -= all_day[bucket]
        if left <= 0:
            return wider**bucket
    return math.inf


def summary() -> None:
    """We only keep one line for each hour. What does it still know about the day?"""
    hours = waiting()
    everybody = [one for hour in hours for one in hour]
    each = [slowest(hour) for hour in hours]
    longer = sum(one > sum(each) / 24 for one in everybody) / len(everybody)
    print(
        f"\n95 of 100 guests waited less than ... minutes ({len(everybody)} guests, one day)"
    )
    print(f"{'from all guests':44}{slowest(everybody):>6.1f}")
    print(
        f"{'the mean of the 24 hours':44}{sum(each) / 24:>6.1f}   {longer:.0%} waited longer"
    )
    print(f"{'the worst of the 24 hours':44}{max(each):>6.1f}")
    print(f"{'counted in steps of ten percent':44}{buckets(hours):>6.1f}")
    print("hour by hour:", *(f"{one:.1f}" for one in each))


if __name__ == "__main__":
    with house(max_wal_size="8GB") as here, here.line() as line:
        line.execute(POINTS.encode())
        line.execute("VACUUM ANALYZE warmth")
        lists(line)
        forget(line)
    summary()
