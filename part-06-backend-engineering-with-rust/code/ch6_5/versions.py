"""Nobody writes over anything: where the versions of a row stand, and who keeps the old ones alive."""

import random

from asks import ask
from own import House, Line, house
from year import guests

ON_THE_PAGE = """
SELECT lp AS line, t_xmin AS born, t_xmax AS gone, t_ctid AS next
FROM heap_page_items(get_raw_page('guests', 0)) WHERE lp IN (9, 158, 159, 160)
"""


def show(line: Line, question: str) -> None:
    """The answer as a small table."""
    asked = line.execute(question.encode())
    assert asked.description is not None
    heads = [column.name for column in asked.description]
    rows = [["-" if cell is None else str(cell) for cell in row] for row in asked]
    widths = [max(map(len, column)) for column in zip(heads, *rows, strict=True)]
    for row in (heads, *rows):
        print(
            "   ",
            "  ".join(f"{cell:>{w}}" for cell, w in zip(row, widths, strict=True)),
        )


def number(line: Line, question: str) -> int:
    """One number."""
    row = line.execute(question.encode()).fetchone()
    assert row is not None
    return int(str(row[0]))


def fill(line: Line) -> None:
    """Only the guests, ten thousand of them."""
    line.execute("DROP TABLE IF EXISTS guests")
    line.execute(
        "CREATE TABLE guests (guest integer PRIMARY KEY, badge text UNIQUE, metres integer)"
    )
    with line.cursor().copy("COPY guests FROM STDIN") as copy:
        for row in guests(random.Random(65)):
            copy.write_row(row)
    line.execute("VACUUM ANALYZE guests")


def one_row(server: House) -> None:
    """The hotel moves, and moves again. Somebody has begun to read before."""
    where = "SELECT ctid, xmin, xmax, * FROM guests WHERE guest = 9"
    with server.line() as line, server.line() as reader:
        line.execute("CREATE EXTENSION pageinspect")
        fill(line)
        line.execute("DELETE FROM guests WHERE guest IN (100, 101, 102)")
        line.execute("VACUUM guests")  # makes a little room on the first page
        print("at the beginning")
        show(line, where)
        reader.execute("BEGIN ISOLATION LEVEL REPEATABLE READ")
        show_to_reader = reader.execute(where.encode()).fetchone()
        line.execute("UPDATE guests SET metres = 3100 WHERE guest = 9")
        line.execute("UPDATE guests SET metres = 3200 WHERE guest = 9")
        print("\nafter two changes, for everybody")
        show(line, where)
        print("for somebody who has begun before")
        show(reader, where)
        print("what really stands on the page")
        show(line, ON_THE_PAGE.replace("(9, 158, 159, 160)", "(9, 100, 101)"))
        assert show_to_reader is not None
        reader.execute("COMMIT")


def who_has_to_know(line: Line) -> None:
    """If a new version fits on the same page, and no list knows this column, no list has to know."""
    print("\n1,000 guests move, 20 times")
    for name, statement in (
        ("only the two lists for the names", ""),
        ("and every page has some room", "ALTER TABLE guests SET (fillfactor = 80)"),
        (
            "but there is a list by metres",
            "CREATE INDEX guests_metres ON guests (metres)",
        ),
    ):
        fill(line)
        if statement:
            line.execute(statement.encode())
            line.execute("REPACK guests")
        for _ in range(20):
            line.execute("UPDATE guests SET metres = metres + 1 WHERE guest % 10 = 0")
        line.execute("SELECT pg_stat_force_next_flush()")
        hot = "SELECT n_tup_hot_upd FROM pg_stat_user_tables WHERE relname = 'guests'"
        print(f"    {name:<34} {number(line, hot):>6,} of 20,000: no list has to know")


def old_reader(server: House) -> None:
    """All guests move, again and again, and after each time, somebody cleans up."""
    print("\nall 10,000 guests move, and VACUUM cleans up after each time")
    print(
        f"{'moves':>6} {'pages':>7} {'with an old reader':>19} {'looks for one guest':>20}"
    )
    pages: dict[bool, list[int]] = {}
    looks = []
    for reading in (False, True):
        with server.line() as line, server.line() as reader:
            fill(line)
            pages[reading] = []
            if reading:
                reader.execute("BEGIN ISOLATION LEVEL REPEATABLE READ")
                reader.execute("SELECT count(*) FROM guests")
            for moves in range(51):
                if moves:
                    line.execute("UPDATE guests SET metres = metres + 1")
                    line.execute("VACUUM guests")
                if moves % 10 == 0:
                    size = "SELECT pg_relation_size('guests') / 8192"
                    pages[reading].append(number(line, size))
                    looks.append(
                        ask(line, "SELECT * FROM guests WHERE guest = 9").looks
                    )
            if reading:
                reader.execute("COMMIT")
                line.execute("VACUUM guests")
                after = number(line, "SELECT pg_relation_size('guests') / 8192")
                free = "SELECT sum(avail) / 8192 FROM pg_freespace('guests')"
                line.execute("CREATE EXTENSION pg_freespacemap")
                empty = number(line, free)
                line.execute("REPACK guests")
                packed = number(line, "SELECT pg_relation_size('guests') / 8192")
    for at, (without, with_reader) in enumerate(zip(*pages.values(), strict=True)):
        print(f"{at * 10:>6} {without:>7} {with_reader:>19} {looks[6 + at]:>20}")
    print(f"the reader has gone, and VACUUM: {after} pages, {empty} of them are empty")
    print(f"REPACK: {packed} pages")


if __name__ == "__main__":
    with house(autovacuum="off") as server:
        one_row(server)
        with server.line() as one:
            who_has_to_know(one)
        old_reader(server)
