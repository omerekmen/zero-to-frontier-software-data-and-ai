"""FastAPI can ask its own handlers without a line. This needs milliseconds, and no port."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from office import Office

from house import build

ANA = {"authorization": "Bearer ana-17"}
NOTE = {"ring": "Costa", "floor": 3}


@pytest.fixture
def phone(tmp_path: Path) -> Iterator[TestClient]:
    (tmp_path / "accounts.txt").write_text("ana-17 1 2000\njoao-04 2 500\n")
    (tmp_path / "trips.txt").write_text("7 1\n8 2\n")
    (tmp_path / "day.log").write_text(
        'found 3 7 10 black umbrella\nfound 4 8 11 a "red" wallet\n'
    )
    with TestClient(build(Office(tmp_path, today=12, bank=0.01))) as client:
        yield client


def test_two_taps_are_one_wish(phone: TestClient, tmp_path: Path) -> None:
    taps = [phone.post("/things/3/bring", headers=ANA, json=NOTE) for _ in range(2)]
    assert [tap.status_code for tap in taps] == [201, 200]
    assert taps[0].json() == {"on its way": "black umbrella", "home": "7.20 euros"}
    assert (tmp_path / "day.log").read_text().endswith("bring 3 1 720 black umbrella\n")


@pytest.mark.parametrize(
    ("note", "status"),
    [({"floor": 3}, 422), ({"ring": " "}, 422), ({"ring": "C", "x": 1}, 422)],
)
def test_a_note_has_to_be_right(
    phone: TestClient, note: dict[str, object], status: int
) -> None:
    answer = phone.post("/things/3/bring", headers=ANA, json=note)
    assert (answer.status_code, answer.json()) == (
        status,
        {"error": "where shall we ring?"},
    )


def test_the_wallet_is_not_hers(phone: TestClient) -> None:
    assert (
        phone.put("/things/4/photo", headers=ANA, content=b"photo").status_code == 404
    )
    assert [thing["thing"] for thing in phone.get("/things", headers=ANA).json()] == [3]
