"""Passkeys by hand: what a house asks, and what it has to look at when an answer comes.

A passkey is a pair of numbers that a phone makes for one single house. The house gets the
public one. The secret one never leaves the phone. All names in brackets are those of the
standard: Web Authentication, level 3, https://www.w3.org/TR/webauthn-3/

No package is needed. The curve comes from chapter 4.9."""

import json
import secrets
import sys
import time
from base64 import urlsafe_b64decode, urlsafe_b64encode
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
from typing import Any, NamedTuple, Self

CURVE = Path(__file__).resolve().parents[3] / "part-04-how-software-works/code/ch4_9"
sys.path.append(str(CURVE))

from curve import Point
from sign import is_right

sys.path.remove(str(CURVE))
__all__ = ["Point", "is_right"]  # from chapter 4.9, and for our other programs, too

ES256 = -7  # this is how the standard calls a signature with the curve P-256
PATIENCE = 300  # so many seconds, a question is good


class No(Exception):
    """Why somebody does not come in. The house knows it, and does not say it."""


def text(data: bytes) -> str:
    """Bytes as letters that every address can carry (base64url)."""
    return urlsafe_b64encode(data).rstrip(b"=").decode()


def data(text: str) -> bytes:
    return urlsafe_b64decode(text + "=" * (-len(text) % 4))


def value(raw: bytes) -> tuple[Any, bytes]:
    """One value in CBOR (RFC 8949), and whatever comes behind it. The first byte says what
    it is, and how long. We read as much of this language as a passkey speaks."""
    first, raw = int.from_bytes(raw[:1] or b"\xff"), raw[1:]
    kind, size = first >> 5, first % 32
    if size in (24, 25, 26) and len(raw) >= (more := 2 ** (size - 24)):
        size, raw = int.from_bytes(raw[:more]), raw[more:]
    elif size > 23:
        raise No("a form that we do not read")
    match kind:
        case 0:
            return size, raw
        case 1:
            return -1 - size, raw
        case 2 | 3 if size <= len(raw):
            return raw[:size] if kind == 2 else raw[:size].decode(), raw[size:]
        case 4:
            row = []
            for _ in range(size):
                one, raw = value(raw)
                row.append(one)
            return row, raw
        case 5:
            pairs = {}
            for _ in range(size):
                name, raw = value(raw)
                pairs[name], raw = value(raw)
            return pairs, raw
    raise No("a form that we do not read")


class Slip(NamedTuple):
    """What the phone itself writes down (authenticator data): 37 bytes, and sometimes more."""

    house: bytes  # the fingerprint of the name of the house (rpIdHash)
    marks: int  # eight answers, each of them yes or no (flags)
    used: int  # how often has this key been used? Many phones always say 0 (signCount)
    more: bytes  # only the first time: the new key

    @classmethod
    def read(cls, raw: bytes) -> Self:
        if len(raw) < 37:
            raise No("this slip is too short")
        return cls(raw[:32], raw[32], int.from_bytes(raw[33:37]), raw[37:])

    def says(self, mark: int) -> bool:
        return bool(self.marks & mark)


TOUCHED = 1  # somebody was there (UP)
KNOWN = 4  # the phone has seen its owner: a finger, a face or a number (UV)
MAY_TRAVEL = 8  # this key can be copied to the other devices of its owner (BE)
HAS_TRAVELLED = 16  # and this has happened (BS)
NEW_KEY = 64  # behind the slip follows a new key (AT)


@dataclass
class Key:
    """What the house keeps. A thief may read all of it."""

    name: bytes  # the phone has chosen it (credential ID)
    person: str
    point: Point
    count: int
    travels: bool


class Letter(NamedTuple):
    """What comes back from the phone and the browser."""

    key: bytes  # which one?
    browser: bytes  # what the browser has written down (clientDataJSON)
    slip: bytes  # what the phone has written down
    seal: bytes  # the signature under both


def halves(seal: bytes) -> tuple[int, int]:
    """A signature consists of two numbers. They stand in a third language (DER)."""
    numbers = []
    if seal[:1] != b"\x30" or seal[1:2] != bytes([len(seal) - 2]):
        raise No("this is no signature")
    rest = seal[2:]
    while rest:
        if rest[0] != 2 or len(rest) < 2 + rest[1]:
            raise No("this is no signature")
        numbers.append(int.from_bytes(rest[2 : 2 + rest[1]], signed=True))
        rest = rest[2 + rest[1] :]
    if len(numbers) != 2:
        raise No("this is no signature")
    return numbers[0], numbers[1]


@dataclass
class House:
    """The house behind the door (relying party)."""

    name: str  # rides.example (RP ID)
    door: str  # https://rides.example (origin)
    keys: dict[bytes, Key] = field(default_factory=dict)
    questions: dict[str, float] = field(default_factory=dict)

    def ask(self) -> str:
        """32 bytes that nobody has ever seen before (challenge)."""
        question = text(secrets.token_bytes(32))
        self.questions[question] = time.monotonic() + PATIENCE
        return question

    def looks(self, kind: str, letter: Letter, slip: Slip) -> dict[str, bool]:
        """These six have to be right, whether somebody brings a new key or shows an old one."""
        said = json.loads(letter.browser)
        # Every question only once, whether the answer is right or wrong.
        good_until = self.questions.pop(said["challenge"], 0.0)
        return {
            "the kind": said["type"] == f"webauthn.{kind}",
            "the question": time.monotonic() < good_until,
            "the door": said["origin"] == self.door and not said.get("crossOrigin"),
            "the house": slip.house == sha256(self.name.encode()).digest(),
            "the finger": slip.says(TOUCHED) and slip.says(KNOWN),
            "the travels": slip.says(MAY_TRAVEL) or not slip.says(HAS_TRAVELLED),
        }

    def welcome(self, person: str, letter: Letter) -> Key:
        """Somebody whom we already know brings a new key (registration)."""
        slip = Slip.read(letter.slip)
        insist(self.looks("create", letter, slip))
        if not slip.says(NEW_KEY) or len(slip.more) < 18:
            raise No("there is no key")
        size = int.from_bytes(
            slip.more[16:18]
        )  # in front of it: which kind of phone is this?
        name, rest = slip.more[18 : 18 + size], slip.more[18 + size :]
        key, _ = value(rest)
        insist(
            {
                "the language": (key.get(1), key.get(3), key.get(-1)) == (2, ES256, 1),
                "a new name": name == letter.key and name not in self.keys,
            }
        )
        point = int.from_bytes(key[-2]), int.from_bytes(key[-3])
        new = Key(name, person, point, slip.used, slip.says(MAY_TRAVEL))
        self.keys[name] = new
        return new

    def who(self, letter: Letter, forget: str = "") -> str:
        """Somebody shows a key that we know (assertion). `forget` leaves one look out. This is
        only here so that we can see what happens then."""
        slip = Slip.read(letter.slip)
        looks = self.looks("get", letter, slip)
        key = self.keys.get(letter.key)
        if key is None:
            insist(looks)
            raise No("the key")
        signed = letter.slip + sha256(letter.browser).digest()
        looks["the signature"] = is_right(key.point, signed, halves(letter.seal))
        looks["the same key"] = slip.says(MAY_TRAVEL) == key.travels
        looks["the count"] = slip.used > key.count or slip.used == key.count == 0
        looks.pop(forget, None)
        insist(looks)
        key.count = slip.used
        return key.person


def insist(looks: dict[str, bool]) -> None:
    for name, is_good in looks.items():
        if not is_good:
            raise No(name)
