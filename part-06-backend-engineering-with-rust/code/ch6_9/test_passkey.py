"""Our house by hand has to say the same as the standard."""

import json
import time
from pathlib import Path
from typing import Any

import pytest

from mistakes import LETTERS, try_it
from passkey import PATIENCE, House, Letter, No, Slip, text, value
from pocket import Browser, Phone, packed

EXAMPLES = json.loads((Path(__file__).parent / "w3c.json").read_text())["examples"]


class Patient(House):
    """In the examples of the standard, nobody has shown a finger. This is allowed there."""

    def looks(self, kind: str, letter: Letter, slip: Slip) -> dict[str, bool]:
        return super().looks(kind, letter, slip) | {"the finger": True}


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda example: example["example"])
def test_the_examples_of_the_standard(example: dict[str, Any]) -> None:
    new, old = (
        {k: bytes.fromhex(v) for k, v in example[k].items()} for k in ("new", "old")
    )
    house = Patient("example.org", "https://example.org")
    for question in (new["challenge"], old["challenge"]):
        house.questions[text(question)] = time.monotonic() + PATIENCE
    box, rest = value(new["attestationObject"])
    assert rest == b""
    slip = box["authData"]
    name = slip[55 : 55 + int.from_bytes(slip[53:55])]
    letter = Letter(name, new["clientDataJSON"], slip, b"")
    if json.loads(letter.browser).get("crossOrigin"):  # a page inside of another page
        with pytest.raises(No, match="the door"):
            house.welcome("somebody", letter)
        return
    house.welcome("somebody", letter)
    letter = Letter(
        name, old["clientDataJSON"], old["authenticatorData"], old["signature"]
    )
    assert house.who(letter) == "somebody"


@pytest.mark.parametrize("write", LETTERS, ids=lambda write: write.__name__)
def test_every_look_is_there_because_of_one_letter(write: Any) -> None:
    said = try_it(write)
    assert said.startswith("come in") == (write.__name__ == "the_right_one")
    if said not in ("come in, Ana", "the key"):
        assert try_it(write, said) == "come in, Ana"


def test_a_question_gets_too_old(monkeypatch: pytest.MonkeyPatch) -> None:
    house, browser = House("rides.example", "https://rides.example"), Browser(Phone())
    question = house.ask()
    now = time.monotonic()
    monkeypatch.setattr(time, "monotonic", lambda: now + PATIENCE)
    with pytest.raises(No, match="the question"):
        house.welcome("Ana", browser.create(house.door, house.name, "Ana", question))


def test_the_small_language_goes_both_ways() -> None:
    for thing in (
        0,
        23,
        24,
        255,
        256,
        65_535,
        -1,
        -7,
        -257,
        b"",
        b"x" * 300,
        "ä" * 20,
        {1: 2, -3: b"y"},
    ):
        assert value(packed(thing) + b"more") == (thing, b"more")


@pytest.mark.parametrize(
    "raw", ["", "5f", "a1", "43ff", "1c", "f6", "38", "59ff", "8201"]
)
def test_nobody_falls_over_nonsense(raw: str) -> None:
    with pytest.raises(No):
        value(bytes.fromhex(raw))
