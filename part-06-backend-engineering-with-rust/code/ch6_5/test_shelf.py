"""What the new shelf promises, and what the other programs of this chapter say about it."""

import random
import subprocess
import sys
from collections.abc import Iterator
from itertools import count
from pathlib import Path

import psycopg
import pytest

import algebra
import crash
import gap
import promise
from algebra import Table, join, minus, only, table, where
from asks import ask
from clara import EVERYTHING, LIST, RULES, closure, keys, names, split, together
from own import House, Line, house

HERE = Path(__file__).parent


@pytest.fixture(scope="module")
def server() -> Iterator[House]:
    """One database for all tests."""
    with house(autovacuum="off") as opened:
        yield opened


@pytest.fixture
def line(server: House) -> Iterator[Line]:
    """A line, and the five tables of the shelf with a few rows. Nothing of it stays."""
    with server.line() as opened:
        opened.execute("BEGIN")
        opened.execute((HERE / "shelf.sql").read_bytes())
        opened.execute(
            "INSERT INTO guests VALUES (1, 'ana-17', 2000), (9, 'hotel-harbour', 3000)"
        )
        opened.execute("INSERT INTO rides VALUES (7, 1, '2026-12-01', 'Harbour')")
        opened.execute(
            "INSERT INTO things VALUES (3, 7, '2026-12-01', 'black umbrella')"
        )
        yield opened
        opened.execute("ROLLBACK")


DELIVERY = "INSERT INTO deliveries VALUES (%s, '2026-12-02', 'Costa', %s, 720)"


def test_a_thing_goes_home_only_once(line: Line) -> None:
    line.execute(DELIVERY, [3, 3])
    with pytest.raises(psycopg.errors.UniqueViolation):
        line.execute(DELIVERY, [3, 3])


def test_nobody_can_bring_what_was_never_found(line: Line) -> None:
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        line.execute(DELIVERY, [4, 3])


def test_he_may_say_nothing_about_the_floor(line: Line) -> None:
    line.execute(DELIVERY, [3, None])
    assert line.execute("SELECT floor FROM deliveries").fetchall() == [(None,)]


@pytest.mark.parametrize(
    "wrong",
    [
        "INSERT INTO guests VALUES (10, 'ana-17', 5)",
        "INSERT INTO guests VALUES (10, 'new', -5)",
        "INSERT INTO things VALUES (4, 7, '2026-12-01', '')",
        "DELETE FROM guests WHERE guest = 1",
    ],
)
def test_the_tables_know_their_rules(line: Line, wrong: str) -> None:
    with pytest.raises(psycopg.errors.IntegrityError):
        line.execute(wrong.encode())


def test_the_question_of_the_hotel(line: Line) -> None:
    question = (HERE / "hotel.sql").read_bytes().rstrip(b";\n")
    assert [row[2:] for row in line.execute(question, ["ana-17"])] == [
        ("black umbrella", True)
    ]
    assert line.execute(question, ["hotel-harbour"]).fetchall() == []
    assert ask(line, question.decode(), "ana-17").found == 1


def test_who_knows_the_thing_knows_everything() -> None:
    assert closure(names("thing"), RULES) == EVERYTHING
    assert closure(names("ride"), RULES) == names("ride guest metres")
    assert keys(EVERYTHING, RULES) == [names("thing")]


def test_nothing_gets_lost_and_nothing_is_invented() -> None:
    tables = split(EVERYTHING, RULES)
    assert len(tables) == 4
    assert sorted(map(str, map(sorted, map(dict.items, together(tables))))) == sorted(
        str(sorted(row.items())) for row in LIST
    )


def dice_table(dice: random.Random, *columns: str) -> Table:
    """A few rows with small numbers."""
    return table(*({name: dice.randrange(3) for name in columns} for _ in range(6)))


def test_the_laws_of_the_algebra() -> None:
    dice = random.Random(65)
    for _ in range(300):
        one, two = dice_table(dice, "a", "b"), dice_table(dice, "b", "c")
        three = dice_table(dice, "c", "d")
        assert join(one, two) == join(two, one)
        assert join(join(one, two), three) == join(one, join(two, three))
        late = where(join(one, two), lambda row: row["a"] == 1)
        assert late == join(where(one, lambda row: row["a"] == 1), two)


def test_one_law_that_is_none() -> None:
    dice = random.Random(65)
    tables = [
        (dice_table(dice, "a", "b"), dice_table(dice, "a", "b")) for _ in range(300)
    ]
    assert any(
        only(minus(x, y), "a") != minus(only(x, "a"), only(y, "a")) for x, y in tables
    )


def test_both_ways_give_the_same_things(capsys: pytest.CaptureFixture[str]) -> None:
    algebra.main()
    assert "the same answer: True" in capsys.readouterr().out


def test_after_a_fall_everything_is_there_that_was_told() -> None:
    told: list[int] = []
    with house() as falling:
        with falling.line() as line:
            line.execute(crash.TABLES)
        crash.fall(falling, count(1), told, 0.2)
        with falling.line() as line:
            stored = {row[0] for row in line.execute("SELECT thing FROM deliveries")}
            bags = line.execute("SELECT sum(things) FROM bags").fetchone()
    assert told
    assert set(told) <= stored
    assert bags == (len(stored),)


@pytest.mark.parametrize("name", list(promise.WAYS)[2:])
def test_only_one_of_two_servers_may_say_yes(server: House, name: str) -> None:
    level, way = promise.WAYS[name]
    with server.line() as one, server.line() as other:
        one.execute("DROP TABLE IF EXISTS things, notes, promises CASCADE")
        for statement in promise.TABLES.strip().split(";\n")[:4]:
            one.execute(statement.encode())
        yes = []
        for number, line in enumerate((one, other)):
            with line.transaction():
                line.execute(f"SET TRANSACTION ISOLATION LEVEL {level}".encode())
                yes.append(way(line, 1, number))
        assert yes == [True, False]
        one.execute("DROP TABLE things, notes, promises")


def test_whoever_is_older_and_still_writing_holds_back_the_news(server: House) -> None:
    write = "INSERT INTO news (what) VALUES (%s)"
    with server.line() as rui, server.line() as ines, server.line() as nuno:
        nuno.execute(gap.TABLE)
        rui.execute("BEGIN")
        rui.execute(write, ["a scarf"])
        ines.execute(write, ["a glove"])
        assert [row[0] for row in nuno.execute(gap.BY_NUMBER, [0])] == [2]
        assert nuno.execute(gap.BY_WRITER, ["0", 0]).fetchall() == []
        rui.execute("COMMIT")
        assert [row[0] for row in nuno.execute(gap.BY_WRITER, ["0", 0])] == [1, 2]
        nuno.execute("DROP TABLE news")


def test_the_small_database_and_the_large_one_say_the_same() -> None:
    small = [
        "cargo",
        "run",
        "-q",
        "--release",
        "--example",
        "orders",
        "../orders.txt",
        "every",
    ]
    large = [sys.executable, "all_orders.py", "every"]
    ours = subprocess.run(
        small, cwd=HERE / "small", capture_output=True, text=True, check=True
    )
    theirs = subprocess.run(large, cwd=HERE, capture_output=True, text=True, check=True)

    def orders(text: str, serial: bool) -> list[str]:
        kinds = ("Serializable",) if serial else ("ReadCommitted ", "RepeatableRead ")
        return [line for line in text.splitlines() if line.startswith(kinds)]

    assert orders(ours.stdout, serial=False) == orders(theirs.stdout, serial=False)
    assert len(orders(ours.stdout, serial=False)) == 1_332
    for text in (ours.stdout, theirs.stdout):
        assert not any("WRONG" in line for line in orders(text, serial=True))
