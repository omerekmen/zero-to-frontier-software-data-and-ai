"""Who tells a note that it is wrong? Everything that is new in this chapter, seen from the door."""

import json
import os
import socket
from collections.abc import Iterator
from time import perf_counter, sleep
from typing import Any

import psycopg
import pytest

import homes
from homes import House, Shelves, opened, own, shelves
from shelf import address
from test_houses import events

PAGE = "GET /v1/things?limit=100"
RING = {"ring": "Reception"}


@pytest.fixture(scope="module")
def new() -> Iterator[Shelves]:
    with shelves(shared_preload_libraries="pg_stat_statements") as here:
        yield here


def page(house: House, badge: str = homes.houses.HOTEL) -> list[str]:
    """What stands on the page of this guest?"""
    return [thing["what"] for thing in house.ask(PAGE, badge=badge).json()["things"]]


def soon(house: House, what: str) -> float:
    """How many milliseconds does it take until this stands on the page?"""
    begin = perf_counter()
    while what not in page(house):
        assert perf_counter() - begin < 1, f"{what} is not on the page"
    return (perf_counter() - begin) * 1e3


def test_nobody_asks_the_shelf_twice(new: Shelves) -> None:
    """An hour of the hotel. Its page asks every five seconds, and nothing changes."""
    shelf = new()
    with opened(shelf) as house, psycopg.connect(shelf, autocommit=True) as line:
        first = page(house)
        line.execute("CREATE EXTENSION pg_stat_statements")
        line.execute("SELECT pg_stat_statements_reset()")
        assert all(page(house) == first for _ in range(720))
        asked = line.execute(
            "SELECT query FROM pg_stat_statements WHERE query ~ 'guests|things'"
        ).fetchall()
        assert asked == []


def test_whoever_has_written_it_sees_it_at_once(new: Shelves) -> None:
    with opened(new()) as house:
        page(house)
        for n in range(50):
            house.find(21, f"hat {n}")
            while f"hat {n}" not in house.says():
                sleep(0.0002)
            assert f"hat {n}" in page(house)


def test_the_other_house_hears_the_bell(new: Shelves) -> None:
    shelf = new()
    with opened(shelf) as one, opened(shelf) as two:
        page(two)
        one.find(21, "pink umbrella")
        assert soon(two, "pink umbrella") < 200


def test_somebody_changes_the_table_by_hand(new: Shelves) -> None:
    """No house knows anything about it. But the table rings, no matter who changes it."""
    shelf = new()
    with opened(shelf) as house, psycopg.connect(shelf, autocommit=True) as line:
        before = page(house)
        line.execute("INSERT INTO things VALUES (99, 21, '2026-12-12', 'red kite')")
        soon(house, "red kite")
        line.execute("DELETE FROM things WHERE thing = 99")
        begin = perf_counter()
        while page(house) != before:
            assert perf_counter() - begin < 1


def test_a_badge_that_is_gone_opens_nothing(new: Shelves) -> None:
    shelf = new()
    with opened(shelf) as house, psycopg.connect(shelf, autocommit=True) as line:
        assert house.ask(PAGE).status == 200
        line.execute(
            "UPDATE guests SET badge = 'new-badge' WHERE badge = 'hotel-harbour'"
        )
        begin = perf_counter()
        while house.ask(PAGE).status == 200:
            assert perf_counter() - begin < 1
        assert house.ask(PAGE).status == 401
        assert house.ask(PAGE, badge="new-badge").status == 200


def test_the_line_of_the_bell_is_cut(new: Shelves) -> None:
    """Nobody listens any more, and then somebody finds a kite. The house may say that it does not
    know. But it may not say what it has known before."""
    shelf = new()
    name = shelf.partition("?")[0].rpartition("/")[2]
    with (
        opened(shelf) as house,
        psycopg.connect(shelf, autocommit=True) as line,
        psycopg.connect(shelf.replace(name, "postgres"), autocommit=True) as other,
    ):
        assert "red kite" not in page(house)
        other.execute(f"ALTER DATABASE {name} ALLOW_CONNECTIONS false".encode())
        line.execute("""
            SELECT pg_terminate_backend(pid) FROM pg_stat_activity
            WHERE datname = current_database() AND pid <> pg_backend_pid()
        """)
        line.execute("INSERT INTO things VALUES (99, 21, '2026-12-12', 'red kite')")
        for _ in range(20):
            assert house.ask(PAGE).status == 503
            sleep(0.01)
        other.execute(f"ALTER DATABASE {name} ALLOW_CONNECTIONS true".encode())
        begin = perf_counter()
        while house.ask(PAGE).status == 503:
            assert perf_counter() - begin < 2
        assert "red kite" in page(house)


def test_whoever_waits_for_news_misses_nothing(new: Shelves) -> None:
    """House one finds 300 hats, one after the other. Somebody waits for each of them at house two."""
    shelf = new()
    with (
        opened(shelf) as one,
        opened(shelf) as two,
        two.line("GET /v1/news") as news,
    ):
        heard = events(news)
        while next(heard)[1]["number"] != "14":
            pass  # these are the old ones
        for n in range(300):
            one.find(21, f"hat {n}")
            assert next(heard)[1]["what"] == f"hat {n}"


def wipe_the_board() -> None:
    """Now nothing stands there any more."""
    with socket.socket(socket.AF_UNIX) as line:
        line.connect(os.environ["BOARD"])
        line.sendall(b"FLUSHALL\r\n")
        assert line.recv(100) == b"+OK\r\n"


def town(house: House) -> dict[tuple[str, str], int]:
    """The page of the whole town. Nobody has to show a badge for it."""
    rows: list[dict[str, Any]] = json.loads(house.ask("GET /v1/shelf", badge="").letter)
    return {(row["district"], row["kind"]): row["count"] for row in rows}


def test_the_page_of_the_whole_town(new: Shelves) -> None:
    with opened(new()) as house:
        answer = house.ask("GET /v1/shelf", badge="")
        assert (answer.status, answer.kind) == (200, "application/json")
        assert sum(town(house).values()) > 0
        name, _, seconds = answer.fields["cache-control"].partition("=")
        assert name == "public, max-age"
        assert 0 <= int(seconds) <= 66


@pytest.mark.skipif("BOARD" not in os.environ, reason="needs a Redis")
def test_both_houses_show_the_same_town(new: Shelves) -> None:
    """The second house does not ask the shelf at all. The page stands on the board."""
    wipe_the_board()
    shelf = new()
    with opened(shelf) as one, opened(shelf) as two:
        first = town(one)
        with psycopg.connect(shelf) as line:
            line.execute("DELETE FROM deliveries")
            line.execute("DELETE FROM things")
        assert (
            town(one) == town(two) == first
        )  # both are a little old, and both the same
        wipe_the_board()
        assert town(one) == {}


@pytest.mark.skipif("BOARD" not in os.environ, reason="needs a Redis")
def test_the_shelf_falls_and_the_page_is_still_there() -> None:
    wipe_the_board()
    with own.house(max_connections=50) as server:
        with server.line() as line:
            homes.fill(line)
        with opened(address(server), 10) as house:
            before = town(house)
            server.fall()
            assert town(house) == before
            assert (
                house.ask(PAGE).status == 503
            )  # this one has to be right, or it is not there
            server.open()
            soon(house, "grey hat")
