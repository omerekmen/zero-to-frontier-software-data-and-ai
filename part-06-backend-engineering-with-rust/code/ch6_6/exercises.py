"""Checks the answers to some exercises.

uv run --frozen exercises.py
"""

from threading import Thread
from time import sleep

import psycopg

from shelf import HERE, address, house

STAIRS = HERE / "rides/crates/stairs"


def most_lines() -> None:
    """PostgreSQL has a hundred lines. How many of them are there for an ordinary program?"""
    with house(max_connections=100) as here:
        with here.line() as line:
            line.execute("CREATE ROLE ordinary LOGIN")
        way = address(here).replace("rides@", "ordinary@")
        lines: list[psycopg.Connection] = []
        try:
            while True:
                lines.append(psycopg.connect(way))
        except psycopg.OperationalError as no:
            print(
                f"{len(lines)} lines, and then: {str(no).rpartition('FATAL:')[2].strip()}"
            )
        for line in lines:
            line.close()


def far_away() -> None:
    """Fifty things on a page, a flight of two milliseconds, and a tenth of one for the work."""
    way, work, things = 2.0, 0.1, 50
    print(f"one after the other: {(1 + things) * (way + work):.1f} ms")
    print(f"one question:        {way + work + things * 0.01:.1f} ms")


def a_late_filler() -> None:
    """The filler has already read an old row. In this moment, Inês takes the delivery over.

    Once we fill as in the crate `stairs`, and once without the last line of its question.
    """
    source = (STAIRS / "src/lib.rs").read_text()
    piece = (
        source.partition('let piece = "')[2].partition('";')[0].replace("$1", "1000")
    )
    careful = "AND deliveries.carrier IS NULL"
    assert careful in piece
    for name, sql in {"with": piece, "without": piece.replace(careful, "")}.items():
        with house() as here, here.line() as rui, here.line() as ines:
            for step in ("1_names", "2_second_rail"):
                file = STAIRS / f"migrations/{step}.sql"
                rui.execute(file.read_bytes())
            rui.execute("INSERT INTO couriers VALUES ('Rui', '1'), ('Inês', '2')")
            rui.execute("INSERT INTO deliveries VALUES (1, 'Rui')")
            ines.execute("BEGIN")
            ines.execute("UPDATE deliveries SET courier = 'Inês', carrier = 2")
            filler = Thread(target=rui.execute, args=[sql.encode()])
            filler.start()
            sleep(0.3)  # he has read the row, and waits for her
            ines.execute("COMMIT")
            filler.join()
            row = ines.execute("SELECT courier, carrier FROM deliveries").fetchone()
        print(f"{name} the last line: {row}")


if __name__ == "__main__":
    far_away()
    most_lines()
    a_late_filler()
