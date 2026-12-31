"""What we have built by hand says the same as the standards, and refuses what it has to refuse."""

import hashlib
import json
from collections.abc import Callable
from typing import Any

import pytest

import argon
import scenes
import sealed
import vouch
from digits import STEP, Door, digits
from passkey import No, data
from thief import DOORS, THIEVES, mark

COUNTED = "755224 287082 359152 969429 338314 254676 287922 162583 399871 520489"
BY_THE_CLOCK = {
    59: "94287082",
    1_111_111_109: "07081804",
    1_111_111_111: "14050471",
    1_234_567_890: "89005924",
    2_000_000_000: "69279037",
    20_000_000_000: "65353130",
}


def test_digits_as_in_the_standards() -> None:
    """RFC 4226, appendix D, and RFC 6238, appendix B."""
    secret = b"12345678901234567890"
    assert " ".join(digits(secret, count) for count in range(10)) == COUNTED
    for second, wanted in BY_THE_CLOCK.items():
        assert digits(secret, second // STEP, 8) == wanted


def test_every_number_only_once() -> None:
    door, now = Door(b"a secret of Marta"), 1_000_000.0
    said = digits(door.secret, int(now) // STEP)
    assert door.opens(said, now)
    assert not door.opens(said, now)
    late = digits(door.secret, int(now) // STEP - 1)
    assert not door.opens(late, now)  # an older one is no longer good either
    assert door.opens(digits(door.secret, int(now) // STEP + 1), now)
    assert not door.opens(digits(door.secret, int(now) // STEP + 9), now)


LETTER = "eyJpc3MiOiJqb2UiLA0KICJleHAiOjEzMDA4MTkzODAsDQogImh0dHA6Ly9leGFtcGxlLmNvbS9pc19yb290Ijp0cnVlfQ"


def test_seals_as_in_the_standard() -> None:
    """RFC 7515, appendices A.1 and A.3."""
    password = "AyM1SysPpbyDfgZld3umj1qzKObwVMkoqQ-EstJQLr_T-1qS0gZH75aKtMN3Yj0iPS4hcgUuTwjAzZr1Z9CAow"
    front = f"eyJ0eXAiOiJKV1QiLA0KICJhbGciOiJIUzI1NiJ9.{LETTER}".encode()
    seal = data("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk")
    assert sealed.with_a_password(data(password))(front) == seal

    x = "f83OJ3D2xF1Bg8vub9tLe1gHMzV76e8Tus9uPHvRVEU"
    y = "x_FEzRu9m36HLN_tue659LNpXW6pCyStikYjKIWI5a0"
    key = int.from_bytes(data(x)), int.from_bytes(data(y))
    front = f"eyJhbGciOiJFUzI1NiJ9.{LETTER}".encode()
    seal = data(
        "DtEhU3ljbEg8L38VWAfUAqOyKAM6-Xx-F4GawxaepmXFCgfTjDxw5djxLa8ISlSApmWQxfKTUJqPP3-Kg6NU1Q"
    )
    assert sealed.fits("ES256", key, front, seal)
    assert not sealed.fits("ES256", key, front + b"!", seal)


@pytest.mark.parametrize("write", sealed.LETTERS, ids=lambda write: write.__name__)
def test_every_look_at_a_letter_is_needed(write: Callable[[sealed.Scene], str]) -> None:
    scene = sealed.Scene()
    letter = write(scene)
    said = sealed.answer(scene.door, letter)
    if write is sealed.the_right_one:
        assert said == "come in, hotel-harbour"
    else:
        assert not said.startswith("come in")
        assert sealed.answer(scene.door, letter, said) == "come in, hotel-harbour"


def test_argon2id_as_in_the_standard() -> None:
    """RFC 9106, section 5.3."""
    tag, _ = argon.argon2id(
        b"\1" * 32, b"\2" * 16, 32, 3, 4, pepper=b"\3" * 8, more=b"\4" * 12
    )
    assert (
        tag.hex() == "0d640df58d78766c08c037a34a8b53c9d01ef0452d75b65eb52520e96b01e659"
    )


def test_a_thief_without_paper_has_to_work_more() -> None:
    _, book = argon.argon2id(b"sunshine", b"a salt for Clara", 256, 1)
    costs = [argon.work(book.looks, every) for every in range(1, 5)]
    assert costs[0] == 1
    assert costs == sorted(costs)
    assert costs[3] > 20


def dance(**careless: Any) -> tuple[vouch.Desk, str]:
    desk = vouch.Desk(vouch.Office(**careless))
    return desk, desk.begin("hers")


def test_the_whole_dance() -> None:
    desk, question = dance()
    asks = vouch.form(question)
    assert "code_verifier" not in asks  # the answer to the riddle never goes this way
    back = desk.office.visit("marta", question)
    assert desk.back("hers", back) == "marta"
    with pytest.raises(No, match="has not asked"):
        desk.back("hers", back)


def test_the_example_of_the_riddle() -> None:
    """RFC 7636, appendix B."""
    answer = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
    assert vouch.riddle(answer) == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"


def test_a_letter_that_is_too_old() -> None:
    desk, question = dance()
    back = desk.office.visit("marta", question)
    desk.office.now += 61
    with pytest.raises(No, match="do not know this code"):
        desk.back("hers", back)


RIDDLE, EXACT, ONCE, STATE = vouch.RIDDLE, vouch.EXACT, vouch.ONCE, vouch.STATE


def test_which_looks_are_enough() -> None:
    assert scenes.play({RIDDLE, EXACT}, "links") == {}
    assert scenes.play({RIDDLE, EXACT, ONCE}, "late") == {}
    for less in ({RIDDLE}, {EXACT}):
        assert scenes.play(less, "links")
    for less in ({RIDDLE, EXACT}, {RIDDLE, ONCE}, {EXACT, ONCE}):
        assert scenes.play(less, "late")


def test_one_look_more_can_make_it_worse() -> None:
    """With `state`, the desk says no before it has shown the code to the office. So the code is
    still good, and it stands in the log."""
    found = scenes.play({RIDDLE, EXACT, ONCE, STATE}, "late")
    assert found[scenes.HE_IS_HER][-2:] == [
        "her browser brings the answer to the desk",
        "he brings a code to the desk: Marta",
    ]


def test_somebody_who_reads_everything() -> None:
    assert scenes.play(vouch.ALL - {vouch.ASKED}, "quick")
    assert scenes.play(vouch.ALL, "quick") == {}


def test_the_table_of_the_thieves() -> None:
    """Only a passkey stops the false door, and nothing stops the last two thieves."""
    safe = [name for name in DOORS if mark(name, "c") != "IN"]
    assert safe == ["a passkey in her phone", "a key on her key ring, and its number"]
    assert {mark(name, thief) for name in DOORS for thief in "ij"} == {"IN"}
    assert len(DOORS) * len(THIEVES) == 80


def test_a_seal_is_not_a_secret() -> None:
    """Everybody can read a letter. This is not a mistake: it is what a seal does."""
    letter = sealed.the_right_one(sealed.Scene())
    assert json.loads(data(letter.split(".")[1]))["iss"] == "hotel-harbour"
    assert len(hashlib.sha256(letter.encode()).digest()) == 32
