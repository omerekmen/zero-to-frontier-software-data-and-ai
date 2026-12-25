"""Contract tests: do we say, and hear, what stands in the book of the others?"""

import json
from pathlib import Path
from typing import Any

import pytest
from helpers import toy_bank
from test_small import ToyBank

from service.bank import Bank
from service.desk import Desk
from service.shelf import Shelf
from service.web import answer

BOOKS = Path(__file__).parent.parent / "contract"


def read(book: str) -> Any:
    return json.loads((BOOKS / book).read_text())


def test_the_bank_hears_what_its_book_says() -> None:
    book = read("bank.json")
    heard: list[tuple[str, Any]] = []
    with toy_bank(heard) as address:
        Bank(address).charge("card of ana", 990)
    assert heard == [(book["path"], book["body"])]


@pytest.mark.parametrize("book", read("app.json"), ids=lambda book: book["example"])
def test_the_app_gets_what_its_book_says(book: Any, tmp_path: Path) -> None:
    shelf = Shelf(tmp_path / "rides.db")
    shelf.order("ana", "card of ana")
    status, words = answer(shelf, Desk(shelf, ToyBank()), book["path"], book["body"])
    assert status == book["status"]
    assert shape(words) == shape(book["answer"])


def shape(words: dict[str, Any]) -> dict[str, type]:
    """The names, and what kind of thing each of them is. The values may change."""
    return {name: type(value) for name, value in words.items()}
