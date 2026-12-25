"""Two programs, two teams, and one table. Can one of them be delivered alone?"""

import sqlite3
from collections.abc import Iterator

REPORT = "SELECT sum(cents) FROM bills"
FROM_THE_DOOR = "SELECT sum(cents) FROM bills_for_others"


def first_billing(db: sqlite3.Connection) -> None:
    db.execute("CREATE TABLE bills (ride INTEGER PRIMARY KEY, cents INTEGER) STRICT")
    db.execute("INSERT INTO bills VALUES (1, 525), (2, 981)")


def second_billing(db: sqlite3.Connection) -> None:
    """From today on, there are other currencies, too. All tests of this team are green."""
    db.execute("ALTER TABLE bills RENAME COLUMN cents TO amount")
    db.execute("ALTER TABLE bills ADD COLUMN currency TEXT DEFAULT 'EUR'")
    [total] = db.execute("SELECT sum(amount) FROM bills").fetchone()
    assert total == 1506


def report(db: sqlite3.Connection, question: str) -> str:
    try:
        [cents] = db.execute(question).fetchone()
    except sqlite3.OperationalError as error:
        return f"{error}"
    return f"{cents / 100:.2f} EUR"


def week(question: str, *, door: bool) -> Iterator[str]:
    db = sqlite3.connect(":memory:", autocommit=True)
    first_billing(db)
    if door:
        db.execute("CREATE VIEW bills_for_others AS SELECT ride, cents FROM bills")
    yield f"Monday   the report says: {report(db, question)}"
    if door:  # the team that changes the table also keeps the promise of the door
        db.execute("DROP VIEW bills_for_others")
    second_billing(db)
    if door:
        db.execute(
            "CREATE VIEW bills_for_others AS"
            " SELECT ride, amount AS cents FROM bills WHERE currency = 'EUR'"
        )
    yield f"Tuesday  the report says: {report(db, question)}"
    db.close()


def main() -> None:
    print("both programs read the same table")
    for line in week(REPORT, door=False):
        print(f"  {line}")
    print("the table has a front door")
    for line in week(FROM_THE_DOOR, door=True):
        print(f"  {line}")


if __name__ == "__main__":
    main()
