"""What does a list cost? Whoever puts in a row has to write it into every list, too."""

from own import Line, house
from year import fill

LISTS = [
    "(ride)",
    "(guest)",
    "(day)",
    "(district)",
    "(guest, ride)",
    "(district, day, guest)",
]
NAMES = {
    "1, 2, 3, ...": ("bigint", "n"),
    "uuidv7(), new ones are the largest": ("uuid", "uuidv7()"),
    "uuidv4(), new ones are anywhere": ("uuid", "uuidv4()"),
}


def number(line: Line, question: str) -> float:
    """One number."""
    row = line.execute(question.encode()).fetchone()
    assert row is not None
    return float(str(row[0]))


def write(line: Line, statement: str) -> tuple[float, float]:
    """Seconds, and megabytes in the log of the database."""
    line.execute("CHECKPOINT")
    log = "SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(), '0/0')"
    clock = "SELECT extract(epoch FROM clock_timestamp())"
    before, start = number(line, log), number(line, clock)
    line.execute(statement.encode())
    return number(line, clock) - start, (number(line, log) - before) / 1e6


def many_lists(line: Line) -> None:
    """A hundred thousand new rides, with more and more lists."""
    fill(line)
    print("100,000 new rides, into a table with a million")
    print(
        f"{'lists':>5} {'seconds':>8} {'log, MB':>8} {'lists, MB':>10} {'table, MB':>10}"
    )
    line.execute(
        "CREATE TABLE new AS SELECT ride + 1000000 AS ride, guest, day + 365 AS day,"
        " district FROM rides WHERE ride % 10 = 0 ORDER BY ride"
    )
    line.execute("VACUUM ANALYZE new")
    for lists in (0, 1, 2, 4, 6):
        line.execute("CREATE TABLE copy AS SELECT * FROM rides")
        for columns in LISTS[:lists]:
            line.execute(f"CREATE INDEX ON copy {columns}".encode())
        seconds, log = write(line, "INSERT INTO copy SELECT * FROM new ORDER BY ride")
        sizes = [
            number(line, f"SELECT pg_{what}_size('copy')") / 1e6
            for what in ("indexes", "table")
        ]
        print(
            f"{lists:>5} {seconds:>8.2f} {log:>8.0f} {sizes[0]:>10.0f} {sizes[1]:>10.0f}"
        )
        line.execute("DROP TABLE copy")


def many_names(line: Line) -> None:
    """A million rows, and three ways to give them a name."""
    line.execute("CREATE EXTENSION pgstattuple")
    print("\na million new rows, and three kinds of names")
    print(f"{'name':<36} {'seconds':>8} {'log, MB':>8} {'list, MB':>9} {'full':>5}")
    for what, (kind, name) in NAMES.items():
        line.execute(
            f"CREATE TABLE named (name {kind} PRIMARY KEY, n integer)".encode()
        )
        seconds, log = 0.0, 0.0
        for part in range(10):
            rows = f"SELECT {name}, n FROM generate_series({part}00001, {part + 1}00000) AS n"
            more = write(line, f"INSERT INTO named {rows}")
            seconds, log = seconds + more[0], log + more[1]
        size = number(line, "SELECT pg_relation_size('named_pkey')") / 1e6
        full = number(line, "SELECT avg_leaf_density FROM pgstatindex('named_pkey')")
        print(f"{what:<36} {seconds:>8.2f} {log:>8.0f} {size:>9.0f} {full:>4.0f}%")
        line.execute("DROP TABLE named")


if __name__ == "__main__":
    with house(max_wal_size="8GB", autovacuum="off") as server, server.line() as one:
        many_lists(one)
        many_names(one)
