"""A second net: PostgreSQL itself looks at every row (row level security).

    ... python rows.py

Somebody forgets one line in one question, and one hotel sees the things of all others. The rules in
our program cannot help then, because nobody has asked them. But the table can have a rule, too."""

import statistics
import time

import psycopg

from homes import own

RIDES = 1_000_000
FORGOTTEN = "SELECT count(*), count(DISTINCT guest) FROM rides"
HERS = "SELECT count(*), count(DISTINCT guest) FROM rides WHERE guest = 5"

TABLE = f"""
CREATE TABLE rides (ride integer PRIMARY KEY, guest integer NOT NULL, cents integer NOT NULL);
INSERT INTO rides SELECT n, n % 10000, 1000 + n % 4000 FROM generate_series(1, {RIDES}) AS n;
CREATE INDEX rides_guest ON rides (guest);
CREATE ROLE desk LOGIN;                        -- our program. It is not the owner of the table
GRANT SELECT, INSERT ON rides TO desk;
ANALYZE rides;
"""
RULE = """
ALTER TABLE rides ENABLE ROW LEVEL SECURITY;
CREATE POLICY only_hers ON rides USING (guest = current_setting('rides.guest')::integer);
"""


def says(line: own.Line, words: str) -> str:
    try:
        row = line.execute(words.encode()).fetchone()
        return f"{row[0]:,} rides of {row[1]:,} guests" if row else "nothing"
    except psycopg.Error as why:
        return f"no: {str(why).splitlines()[0]}"


def time_of(line: own.Line, words: str) -> float:
    times: list[float] = []
    for _ in range(300):
        start = time.perf_counter()
        line.execute(words.encode()).fetchone()
        times.append(time.perf_counter() - start)
    return 1e6 * float(statistics.median(times))


def main() -> None:
    with own.house() as here, here.line() as boss:
        boss.execute(TABLE.encode())
        desk = psycopg.connect(
            f"host={here.folder} dbname=postgres user=desk", autocommit=True
        )

        def tell(words: str, line: own.Line, question: str) -> None:
            print(f"{words:58}{says(line, question)}")

        tell("the right question", desk, HERS)
        tell("somebody forgets WHERE guest = 5", desk, FORGOTTEN)
        before = time_of(desk, HERS)

        print("\nNow the table has a rule of its own.")
        boss.execute(RULE.encode())
        tell("nobody has said for whom we ask", desk, FORGOTTEN)
        with desk.transaction():
            desk.execute("SET LOCAL rides.guest = 5")
            tell("for guest 5, and WHERE is forgotten", desk, FORGOTTEN)
            tell(
                "for guest 5, and somebody asks for guest 6",
                desk,
                HERS.replace("5", "6"),
            )
            tell(
                "he writes a ride for guest 6",
                desk,
                "INSERT INTO rides VALUES (0, 6, 1)",
            )
        tell("the next one on the same line", desk, FORGOTTEN)

        print("\nTwo holes in this net.")
        desk.execute("SET rides.guest = 5")  # without LOCAL
        tell("with SET instead of SET LOCAL, the next one on the line", desk, FORGOTTEN)
        tell("the owner of the table", boss, FORGOTTEN)

        after = time_of(desk, HERS)
        print(
            f"\nOne question for 100 rides: {before:.0f} µs before, {after:.0f} µs with the rule"
        )


if __name__ == "__main__":
    main()
