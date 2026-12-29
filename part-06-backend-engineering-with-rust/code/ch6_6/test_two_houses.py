"""Two houses and one shelf. Whatever happens in one of them, the other one has to know."""

import subprocess
from collections import Counter
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter, sleep

import grpc
import psycopg
import pytest

from homes import Shelves, fill, houses, opened, own, shelves
from phone import badge, phone, why
from promise import lost_pb2 as say
from shelf import HERE, address
from test_houses import events

RING = {"ring": "Reception"}


@pytest.fixture(scope="module")
def new() -> Iterator[Shelves]:
    with shelves() as here:
        yield here


def test_a_hundred_taps_and_one_courier(new: Shelves) -> None:
    shelf = new()
    with opened(shelf, 50) as one, opened(shelf, 50) as two:

        def tap(n: int) -> tuple[int, str]:
            answer = (one, two)[n % 2].ask("PUT /v1/things/5/delivery", RING)
            return answer.status, answer.json()["state"]

        with ThreadPoolExecutor(100) as people:
            answers = Counter(people.map(tap, range(100)))
        assert answers == {(201, "on_its_way"): 1, (200, "on_its_way"): 99}


def test_everybody_hears_everything(new: Shelves) -> None:
    shelf = new()
    with opened(shelf) as one, opened(shelf) as two:
        news = one.ask("GET /v1/things?limit=8").json()["news"]
        with one.line(f"GET {news}") as here, two.line(f"GET {news}") as there:
            first, second = events(here), events(there)
            assert [next(first)[1]["number"], next(first)[1]["number"]] == ["13", "14"]
            assert [next(second)[1]["number"], next(second)[1]["number"]] == [
                "13",
                "14",
            ]
            one.find(21, "pink umbrella")
            two.find(22, "brown hat")
            heard = {next(first)[1]["what"], next(first)[1]["what"]}
            also = {next(second)[1]["what"], next(second)[1]["what"]}
            assert heard == also == {"pink umbrella", "brown hat"}


def test_the_bell_rings_in_the_other_house(new: Shelves) -> None:
    """House one asks the bank for 300 milliseconds. Whoever asks at house two waits for it, too."""
    shelf = new()
    with (
        opened(shelf, 300) as one,
        opened(shelf, 300) as two,
        ThreadPoolExecutor() as people,
    ):
        first = people.submit(one.ask, "PUT /v1/things/6/delivery", RING)
        sleep(0.1)
        begin = perf_counter()
        second = two.ask("PUT /v1/things/6/delivery", RING)
        waited = perf_counter() - begin
        assert (first.result().status, second.status) == (201, 200)
        assert second.json()["state"] == "on_its_way"
        assert 0.1 < waited < 0.45


def test_one_house_closes_and_nobody_notices(new: Shelves) -> None:
    shelf = new()
    with opened(shelf) as two:
        with opened(shelf) as one:
            assert one.ask("PUT /v1/things/7/delivery", RING).status == 201
        there = two.ask("GET /v1/things/7/delivery")
        assert (there.status, there.json()["state"]) == (200, "on_its_way")


def test_four_houses_open_at_once(new: Shelves) -> None:
    """All of them want to change the tables. One does it, and the others wait."""
    shelf = new()

    def look(_: int) -> int:
        with opened(shelf) as house:
            return house.ask("GET /v1/things/5").status

    with ThreadPoolExecutor(4) as people:
        assert list(people.map(look, range(4))) == [200] * 4
    with psycopg.connect(shelf) as line:
        done = line.execute(
            "SELECT version, description, success FROM _sqlx_migrations"
        )
        assert sorted(done) == [(1, "shelf", True), (2, "numbers", True)]


def test_a_change_of_the_tables_lets_everybody_pass(new: Shelves) -> None:
    """Somebody holds a table for a second. The change gives up, comes again, and is done at last."""
    shelf = new()
    program = str(houses.build(HERE / "rides") / "house")
    with (
        psycopg.connect(shelf) as marta,
        psycopg.connect(shelf, autocommit=True) as line,
    ):
        marta.execute("LOCK TABLE things")
        with subprocess.Popen([program, "tables", shelf]) as change:
            sleep(0.6)
            waiting = "SELECT count(*) FROM pg_locks WHERE NOT granted"
            seen = {line.execute(waiting).fetchone() for _ in range(300)}
            assert seen == {(0,), (1,)}  # sometimes it waits, and sometimes it does not
            assert change.poll() is None
            marta.commit()
            assert change.wait(5) == 0
        done = line.execute("SELECT last FROM numbers").fetchone()
        assert done == (14,)


def test_the_shelf_falls_and_stands_again() -> None:
    """Nobody at the door goes away without an answer, and nobody has to open the house again."""
    with own.house(max_connections=50) as server:
        with server.line() as line:
            fill(line)
        with opened(address(server), 10) as house, phone(house) as lost:
            hat = say.GetThingRequest(thing="5")
            assert house.ask("GET /v1/things/5").status == 200
            server.fall()
            no = house.ask("GET /v1/things/5")
            assert (no.status, no.kind) == (503, "application/problem+json")
            assert no.json()["type"] == "https://rides.example/problems/not-now"
            with pytest.raises(grpc.RpcError) as also:
                lost.GetThing(hat, metadata=badge())
            assert why(also.value)[0] == "UNAVAILABLE"
            server.open()
            assert house.ask("GET /v1/things/5").status == 200
            assert lost.GetThing(hat, metadata=badge()).thing.what == "grey hat"
            assert house.ask("PUT /v1/things/5/delivery", RING).status == 201
            assert house.process.poll() is None
