"""What the door promises, and what the other programs of this chapter say about it."""

import json
import subprocess
import sys
from collections.abc import Iterator
from datetime import UTC, datetime
from http.client import HTTPConnection
from pathlib import Path
from typing import Any

import pytest

import contract
import graph
import lost
import old_phones
import oscar
import real
import regrets
import scroll
import versions
import wire
from compat import Guard, Json
from door.rides import Door
from door.web import Answer, Question

HERE = Path(__file__).parent
CASTLE = {"from": "station", "to": "castle"}


@pytest.fixture
def door() -> Door:
    return Door(":memory:", lambda: datetime(2026, 12, 18, 22, 52, tzinfo=UTC))


def order(door: Door, key: str, words: object = CASTLE) -> Answer:
    headers = {"Idempotency-Key": key} if key else {}
    body = json.dumps(words).encode()
    return door(Question("POST", "/rides", headers=headers, body=body))


def ask(door: Door, address: str, method: str = "GET", **asked: str) -> Answer:
    return door(Question(method, address, asked))


def cars(door: Door) -> int:
    return len(door.shelf.before(sys.maxsize, 1_000))


def test_a_car_please(door: Door) -> None:
    answer = order(door, "a")
    assert (answer.status, answer.headers) == (201, {"Location": "/rides/1"})
    assert answer.body == ask(door, "/rides/1").body
    assert answer.body["price"] == {"amount": 525, "currency": "EUR"}
    assert answer.body["asked_at"] == "2026-12-18T22:52:00Z"


def test_the_same_key_gives_the_same_answer(door: Door) -> None:
    assert order(door, "a") == order(door, "a")
    assert cars(door) == 1
    order(door, "b")
    assert cars(door) == 2


def test_a_key_belongs_to_one_question(door: Door) -> None:
    order(door, "a")
    answer = order(door, "a", {"from": "station", "to": "airport"})
    assert (answer.status, cars(door)) == (422, 1)
    assert answer.body["type"].endswith("/key-is-used")


def test_if_the_work_fails_the_key_is_still_free(
    door: Door, monkeypatch: pytest.MonkeyPatch
) -> None:
    def power_cut(*words: object) -> None:
        raise OSError("the light goes out")

    with monkeypatch.context() as night:
        night.setattr(door.shelf, "find", power_cut)  # the ride is already written
        with pytest.raises(OSError, match="light"):
            order(door, "a")
    assert cars(door) == 0
    assert (order(door, "a").status, cars(door)) == (201, 1)


@pytest.mark.parametrize(
    ("words", "status", "kind", "fields"),
    [
        ({"from": "castel", "to": "airprt"}, 422, "order-is-wrong", ["from", "to"]),
        ({"from": "station"}, 422, "order-is-wrong", ["to"]),
        ({"from": "airport", "to": "castle"}, 422, "order-is-wrong", ["to"]),
        ("a car", 400, "not-json", []),
    ],
)
def test_a_wrong_order(
    door: Door, words: object, status: int, kind: str, fields: list[str]
) -> None:
    answer = order(door, "a", words)
    assert (answer.status, answer.body["type"].split("/")[-1]) == (status, kind)
    assert [error["field"] for error in answer.body.get("errors", [])] == fields
    assert answer.headers["Content-Type"] == "application/problem+json"


def test_an_order_needs_a_key(door: Door) -> None:
    assert (order(door, "").status, cars(door)) == (400, 0)


def test_twice_cancelled_is_once_cancelled(door: Door) -> None:
    order(door, "a")
    once = ask(door, "/rides/1/cancellation", "PUT")
    assert once.body["state"] == "cancelled"
    assert ask(door, "/rides/1/cancellation", "PUT") == once


def test_a_ride_that_is_over_cannot_be_cancelled(door: Door) -> None:
    order(door, "a")
    door.shelf.move(1, "arrived")
    answer = ask(door, "/rides/1/cancellation", "PUT")
    assert (answer.status, answer.body["state"]) == (409, "arrived")


def test_nobody_misses_a_ride_while_new_ones_come(door: Door) -> None:
    for number in range(9):
        order(door, f"{number}")
    page = ask(door, "/rides", limit="3").body
    seen = [ride["number"] for ride in page["rides"]]
    while following := page["next"]:
        order(door, f"while reading {following}")
        mark = following.split("after=")[1]
        page = ask(door, "/rides", limit="3", after=mark).body
        seen += [ride["number"] for ride in page["rides"]]
    assert seen == [str(number) for number in range(9, 0, -1)]


@pytest.mark.parametrize(
    ("asked", "status"),
    [
        ({"limit": "many"}, 400),
        ({"limit": "0"}, 400),
        ({"after": "yesterday"}, 400),
        ({"limit": "5000"}, 200),
    ],
)
def test_strange_pages(door: Door, asked: dict[str, str], status: int) -> None:
    for number in range(101):
        order(door, f"{number}")
    answer = ask(door, "/rides", **asked)
    assert answer.status == status
    assert len(answer.body.get("rides", [])) <= 100


def test_not_like_this(door: Door) -> None:
    answer = ask(door, "/rides", "DELETE")
    assert (answer.status, answer.headers["Allow"]) == (405, "GET, POST")
    assert ask(door, "/taxis").status == ask(door, "/rides/x").status == 404


@pytest.fixture
def line(tmp_path: Path) -> Iterator[HTTPConnection]:
    command = [sys.executable, "-m", "door.rides", "0", str(tmp_path / "rides.db")]
    with subprocess.Popen(
        command, cwd=HERE, stdout=subprocess.PIPE, text=True
    ) as house:
        assert house.stdout
        yield HTTPConnection("127.0.0.1", int(house.stdout.readline()), timeout=5)
        house.kill()


def test_through_the_network(line: HTTPConnection) -> None:
    def post(key: str) -> tuple[int, Any]:
        line.request("POST", "/rides", json.dumps(CASTLE), {"idempotency-KEY": key})
        answer = line.getresponse()
        return answer.status, json.load(answer)

    assert post("a") == post("a")
    line.request("GET", "/rides/99")
    answer = line.getresponse()
    assert (answer.status, answer.headers["Content-Type"]) == (
        404,
        "application/problem+json",
    )
    assert json.load(answer)["type"].endswith("/no-such-ride")


def test_the_door_keeps_its_description() -> None:
    door = Door(":memory:")
    asked, found = contract.compare(door)
    assert (asked, found) == (25, [])


def test_somebody_notices_every_change() -> None:
    for row in old_phones.matrix().values():
        assert {word for word, _ in row.values()} != {"fine"}
    careful = [row["careful"][0] for row in old_phones.matrix().values()]
    assert careful.count("fine") == 9


def test_one_key_one_car() -> None:
    cars, surprised = lost.play(lost.again_with_key)
    assert (cars, surprised) == ({1: 1_000}, 0)
    cars, _ = lost.play(lost.again)
    assert cars[0] == 0
    assert cars[2] > 50


def test_a_bookmark_does_not_slip() -> None:
    import random

    dice = random.Random(1)
    assert {scroll.scroll(scroll.after, dice) for _ in range(20)} == {(0, 0)}
    assert (0, 0) not in {scroll.scroll(scroll.skip, dice) for _ in range(20)}


def api(schema: Json, *, answer: bool) -> Json:
    """The smallest door in the world, with this schema in the question or in the answer."""
    content = {"content": {"application/json": {"schema": schema}}}
    nothing: Json = {"content": {"application/json": {"schema": {"type": "string"}}}}
    operation = {
        "requestBody": nothing if answer else content,
        "responses": {"200": content if answer else nothing},
    }
    return {"paths": {"/x": {"post": operation}}, "components": {"schemas": {}}}


def fields(*must: str, **types: Json) -> Json:
    return {"type": "object", "required": list(must), "properties": types}


TEXT: Json = {"type": "string"}
MAYBE: Json = {"type": ["string", "null"]}
A: Json = {"type": "string", "enum": ["a"]}
AB: Json = {"type": "string", "enum": ["a", "b"]}


@pytest.mark.parametrize(
    ("old", "new", "in_question", "in_answer"),
    [
        (fields(), fields(), "", ""),
        (fields(), fields(a=TEXT), "+", "+"),
        (fields(), fields("a", a=TEXT), "!", "+"),
        (fields(a=TEXT), fields("a", a=TEXT), "!", ""),
        (fields("a", a=TEXT), fields(a=TEXT), "", "!"),
        (fields(a=TEXT), fields(), "!", "!"),
        (fields(a=TEXT), fields(a=MAYBE), "+", "!"),
        (fields(a=MAYBE), fields(a=TEXT), "!", ""),
        (fields(a=A), fields(a=AB), "+", "?"),
        (fields(a=AB), fields(a=A), "!", ""),
        (fields(a=TEXT), fields(a=A), "!", ""),
        (fields(a=TEXT), fields(a={"type": "integer"}), "!+", "!"),
        (
            fields(a={"type": "array", "items": A}),
            fields(a={"type": "array", "items": AB}),
            "+",
            "?",
        ),
        ({"anyOf": [TEXT]}, {"anyOf": [TEXT, {"type": "integer"}]}, "+", "?"),
    ],
)
def test_questions_may_grow_and_answers_may_shrink(
    old: Json, new: Json, in_question: str, in_answer: str
) -> None:
    for answer, marks in ((False, in_question), (True, in_answer)):
        notes = Guard(api(old, answer=answer), api(new, answer=answer)).look()
        assert sorted(note.mark for note in notes) == sorted(marks)


def test_the_guard_does_not_like_five_ideas_of_oscar() -> None:
    notes = Guard(contract.API, oscar.next_version(contract.API)).look()
    assert sorted(note.mark for note in notes) == sorted("++?!!!!!")
    assert not Guard(contract.API, contract.API).look()


def test_every_guest_gets_what_he_knows() -> None:
    old, middle, new = map(versions.answer, ("2020-01-01", "2027-08-31", "2030-01-01"))
    assert old == {"number": "17", "driver": {"name": "Ben"}, "cents": 525}
    assert middle.keys() == {"number", "price", "driver"}
    assert new == versions.NEWEST


def test_the_examples_of_protocol_buffers() -> None:
    """These two stand in the documentation of the format."""
    assert wire.write({1: 150}).hex() == "089601"
    assert wire.write({2: "testing"}).hex() == "120774657374696e67"
    assert wire.read(bytes.fromhex("089601120774657374696e67")) == {
        1: 150,
        2: b"testing",
    }


def test_one_question_to_the_database_is_enough() -> None:
    question = "{ rides(first: 10) { number driver { name } } }"
    results = []
    for plan, asked in ((graph.one_by_one, 11), (graph.collected, 2)):
        shelf = graph.Shelf()
        results.append(graph.answer(question, shelf, plan))
        assert shelf.asked == asked
    assert results[0] == results[1]
    assert results[0]["rides"][0] == {"number": 91, "driver": {"name": "Dana"}}


def test_too_much_for_one_question() -> None:
    inner = "rides(first: 100) { number }"
    for _ in range(2):
        inner = f"rides(first: 100) {{ driver {{ {inner} }} }}"
    with pytest.raises(ValueError, match="1,020,200 things"):
        graph.answer(f"{{ {inner} }}", graph.Shelf())


def test_the_tables_of_the_real_doors(capsys: pytest.CaptureFixture[str]) -> None:
    assert len(real.rows()) == 8
    regrets.main()
    assert capsys.readouterr().out.startswith("26 changes, and the guard has found 17")
