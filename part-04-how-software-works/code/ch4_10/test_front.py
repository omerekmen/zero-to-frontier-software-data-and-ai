"""Tests of the reverse proxy. Run them with: pytest"""

import socket
import threading
from collections.abc import Iterator

import pytest
from client import Client, read_answer
from web import Answer, Request, Server, Stream, read_request

import front
from front import Address, Front


class House(Server):
    """A program behind the front. It writes down everything that it hears."""

    def __init__(self, name: str) -> None:
        super().__init__(self.answer)
        self.name, self.heard = name, list[Request]()
        self.start()

    def answer(self, request: Request) -> Answer:
        self.heard.append(request)
        cookies = [("Set-Cookie", "a=1"), ("Set-Cookie", "b=2"), ("Keep-Alive", "9")]
        return Answer(200, self.name.encode(), cookies)


class Trap:
    """Hears a question, and then hangs up, or says nothing at all."""

    def __init__(self, hang_up: bool) -> None:
        self.door = socket.create_server(("127.0.0.1", 0))
        self.address: Address = self.door.getsockname()
        self.heard, self.hang_up, self.lines = 0, hang_up, list[socket.socket]()
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self) -> None:
        while True:
            line, _ = self.door.accept()
            stream = Stream(line)
            stream.be_patient(1)
            read_request(stream)
            self.heard += 1
            if self.hang_up:
                line.close()
            self.lines.append(line)


def nobody() -> Address:
    """An address at which nobody opens."""
    with socket.create_server(("127.0.0.1", 0)) as door:
        address: Address = door.getsockname()
        return address


def open_front(houses: dict[str, list[Address]]) -> Front:
    front = Front(houses, ("127.0.0.1", 0))
    front.start()
    return front


@pytest.fixture
def houses() -> Iterator[list[House]]:
    yield [House("one"), House("two"), House("museum")]


@pytest.fixture
def rides(houses: list[House]) -> Client:
    one, two, museum = (house.address for house in houses)
    names = {"rides.example": [one, two], "museum.test": [museum]}
    return Client(open_front(names).address, "rides.example")


def test_every_name_leads_to_its_own_program(rides: Client) -> None:
    answers = [rides.ask("GET", "/").body for _ in range(4)]
    assert sorted(answers) == [b"one", b"one", b"two", b"two"]
    for name in ("museum.test", "MUSEUM.test:8000"):
        rides.host = name
        assert rides.ask("GET", "/").body == b"museum"
    rides.host = "cafe.example"
    assert rides.ask("GET", "/").status == 421


def test_a_visitor_cannot_choose_who_he_is(rides: Client, houses: list[House]) -> None:
    lies = {"X-Forwarded-For": "8.8.8.8", "X_Forwarded_For": "8.8.8.8"}
    lies |= {"X-Forwarded-Proto": "https", "Connection": "x-forwarded-for, host"}
    rides.ask("GET", "/", lies)
    [request] = houses[0].heard + houses[1].heard
    assert request.headers["x-forwarded-for"] == "127.0.0.1"
    assert "x_forwarded_for" not in request.headers
    assert request.headers["x-forwarded-proto"] == "http"
    assert request.headers["host"] == "rides.example"


def test_some_lines_are_only_for_the_next_one(
    rides: Client, houses: list[House]
) -> None:
    lines = {"Connection": "keep-alive, X-Secret", "X-Secret": "7", "Accept": "*/*"}
    reply = rides.ask("GET", "/", lines | {"TE": "trailers"})
    [request] = houses[0].heard + houses[1].heard
    assert set(request.headers) & {"x-secret", "te", "keep-alive"} == set()
    assert request.headers["accept"] == "*/*"
    assert request.headers["connection"] == "close"
    assert "keep-alive" not in reply.headers
    assert reply.headers["set-cookie"] == "a=1\nb=2"


def test_the_letter_behind_has_only_one_end(rides: Client, houses: list[House]) -> None:
    rides.host = "museum.test"
    question = (
        b"POST /rides?to=B HTTP/1.1\r\nHost: museum.test\r\nTransfer-Encoding: chunked"
        b"\r\n\r\n4\r\ncity\r\n3\r\n=Li\r\n0\r\n\r\n"
    )
    rides.connection.sendall(question)
    assert rides.ask("GET", "/second").body == b"museum"
    assert read_answer(rides.stream, "GET").body == b"museum"
    first, _ = houses[2].heard
    assert (first.path, first.query, first.body) == ("/rides", "to=B", b"city=Li")
    assert first.headers["content-length"] == "7"
    assert "transfer-encoding" not in first.headers


def test_only_harmless_questions_are_asked_twice() -> None:
    trap, house = Trap(hang_up=True), House("alive")
    names = {"rides.example": [trap.address, house.address]}
    visitor = Client(open_front(names).address, "rides.example")
    for method, statuses in (("GET", {200}), ("POST", {200, 502})):
        assert {visitor.ask(method, "/").status for _ in range(2)} == statuses
    assert trap.heard == 2  # once for each method
    assert len(house.heard) == 3


def test_closed_and_silent_houses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(front, "PATIENCE", 0.1)
    closed, silent, house = nobody(), Trap(hang_up=False), House("alive")
    names = {
        "a": [closed, house.address],
        "b": [closed],
        "c": [silent.address],
    }
    server = open_front(names)
    visitor = Client(server.address, "a")
    assert [visitor.ask("POST", "/").status for _ in range(4)] == [200] * 4
    assert list(server.rests) == [closed]
    for name, status in (("b", 502), ("c", 504)):
        visitor.host = name
        assert visitor.ask("GET", "/").status == status


def test_whoever_wants_only_the_headers_gets_no_body(rides: Client) -> None:
    reply = rides.ask("HEAD", "/")
    assert (reply.headers["content-length"], reply.body) == ("3", b"")
