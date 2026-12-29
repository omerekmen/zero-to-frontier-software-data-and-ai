"""FastAPI can ask its own handlers without a line. The second door needs a port."""

import asyncio
from collections.abc import Iterator
from pathlib import Path

import grpc
import pytest
from door import Door
from fastapi.testclient import TestClient
from house import build
from office import Office, bookmark, number_of

from promise import lost_pb2 as say
from promise.lost_pb2_grpc import LostThingsStub

HOTEL = {"authorization": "Bearer hotel-harbour"}
ORDER = {"ring": "Reception", "floor": 0}


@pytest.fixture
def office(tmp_path: Path) -> Office:
    (tmp_path / "accounts.txt").write_text("hotel-harbour 9 3000\nana-17 1 2000\n")
    (tmp_path / "trips.txt").write_text("21 9\n7 1\n")
    (tmp_path / "day.log").write_text(
        "found 5 21 11 grey hat\nfound 6 7 11 blue scarf\n"
    )
    return Office(tmp_path, today=12, bank=0.01)


@pytest.fixture
def phone(office: Office) -> Iterator[TestClient]:
    with TestClient(build(office), headers=HOTEL) as client:
        yield client


def test_twice_is_the_same_as_once(phone: TestClient, tmp_path: Path) -> None:
    wishes = [phone.put("/v1/things/5/delivery", json=ORDER) for _ in range(2)]
    assert [wish.status_code for wish in wishes] == [201, 200]
    assert wishes[0].json() == wishes[1].json()
    assert (tmp_path / "day.log").read_text().endswith("bring 5 9 830 grey hat\n")


def test_everybody_sees_only_his_own_things(phone: TestClient) -> None:
    things = phone.get("/v1/things").json()["things"]
    assert [thing["number"] for thing in things] == ["5"]
    assert phone.get("/v1/things/6").status_code == 404


@pytest.mark.parametrize(
    ("floor", "code"), [("3", "not_whole"), (3.5, "not_whole"), (41, "too_high")]
)
def test_a_wrong_floor_has_a_name(phone: TestClient, floor: object, code: str) -> None:
    answer = phone.put("/v1/things/5/delivery", json={"ring": "Costa", "floor": floor})
    assert answer.status_code == 422
    assert [one["code"] for one in answer.json()["errors"]] == [code]


def test_both_doors_know_the_same_office(office: Office) -> None:
    async def ask() -> say.BringThingResponse:
        office.open()
        door = Door(office)
        port = await door.open()
        direct = [("grpc.enable_http_proxy", 0)]
        async with grpc.aio.insecure_channel(f"127.0.0.1:{port}", direct) as line:
            lost = LostThingsStub(line)  # type: ignore[no-untyped-call]
            wish = say.BringThingRequest(thing="5", ring="Reception", floor=0)
            answer: say.BringThingResponse = await lost.BringThing(
                wish, metadata=tuple(HOTEL.items())
            )
        await door.close()
        return answer

    answer = asyncio.run(ask())
    assert answer.first
    assert answer.delivery.HasField("floor")
    assert office.shelf[5].brought


def test_a_bookmark_comes_back() -> None:
    assert [number_of(bookmark(n)) for n in (0, 5, 4_000_000_000)] == [
        0,
        5,
        4_000_000_000,
    ]
