"""Selim says what he wants, and not how to get it. The database finds a way by itself."""

import sqlite3
from contextlib import closing

from paula import EVENING, Rides

QUESTION = """
SELECT IFNULL(SUM(price), 0) * 80 / 100 + IIF(COUNT(*) >= 5, 1000, 0)
FROM (SELECT IIF(kind = 'airport', 2000, 325 + 95 * km) AS price
      FROM rides
      WHERE ending = 'done')
"""


def store(rides: Rides) -> sqlite3.Connection:
    database = sqlite3.connect(":memory:")
    database.execute("CREATE TABLE rides (kind TEXT, km INTEGER, ending TEXT)")
    database.executemany("INSERT INTO rides VALUES (?, ?, ?)", rides)
    return database


def ask(database: sqlite3.Connection) -> int:
    cents: int = database.execute(QUESTION).fetchone()[0]
    return cents


def payout(rides: Rides) -> int:
    with closing(store(rides)) as database:
        return ask(database)


if __name__ == "__main__":
    print(f"{payout(EVENING) / 100:.2f} euros")
