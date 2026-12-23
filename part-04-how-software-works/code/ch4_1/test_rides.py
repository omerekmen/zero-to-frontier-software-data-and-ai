"""Tests of the smallest Rides. Run them with: uv run pytest"""

import json
import threading
from collections.abc import Iterator
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

import rides


@pytest.fixture
def phone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[HTTPConnection]:
    """A phone that talks to a server with an empty database."""
    monkeypatch.setattr(rides, "FILE", tmp_path / "rides.db")
    rides.ask(rides.TABLE)
    server = ThreadingHTTPServer(("localhost", 0), rides.Door)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield HTTPConnection("localhost", server.server_port)
    server.shutdown()
    server.server_close()


def send(phone: HTTPConnection, method: str, path: str, order: Any = None) -> Any:
    phone.request(method, path, json.dumps(order) if order is not None else None)
    answer = phone.getresponse()
    return answer.status, json.loads(answer.read())


def test_the_server_computes_the_price(phone: HTTPConnection) -> None:
    order = {
        "city": "Lisbon",
        "km": 4.2,
        "cents": 1,
    }  # the phone tries to choose its price
    ride = {"ride": 1, "city": "Lisbon", "km": 4.2, "cents": 724}
    assert send(phone, "POST", "/rides", order) == (201, ride)


@pytest.mark.parametrize("km", [-50, 0, 100.1, "4.2", None, float("nan")])
def test_impossible_distances(phone: HTTPConnection, km: Any) -> None:
    status, _ = send(phone, "POST", "/rides", {"city": "Lisbon", "km": km})
    assert status == 422
    assert send(phone, "GET", "/rides")[1]["rides"] == []  # nothing was stored


def test_other_cities_and_orders(phone: HTTPConnection) -> None:
    orders: list[Any] = [{"city": "Paris", "km": 4.2}, {"km": 4.2}, [], "Lisbon"]
    for order in orders:
        assert send(phone, "POST", "/rides", order)[0] == 422


def test_the_list_shows_the_newest_five(phone: HTTPConnection) -> None:
    for km in range(1, 8):
        send(phone, "POST", "/rides", {"city": "Porto", "km": km})
    _, answer = send(phone, "GET", "/rides")
    assert [ride["km"] for ride in answer["rides"]] == [7, 6, 5, 4, 3]


def test_the_page_comes_from_the_same_server(phone: HTTPConnection) -> None:
    phone.request("GET", "/")
    assert b"<title>Rides</title>" in phone.getresponse().read()
    assert send(phone, "GET", "/favicon.ico")[0] == 404
