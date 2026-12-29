"""One folder for each thing: the marks as columns, as rows, and as documents.

An umbrella has a handle, a phone has a case, and a toy can sing. What does a table for all of them look like?

    uv run --frozen folders.py             in PostgreSQL
    uv run --frozen folders.py mongo       in MongoDB, with the questions of `folders.js`
"""

import json
import sys
from collections.abc import Sequence
from itertools import batched

from psycopg import errors

from notes import MARKS, Card, cards
from others import Box, box
from shelf import HERE, Line, ask, filled, quickly

NAMES = sorted({name for marks in MARKS.values() for name in marks})
COLUMNS = f"""
CREATE TABLE columns (
    thing integer PRIMARY KEY, kind text NOT NULL, colour text NOT NULL,
    {", ".join(f"{name} text" for name in NAMES)}
);
CREATE INDEX columns_phones ON columns (sticker, cover) WHERE kind = 'phone';
"""
ROWS = """
CREATE TABLE plain (thing integer PRIMARY KEY, kind text NOT NULL, colour text NOT NULL);
CREATE TABLE marks (thing integer REFERENCES plain, name text, value text NOT NULL, PRIMARY KEY (thing, name));
CREATE INDEX marks_name ON marks (name, value);
"""
FOLDERS = """
CREATE TABLE folders (thing integer PRIMARY KEY, folder jsonb NOT NULL);
CREATE INDEX folders_inside ON folders USING gin (folder jsonb_path_ops);
"""
PHONES = {
    "columns": """
        SELECT thing FROM columns WHERE kind = 'phone' AND cover = 'cork' AND sticker = 'cat'
    """,
    "rows": """
        SELECT thing FROM plain
        JOIN marks AS one USING (thing) JOIN marks AS other USING (thing)
        WHERE kind = 'phone' AND one.name = 'cover' AND one.value = 'cork'
        AND other.name = 'sticker' AND other.value = 'cat'
    """,
    "folders": """
        SELECT thing FROM folders
        WHERE folder @> '{"kind": "phone", "marks": {"cover": "cork", "sticker": "cat"}}'
    """,
}
ONE = {
    "columns": "SELECT * FROM columns WHERE thing = 33012",
    "rows": "SELECT * FROM plain LEFT JOIN marks USING (thing) WHERE thing = 33012",
    "folders": "SELECT * FROM folders WHERE thing = 33012",
}
TABLES = {"columns": ["columns"], "rows": ["plain", "marks"], "folders": ["folders"]}


def folder(card: Card) -> dict[str, object]:
    """Everything about a thing, in one piece."""
    return {"kind": card.kind, "colour": card.colour, "marks": card.marks}


def fill(line: Line, things: Sequence[Card]) -> None:
    """The same forty thousand things, three times."""
    line.execute((COLUMNS + ROWS + FOLDERS).encode())
    rows = {
        "columns": (
            (one.thing, one.kind, one.colour, *map(one.marks.get, NAMES))
            for one in things
        ),
        "plain": ((one.thing, one.kind, one.colour) for one in things),
        "marks": ((one.thing, *mark) for one in things for mark in one.marks.items()),
        "folders": ((one.thing, json.dumps(folder(one))) for one in things),
    }
    for table, all_of_them in rows.items():
        with line.cursor().copy(f"COPY {table} FROM STDIN".encode()) as copy:
            for row in all_of_them:
                copy.write_row(row)
    line.execute("VACUUM ANALYZE")


def three_ways(line: Line) -> None:
    """How large is it, and how much has to be read?"""
    print(f"{'':10}{'table':>10}{'lists':>10}{'some phones':>22}{'one thing':>22}")
    for name, tables in TABLES.items():
        size = [
            sum(
                int(str(row[0]))
                for table in tables
                if (row := line.execute(told, (table,)).fetchone())
            )
            for told in ("SELECT pg_table_size(%s)", "SELECT pg_indexes_size(%s)")
        ]
        found = [
            f"{ask(line, told).looks:>8} pages{quickly(line, told) * 1_000:>5.0f} µs"
            for told in (PHONES[name], ONE[name])
        ]
        print(
            f"{name:10}{size[0] / 1e6:>7.1f} MB{size[1] / 1e6:>7.1f} MB{found[0]:>22}{found[1]:>22}"
        )
    empty = line.execute(
        "SELECT pg_column_size(columns.*) FROM columns WHERE thing = 1"
    ).fetchone()
    print(
        f"The first thing has no mark at all. Its row with {len(NAMES)} empty columns: {empty[0] if empty else 0} bytes"
    )


def slip(line: Line) -> None:
    """Since December, the new app of the drivers says *case* instead of *cover*."""
    print()
    first = line.execute(
        "SELECT min(thing) FROM things WHERE day >= '2026-12-01'"
    ).fetchone()
    assert first is not None
    line.execute(
        """
        UPDATE folders
        SET folder = jsonb_set(folder #- '{marks,cover}', '{marks,case}', folder #> '{marks,cover}')
        WHERE thing >= %s AND folder -> 'marks' ? 'cover'
    """,
        first,
    )
    cork = """SELECT count(*) FROM folders WHERE folder @> '{"marks": {"cover": "cork"}}'"""
    print(
        "phones in a cork case, as folders:", (line.execute(cork).fetchone() or [0])[0]
    )
    right = """SELECT count(*) FROM columns WHERE cover = 'cork'"""
    print(
        "phones in a cork case, as columns:", (line.execute(right).fetchone() or [0])[0]
    )
    try:
        line.execute("UPDATE columns SET \"case\" = 'cork' WHERE thing = 33012")
    except errors.UndefinedColumn as no:
        print("the same slip in columns:", str(no).splitlines()[0])


def growing(line: Line, sentences: Sequence[str]) -> None:
    """Something is added to one folder, again and again. What goes to the disk each time?"""
    line.execute(
        "CREATE TABLE talk (thing integer, n integer, words text NOT NULL, PRIMARY KEY (thing, n))"
    )
    line.execute("INSERT INTO folders VALUES (0, '{\"talk\": []}')")
    more = """
        UPDATE folders SET folder = jsonb_insert(folder, '{talk,-1}', to_jsonb(%s::text), true)
        WHERE thing = 0
    """
    print(
        f"\nbytes for the disk, for each new sentence of about {len(sentences[0])} letters"
    )
    print(f"{'sentences':>10}{'in one folder':>16}{'as rows':>10}")
    for part in batched(enumerate(sentences), 500):
        costs = []
        for told, row in (
            (more, lambda n, words: (words,)),
            ("INSERT INTO talk VALUES (0, %s, %s)", lambda n, words: (n, words)),
        ):
            before = line.execute("SELECT pg_current_wal_insert_lsn()").fetchone()
            for n, words in part:
                line.execute(told.encode(), row(n, words))
            after = line.execute(
                "SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(), %s)", before
            ).fetchone()
            costs.append(float(str(after[0])) / len(part) if after else 0.0)
        print(f"{part[-1][0] + 1:>10}{costs[0]:>16,.0f}{costs[1]:>10.0f}")


def in_mongo(mongo: Box, things: Sequence[Card]) -> None:
    """The same things for a database that knows nothing but folders. `folders.js` asks the questions."""
    papers = "\n".join(json.dumps({"_id": one.thing, **folder(one)}) for one in things)
    told = [
        "exec",
        "-i",
        mongo.id,
        "mongoimport",
        "--quiet",
        "--db=rides",
        "--collection=things",
    ]
    mongo.docker(*told, told=papers)
    questions = (HERE / "folders.js").read_text(encoding="utf-8")
    print(mongo.ask(questions, "rides", "--file", "/dev/stdin"), end="")


if __name__ == "__main__":
    with filled() as line:
        things = cards(line)
        if "mongo" in sys.argv:
            with box("mongo") as here:
                in_mongo(here, things)
        else:
            fill(line, things)
            three_ways(line)
            slip(line)
            growing(line, [one.note for one in things[:2_000]])
