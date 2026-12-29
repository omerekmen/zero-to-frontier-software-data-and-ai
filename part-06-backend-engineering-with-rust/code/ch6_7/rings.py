"""Who hangs together with whom? Guests, and the phones, cards and doors that they use.

Fourteen names have asked for things that were not theirs. Nobody has the same name twice. But a phone
here and a card there are the same.

    uv run --frozen rings.py             the same question for PostgreSQL and for Neo4j
    uv run --frozen rings.py FILE        only writes down who uses what, for the program in Rust
"""

import random
import re
import sys
from itertools import batched
from pathlib import Path

from psycopg import errors

from others import Box, box
from shelf import Line, house, quickly

GUESTS, FIRST = 10_000, 4_711
RING = [FIRST, *range(9_001, 9_014)]  # these fourteen are one and the same person
HOTEL = "phone 9"  # everybody who sleeps at the harbour calls us with this one

SHELF = """
CREATE TABLE uses (guest integer NOT NULL, what text NOT NULL, PRIMARY KEY (guest, what));
CREATE INDEX uses_what ON uses (what, guest);
"""
# Everybody who can be reached, and in how many steps. One step: we use the same thing.
STEPS = """
WITH RECURSIVE ring (guest, step) AS (
    SELECT %s::integer, 0
    UNION
    SELECT other.guest, step + 1
    FROM ring
    JOIN uses AS mine ON mine.guest = ring.guest
    JOIN uses AS other ON other.what = mine.what AND other.guest <> ring.guest
    WHERE step < %s AND mine.what <> ALL (%s)
)
SELECT guest, min(step) FROM ring GROUP BY guest
"""
# The same without the word DISTINCT inside of UNION: whoever comes twice also walks on twice.
WALKS = STEPS.replace("    UNION\n", "    UNION ALL\n").replace(
    "SELECT guest, min(step) FROM ring GROUP BY guest", "SELECT count(*) FROM ring"
)
CYPHER = """
MATCH (:Guest {{number: {first}}})
      (()-[:USES]->(what)<-[:USES]-() WHERE NOT what.name IN {not_by}){{0,{steps}}}
      (other:Guest)
RETURN count(DISTINCT other) AS people;
"""


def uses() -> list[tuple[int, str]]:
    """Everybody has a phone, a card and a door. Families share some of them, and so does the ring."""
    dice = random.Random(67)
    has = {
        guest: {"phone": guest, "card": guest, "door": guest}
        for guest in range(1, GUESTS + 1)
    }
    for guest in range(10, 9_000, 6):  # two, three or four people behind one door
        for other in range(guest + 1, guest + dice.randrange(2, 5)):
            has[other]["door"] = guest
            if dice.random() < 0.3:
                has[other]["card"] = guest
    for n, other in enumerate(
        RING[1:], 1
    ):  # each new name takes something over from an older one
        kind = dice.choice(("phone", "card"))
        has[other][kind] = has[dice.choice(RING[:n])][kind]
    pairs = {
        (guest, f"{kind} {number}")
        for guest, things in has.items()
        for kind, number in things.items()
    }
    sleeps_there = [*dice.sample(range(10, 9_000), 400), RING[5]]
    return sorted(pairs | {(guest, HOTEL) for guest in sleeps_there})


def shelf(line: Line, pairs: list[tuple[int, str]]) -> None:
    """Carries everything into a table with two lists: what does he use, and who uses it?"""
    line.execute(SHELF)
    with line.cursor().copy("COPY uses FROM STDIN") as copy:
        for pair in pairs:
            copy.write_row(pair)
    line.execute("VACUUM ANALYZE")


def in_postgres(line: Line, steps: int, not_by: list[str]) -> tuple[int, float]:
    """How many people, and how many milliseconds?"""
    found = line.execute(STEPS, (FIRST, steps, not_by)).fetchall()
    return len(found), quickly(line, STEPS, FIRST, steps, not_by)


def walks(line: Line, steps: int, not_by: list[str]) -> str:
    """How many different walks are there? We wait ten seconds, and not any longer."""
    try:
        row = line.execute(WALKS, (FIRST, steps, not_by)).fetchone()
    except errors.QueryCanceled:
        return "after 10 s"
    return f"{row[0]:,}" if row else ""


def in_neo4j(graph: Box, steps: int, not_by: list[str]) -> tuple[int, float]:
    """The same from a database for graphs. Its own shell says how long it took."""
    told = CYPHER.format(first=FIRST, steps=steps, not_by=not_by)
    all_of_it = graph.ask(told * 11, "--format", "verbose")
    people = re.findall(r"^\| (\d+) +\|$", all_of_it, re.MULTILINE)
    times = re.findall(r"after (\d+) ms, .* after another (\d+) ms", all_of_it)
    ms = sorted(int(one) + int(other) for one, other in times)
    return int(people[0]), ms[len(ms) // 2]


def graph(here: Box, pairs: list[tuple[int, str]]) -> None:
    """Two kinds of places, and one kind of way between them."""
    here.ask("""
        CREATE CONSTRAINT FOR (g:Guest) REQUIRE g.number IS UNIQUE;
        CREATE CONSTRAINT FOR (w:What) REQUIRE w.name IS UNIQUE;
    """)
    for part in batched(pairs, 5_000):
        rows = ", ".join(f"[{guest}, '{what}']" for guest, what in part)
        here.ask(f"""
            UNWIND [{rows}] AS row
            MERGE (g:Guest {{number: row[0]}}) MERGE (w:What {{name: row[1]}})
            CREATE (g)-[:USES]->(w);
        """)


if __name__ == "__main__":
    pairs = uses()
    if len(sys.argv) > 1:
        rows = (f"{guest}\t{what}\n" for guest, what in pairs)
        Path(sys.argv[1]).write_text("".join(rows), encoding="utf-8")
        raise SystemExit
    with (
        house(statement_timeout="10s") as here,
        here.line() as line,
        box("neo4j") as other,
    ):
        shelf(line, pairs)
        graph(other, pairs)
        print(f"{len(pairs)} times, somebody uses something")
        for name, not_by in (
            ("through everything", [""]),
            ("not through the hotel", [HOTEL]),
        ):
            print(
                f"\n{name:24}{'people':>8}{'PostgreSQL':>14}{'Neo4j':>12}{'walks':>16}"
            )
            for steps in range(1, 8):
                people, ms = in_postgres(line, steps, not_by)
                same, others = in_neo4j(other, steps, not_by)
                assert people == same
                print(
                    f"{steps:>10} steps {people:>15}{ms:>11.2f} ms{others:>9.0f} ms{walks(line, steps, not_by):>16}"
                )
