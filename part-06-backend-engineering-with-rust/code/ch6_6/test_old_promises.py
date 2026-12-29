"""The shelf has moved, and nobody at the door may notice it.

These are the tests of chapter 6.4. We only open another house for them.
"""

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import AbstractContextManager

import psycopg
import pytest

import homes
import test_houses
from homes import House, Shelves
from test_houses import *
from test_houses import PRICE


@pytest.fixture(scope="module")
def new() -> Iterator[Shelves]:
    with homes.shelves() as here:
        yield here


@pytest.fixture  # type: ignore[no-redef]
def house(new: Shelves, monkeypatch: pytest.MonkeyPatch) -> Iterator[House]:
    """An open house. The bank needs 50 milliseconds."""

    def another(_: str, bank: int) -> AbstractContextManager[House]:
        return homes.opened(new(), bank)

    monkeypatch.setattr(test_houses, "opened", another)
    with homes.opened(new(), bank=50) as here:
        yield here


def test_twice_is_the_same_as_once(new: Shelves) -> None:  # type: ignore[no-redef]
    """The old test counts the lines in a file. The new one looks into the table."""
    shelf = new()
    with homes.opened(shelf, bank=50) as house:

        def bring(_: int) -> tuple[int, object]:
            answer = house.ask("PUT /v1/things/5/delivery", {"ring": "Reception"})
            return answer.status, answer.json()

        with ThreadPoolExecutor(5) as people:
            answers = sorted(people.map(bring, range(5)), key=lambda one: -one[0])
    coming: dict[str, object] = {"thing": "5", "state": "on_its_way", "price": PRICE}
    coming |= {"ring": "Reception", "floor": None}
    assert answers == [(201, coming)] + 4 * [(200, coming)]
    with psycopg.connect(shelf) as line:
        row = line.execute("SELECT thing, cents, courier FROM deliveries").fetchall()
    assert row == [(5, 830, "Rui")]
