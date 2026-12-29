"""One list of questions for all houses, and in both languages. The answers are the same."""

import json
import os
import signal
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPResponse
from time import perf_counter, sleep
from typing import Any

import grpc
import pytest

from contract import look
from houses import STACKS, House, Json, opened
from phone import badge, phone, why
from promise import lost_pb2 as say

HOUSES = ["rust", *(one for one in STACKS if one in os.environ.get("HOUSES", ""))]
PROBLEMS = "https://rides.example/problems/"
PRICE = {"amount": 830, "currency": "EUR"}
HAT = {
    "number": "5",
    "kind": "clothes",
    "what": "grey hat",
    "found_on": "2026-12-11",
    "price": PRICE,
}
type No = grpc.RpcError


@pytest.fixture(params=HOUSES)
def house(request: pytest.FixtureRequest) -> Iterator[House]:
    """An open house. The bank needs 50 milliseconds."""
    with opened(request.param, bank=50) as here:
        yield here


def events(line: HTTPResponse) -> Iterator[tuple[str, Json]]:
    """The news, one after the other: its bookmark, and the thing.

    An event ends with an empty row, and before that, its rows may come in any order.
    """
    event: dict[str, str] = {}
    for row in line:
        text = row.decode().rstrip("\r\n")
        if not text and "data" in event:
            yield event["id"], json.loads(event["data"])
            event = {}
        name, _, value = text.partition(":")
        event[name] = value.removeprefix(" ")


def test_page_after_page(house: House) -> None:
    wish, seen, pages = "GET /v1/things?limit=4", [], []
    while wish:
        page = house.ask(wish).json()
        pages.append(len(page["things"]))
        seen += page["things"]
        wish = page["next"] and f"GET {page['next']}"
    assert pages == [4, 4, 2]
    assert [one["number"] for one in seen] == [str(n) for n in range(5, 15)]
    assert seen[0] == HAT
    clothes = house.ask("GET /v1/things?kind=clothes&limit=2").json()
    assert [one["what"] for one in clothes["things"]] == ["grey hat", "blue scarf"]
    rest = house.ask(f"GET {clothes['next']}").json()
    assert [one["what"] for one in rest["things"]] == ["left glove"]
    assert rest["next"] is None


def test_the_second_language_says_the_same(house: House) -> None:
    with phone(house) as lost:
        page = lost.ListThings(say.ListThingsRequest(limit=4), metadata=badge())
        assert (len(page.things), page.more) == (4, True)
        rest = say.ListThingsRequest(after=page.bookmark, kind=say.KIND_OTHER)
        page = lost.ListThings(rest, metadata=badge())
        assert [one.what for one in page.things] == ["teddy bear", "reading glasses"]
        hat = lost.GetThing(say.GetThingRequest(thing="5"), metadata=badge()).thing
    assert (hat.number, hat.kind, hat.what) == ("5", say.KIND_CLOTHES, "grey hat")
    assert (hat.found_on, hat.price.amount) == ("2026-12-11", 830)


def test_a_bookmark_is_good_for_both(house: House) -> None:
    news = house.ask("GET /v1/things?limit=8").json()["news"]
    mark = news.partition("after=")[2]
    with phone(house) as lost:
        page = lost.ListThings(say.ListThingsRequest(after=mark), metadata=badge())
    assert [one.number for one in page.things] == ["13", "14"]


def test_twice_is_the_same_as_once(house: House) -> None:
    def bring(_: int) -> tuple[int, Json]:
        answer = house.ask("PUT /v1/things/5/delivery", {"ring": "Reception"})
        return answer.status, answer.json()

    with ThreadPoolExecutor(5) as people:
        answers = sorted(people.map(bring, range(5)), key=lambda one: -one[0])
    coming: Json = {"thing": "5", "state": "on_its_way", "price": PRICE}
    coming |= {"ring": "Reception", "floor": None}
    assert answers == [(201, coming)] + 4 * [(200, coming)]
    assert house.ask("GET /v1/things/5/delivery").json() == coming
    assert (house.log.parent / "day.log").read_text().count("bring 5 9 830") == 1


@pytest.mark.parametrize("floor", [None, 0, -3])
def test_no_floor_is_not_the_ground_floor(house: House, floor: int | None) -> None:
    letter = {"ring": "Reception"} | ({} if floor is None else {"floor": floor})
    assert house.ask("PUT /v1/things/5/delivery", letter).json()["floor"] == floor
    with phone(house) as lost:
        ask = say.BringThingRequest(thing="6", ring="Reception", floor=floor)
        there = lost.BringThing(ask, metadata=badge()).delivery
    assert (there.floor if there.HasField("floor") else None) == floor


def test_a_slow_bank_holds_nobody_up(house: House) -> None:
    with opened(house.name, bank=1_500) as slow:
        begin = perf_counter()
        answer = slow.ask("PUT /v1/things/5/delivery", {"ring": "Reception"})
        assert (answer.status, answer.json()["state"]) == (202, "asked")
        assert 0.4 < perf_counter() - begin < 1.4  # before the bank has said anything
        sleep(1.3)
        answer = slow.ask("GET /v1/things/5/delivery")
        assert (answer.status, answer.json()["state"]) == (200, "on_its_way")


NO: list[tuple[str, str, Json | None, int, str, list[tuple[str, str]]]] = [
    ("nobody", "GET /v1/things/5", None, 401, "who-are-you", []),
    ("", "GET /v1/things/5", None, 401, "who-are-you", []),
    ("ana-17", "GET /v1/things/5", None, 404, "nothing-here", []),
    ("ana-17", "GET /v1/things/05", None, 404, "nothing-here", []),
    ("ana-17", "GET /v1/things/3/delivery", None, 404, "nothing-here", []),
    (
        "ana-17",
        "PUT /v1/things/3/delivery",
        {"ring": "", "floor": 41},
        422,
        "question-is-wrong",
        [("floor", "too_high"), ("ring", "too_short")],
    ),
    (
        "ana-17",
        "PUT /v1/things/3/delivery",
        {"floor": 3},
        422,
        "question-is-wrong",
        [("ring", "missing")],
    ),
    (
        "ana-17",
        "PUT /v1/things/3/delivery",
        {"ring": "Costa", "flor": 3},
        422,
        "question-is-wrong",
        [("flor", "unknown")],
    ),
    (
        "ana-17",
        "PUT /v1/things/3/delivery",
        {"ring": "Costa", "floor": "3"},
        422,
        "question-is-wrong",
        [("floor", "not_whole")],
    ),
    (
        "ana-17",
        "GET /v1/things?after=page-two",
        None,
        422,
        "question-is-wrong",
        [("after", "not_ours")],
    ),
]


@pytest.mark.parametrize(("who", "wish", "letter", "status", "word", "wrong"), NO)
def test_every_no_has_the_same_form(
    house: House,
    who: str,
    wish: str,
    letter: Json | None,
    status: int,
    word: str,
    wrong: list[tuple[str, str]],
) -> None:
    answer = house.ask(wish, letter, badge=who)
    problem = answer.json()
    assert (answer.status, answer.kind) == (status, "application/problem+json")
    assert (problem["type"], problem["status"]) == (PROBLEMS + word, status)
    assert sorted((one["field"], one["code"]) for one in problem["errors"]) == wrong


def test_the_second_language_has_the_same_words(house: House) -> None:
    def asked(ask: Callable[..., object], question: object, who: str) -> Any:
        with pytest.raises(grpc.RpcError) as no:
            ask(question, metadata=badge(who))
        return why(no.value)

    with phone(house) as lost:
        hat = say.GetThingRequest(thing="5")
        got = asked(lost.GetThing, hat, "nobody")
        assert got == ("UNAUTHENTICATED", "WHO_ARE_YOU", [])
        got = asked(lost.GetThing, hat, "ana-17")
        assert got == ("NOT_FOUND", "NOTHING_HERE", [])
        order = say.BringThingRequest(thing="3", ring="", floor=41)
        code, word, wrong = asked(lost.BringThing, order, "ana-17")
        assert (code, word) == ("INVALID_ARGUMENT", "QUESTION_IS_WRONG")
        assert sorted(wrong) == [("floor", "TOO_HIGH"), ("ring", "TOO_SHORT")]
        newer = say.ListThingsRequest(kind=77)  # type: ignore[arg-type]
        got = asked(lost.ListThings, newer, "ana-17")
        assert got[2] == [("kind", "NOT_ONE_OF")]


def test_first_the_old_news_and_then_the_new_ones(house: House) -> None:
    news = house.ask("GET /v1/things?limit=8").json()["news"]
    with house.line(f"GET {news}") as line, phone(house) as lost:
        assert line.headers["content-type"].startswith("text/event-stream")
        mark = news.partition("after=")[2]
        ask = say.WatchThingsRequest(after=mark)
        first, second = events(line), lost.WatchThings(ask, metadata=badge())
        heard = [next(first)[1]["number"], next(first)[1]["number"]]
        also = [next(second).thing.number, next(second).thing.number]
        assert heard == also == ["13", "14"]
        house.find(21, "pink umbrella")
        house.find(7, "pink hat")  # this one belongs to Ana
        house.find(22, "brown hat")
        for number in ("15", "17"):
            assert next(first)[1]["number"] == number
            assert next(second).thing.number == number


def test_whoever_has_lost_the_line_goes_on(house: House) -> None:
    with house.line("GET /v1/news") as line:
        mark, thing = next(events(line))
    assert thing == HAT
    with house.line("GET /v1/news", Last_Event_ID=mark) as line:
        assert next(events(line))[1]["number"] == "6"


def test_whoever_listens_hears_that_we_close(house: House) -> None:
    with house.line("GET /v1/news") as line, phone(house) as lost:
        first = events(line)
        second = lost.WatchThings(say.WatchThingsRequest(), metadata=badge())
        for _ in range(10):
            next(first)
            next(second)
        begin = perf_counter()
        house.process.send_signal(signal.SIGTERM)
        assert list(first) == []  # the letter ends, and it ends properly
        with pytest.raises(grpc.RpcError) as no:
            next(second)
        assert no.value.code() == grpc.StatusCode.UNAVAILABLE
        assert house.process.wait(10) in (0, 143)
        assert perf_counter() - begin < 4


def test_the_house_keeps_to_its_paper(house: House) -> None:
    report = look(house)
    assert report.asked > 90
    assert report.found == {}
