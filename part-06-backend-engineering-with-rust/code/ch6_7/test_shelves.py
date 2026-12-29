"""What we have built by hand gives the same answers as programs that many people use."""

import sqlite3
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

import rings
from cards import light, punch
from clock import buckets, slowest, waiting
from notes import Card, cards, write
from shelf import HERE, Line, filled
from two_truths import all_orders, tell_both, tell_the_number


@pytest.fixture(scope="module")
def line() -> Iterator[Line]:
    with filled() as here:
        yield here


@pytest.fixture(scope="module")
def things(line: Line) -> list[Card]:
    return cards(line)


@pytest.fixture(scope="module")
def folder(things: list[Card], tmp_path_factory: pytest.TempPathFactory) -> Path:
    here = tmp_path_factory.mktemp("notes")
    write(here, things)
    return here


def by_hand(example: str, *words: str) -> list[str]:
    """Starts one of the programs in Rust, and gives back its lines."""
    told = ["cargo", "run", "-q", "--release", "--example", example, "--", *words]
    done = subprocess.run(
        told, cwd=HERE / "shelves", check=True, capture_output=True, text=True
    )
    return done.stdout.splitlines()


def test_sqlite_gives_the_same_points(things: list[Card], folder: Path) -> None:
    """BM25 by hand against the text search of SQLite, which is in every telephone."""
    with sqlite3.connect(":memory:") as other:
        other.execute("CREATE VIRTUAL TABLE notes USING fts5 (note)")
        rows = ((one.thing, one.note) for one in things)
        other.executemany("INSERT INTO notes (rowid, note) VALUES (?, ?)", rows)
        told = """
            SELECT rowid, -bm25(notes) FROM notes
            WHERE notes MATCH ? ORDER BY bm25(notes), rowid LIMIT 10
        """
        for words in (
            ["purse"],
            ["yellow", "purse", "dog"],
            ["the", "crimson", "novel", "birds"],
        ):
            right = other.execute(told, (" OR ".join(words),)).fetchall()
            ours = [row.split("\t") for row in by_hand("points", str(folder), *words)]
            assert [int(thing) for thing, _ in ours] == [thing for thing, _ in right]
            assert [float(points) for _, points in ours] == pytest.approx(
                [points for _, points in right], abs=1e-5
            )


def test_the_light_finds_what_a_reader_finds(things: list[Card]) -> None:
    """Whoever reads all notes finds the same ones. He only needs more time."""
    some = things[:2_000]
    holes = punch(some)
    for words in (["purse"], ["yellow", "purse"], ["dog", "wallet"]):
        read = [
            one
            for one in some
            if set(words) <= {word.strip(".,") for word in one.note.lower().split()}
        ]
        assert light(some, [holes[word] for word in words]) == read
        assert read


@pytest.mark.parametrize("steps", [1, 2, 3, 4])
def test_two_ways_to_the_same_neighbours(
    line: Line, tmp_path: Path, steps: int
) -> None:
    """PostgreSQL and our own shelf reach the same number of people."""
    pairs = rings.uses()
    file = tmp_path / "uses.txt"
    file.write_text(
        "".join(f"{guest}\t{what}\n" for guest, what in pairs), encoding="utf-8"
    )
    line.execute("DROP TABLE IF EXISTS uses")
    rings.shelf(line, pairs)
    ours = [row.split() for row in by_hand("ring", str(file)) if " steps" in row]
    people = [int(row[2]) for row in ours if int(row[0]) == steps]
    assert people == [
        rings.in_postgres(line, steps, not_by)[0] for not_by in ([""], [rings.HOTEL])
    ]


def test_two_orders_of_six_go_wrong_and_numbers_help() -> None:
    def wrong(way: object) -> int:
        return sum(truth.place != search.place for _, truth, search in all_orders(way))  # type: ignore[arg-type]

    assert (wrong(tell_both), wrong(tell_the_number)) == (2, 0)


def test_only_what_can_be_added_up_may_be_added_up() -> None:
    """The counted steps are at most ten percent away from the truth. The mean of the hours is not."""
    hours = waiting()
    truth = slowest([one for hour in hours for one in hour])
    assert truth <= buckets(hours) <= truth * 1.1
    assert sum(map(slowest, hours)) / 24 < truth * 0.7
