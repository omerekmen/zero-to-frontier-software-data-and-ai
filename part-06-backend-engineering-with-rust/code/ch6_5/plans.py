"""The question of the hotel, with better and better lists.

python3.15 plans.py            a table
python3.15 plans.py whole      and what PostgreSQL says about the last way
"""

import sys
from pathlib import Path

from asks import ask, quickly
from own import Line, house
from year import fill

QUESTION = (Path(__file__).parent / "hotel.sql").read_text().rstrip(";\n")
WAYS = [
    ("only the names of the tables", []),
    ("+ things by ride", ["CREATE INDEX things_ride ON things (ride)"]),
    ("+ rides by guest", ["CREATE INDEX rides_guest ON rides (guest)"]),
    (
        "+ rides by guest and ride",
        [
            "DROP INDEX rides_guest",
            "CREATE INDEX rides_guest_ride ON rides (guest, ride)",
        ],
    ),
]


def show(line: Line, name: str) -> None:
    """Different pages, looks and milliseconds, for the hotel and for Ana."""
    for who, badge in (("hotel", "hotel-harbour"), ("Ana", "ana-17")):
        node = ask(line, QUESTION, badge, cold=True)
        ms = quickly(line, QUESTION, badge)
        print(f"{name:<30} {who:<6} {node.pages:>6,} {node.looks:>7,} {ms:>8.2f}")
        name = ""


def explain(line: Line, question: str, *values: object) -> str:
    """What PostgreSQL itself says about the way."""
    told = line.execute(f"EXPLAIN (ANALYZE) {question}".encode(), values)
    return "\n".join(str(row[0]) for row in told)


def main(whole: bool) -> None:
    """The same question, four times."""
    with house() as server, server.line() as line:
        fill(line)
        walk = explain(line, "SELECT * FROM rides WHERE guest = %s", 1)
        print(f"{'':<37} {'pages':>6} {'looks':>7} {'ms':>8}")
        for name, statements in WAYS:
            for statement in statements:
                line.execute(statement.encode())
            line.execute("VACUUM ANALYZE")
            show(line, name)
        if whole:
            print("\nthe rides of Ana, without a list\n" + walk)
            print(
                "\nthe question of the hotel\n"
                + explain(line, QUESTION, "hotel-harbour")
            )


if __name__ == "__main__":
    main("whole" in sys.argv)
