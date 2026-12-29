"""Where were the cars? What it costs to write this down, and to read it again.

uv run --frozen trails.py                 in PostgreSQL
uv run --frozen trails.py cassandra       in Cassandra, with the questions of `trails.cql`
"""

import re
import sys
import tempfile
from time import sleep

from others import Box, box
from shelf import HERE, Line, ask, house

ROWS, MORE = 5_000_000, 100_000
TABLE = """
CREATE TABLE {name} (
    at bigint NOT NULL, speed double precision NOT NULL,
    car integer NOT NULL, east integer NOT NULL, north integer NOT NULL,
    PRIMARY KEY (car, at)
)
"""
SPOKEN = """
INSERT INTO {name}
SELECT 10 * (n / 1000), random() * 100, {car}, random() * 1e6, random() * 1e6
FROM generate_series({first}::bigint, {last}) AS n ON CONFLICT DO NOTHING
"""
TEN_MINUTES = "SELECT * FROM turns WHERE car = 7 AND at BETWEEN 20000 AND 20590"


def number(line: Line, told: str, *values: object) -> float:
    """One question, and one number."""
    row = line.execute(told.encode(), values).fetchone()
    return float(str(row[0])) if row else 0.0


def written(line: Line, name: str, car: str) -> tuple[float, float]:
    """Bytes in the log, and bytes in the pages, for each of the next rows. The table is large already."""
    line.execute(TABLE.format(name=name).encode())
    line.execute(SPOKEN.format(name=name, car=car, first=0, last=ROWS - 1).encode())
    line.execute(f"VACUUM ANALYZE {name}".encode())
    line.execute("CHECKPOINT")
    line.execute("SELECT pg_stat_reset_shared('io')")
    before = line.execute("SELECT pg_current_wal_insert_lsn()").fetchone()
    line.execute(
        SPOKEN.format(name=name, car=car, first=ROWS, last=ROWS + MORE - 1).encode()
    )
    log = number(
        line, "SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(), %s)", *(before or ())
    )
    line.execute("CHECKPOINT")
    sleep(1.5)  # the others tell only once a second what they have done
    pages = number(
        line, "SELECT sum(write_bytes) FROM pg_stat_io WHERE object = 'relation'"
    )
    return log / MORE, pages / MORE


def in_postgres() -> None:
    """Rows of 28 bytes: from a thousand cars in turns, or from any of a million phones."""
    with house(shared_buffers="512MB", max_wal_size="8GB") as here, here.line() as line:
        print(f"{'bytes for each new row of 28':32}{'log':>8}{'pages':>8}{'all':>8}")
        for told, name, car in (
            ("a thousand cars in turns", "turns", "n % 1000"),
            ("any of a million phones", "phones", "random() * 999999"),
        ):
            log, pages = written(line, name, car)
            print(f"{told:32}{log:>8,.0f}{pages:>8,.0f}{log + pages:>8,.0f}")
        print("\nten minutes of one car")
        line.execute("VACUUM turns")
        for told, more in (
            ("with the key", "SELECT"),
            (
                "with a list that has everything",
                "CREATE INDEX ON turns (car, at) INCLUDE (speed, east, north)",
            ),
        ):
            line.execute(more.encode())
            way = ask(line, TEN_MINUTES)
            size = number(line, "SELECT pg_total_relation_size('turns') / 1e6")
            print(
                f"{told:32}{way.found:>4.0f} rows{way.looks:>5} pages, and {size:.0f} MB in all"
            )


def queue(store: Box) -> None:
    """Work that is over after a second, and one piece that is not. How does one find it?"""
    store.ask(
        "CREATE TABLE rides.work (day date, n int, what text, PRIMARY KEY ((day), n));"
    )
    print(
        f"\n{'work that is over':>18}{'what Cassandra says to the question for the first piece':>60}"
    )
    for over in (1_000, 10_000, 100_100):
        with tempfile.NamedTemporaryFile("w", suffix=".csv") as paper:
            paper.writelines(f"2026-12-30,{n},bring it home\n" for n in range(over))
            paper.flush()
            store.docker("cp", paper.name, f"{store.id}:/tmp/work.csv")
        store.ask("COPY rides.work (day, n, what) FROM '/tmp/work.csv' WITH TTL = 1;")
        sleep(2)
        said = store.ask(
            """
            INSERT INTO rides.work (day, n, what) VALUES ('2026-12-30', 1000000, 'bring it home');
            TRACING ON;
            SELECT n, what FROM rides.work WHERE day = '2026-12-30' LIMIT 1;
            """,
            check=False,
        )
        found = re.search(
            r"Read \d+ live rows and \d+ tombstone cells|READ_TOO_MANY_TOMBSTONES", said
        )
        took = re.search(r"Request complete \|[^|]*\|[^|]*\| +(\d+)", said)
        ms = f", {int(took[1]) / 1_000:.0f} ms" if took else ""
        print(f"{over:>18,}{(found[0] if found else said) + ms:>60}")


def in_cassandra() -> None:
    """A real one. It says itself what it does not like."""
    with box("cassandra") as store:
        said = store.ask((HERE / "trails.cql").read_text(encoding="utf-8"), check=False)
        print(re.sub(r"<stdin>:\d+:", "", said).strip())
        queue(store)


if __name__ == "__main__":
    in_cassandra() if "cassandra" in sys.argv else in_postgres()
