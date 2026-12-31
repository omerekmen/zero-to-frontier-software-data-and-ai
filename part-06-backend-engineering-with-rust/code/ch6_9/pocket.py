"""A phone and a browser by hand. The phone keeps the secret numbers, and only works after it
has seen its owner. The browser stands between a page and the phone, and it is honest."""

import json
import secrets
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from hashlib import sha256
from typing import NamedTuple

from passkey import (
    CURVE,
    HAS_TRAVELLED,
    KNOWN,
    MAY_TRAVEL,
    NEW_KEY,
    TOUCHED,
    Letter,
    No,
)

sys.path.append(str(CURVE))

from sign import new_key, sign

sys.path.remove(str(CURVE))
__all__ = ["new_key", "sign"]  # from chapter 4.9, and for our other programs, too


def packed(thing: object) -> bytes:
    """The same small language (CBOR), the other way round."""

    def head(kind: int, size: int) -> bytes:
        if size < 24:
            return bytes([kind << 5 | size])
        return (
            bytes([kind << 5 | 24, size])
            if size < 256
            else bytes([kind << 5 | 25]) + size.to_bytes(2)
        )

    match thing:
        case int():
            return head(0, thing) if thing >= 0 else head(1, -1 - thing)
        case bytes():
            return head(2, len(thing)) + thing
        case str():
            return head(3, len(thing.encode())) + thing.encode()
        case dict():
            return head(5, len(thing)) + b"".join(
                packed(k) + packed(v) for k, v in thing.items()
            )
    raise TypeError(thing)


def two_numbers(r: int, s: int) -> bytes:
    """Both halves of a signature in the third language (DER)."""

    def one(number: int) -> bytes:
        raw = number.to_bytes(number.bit_length() // 8 + 1)
        return bytes([2, len(raw)]) + raw

    both = one(r) + one(s)
    return bytes([0x30, len(both)]) + both


class Secret(NamedTuple):
    house: str
    person: str
    number: int


@dataclass
class Phone:
    """`owner` is asked before every signature: is this your finger?"""

    owner: Callable[[], bool] = lambda: True
    travels: bool = True
    counts: bool = False
    count: int = 0
    keys: dict[bytes, Secret] = field(default_factory=dict)
    next_name: bytes = field(default_factory=lambda: secrets.token_bytes(16))

    def slip(self, house: str, more: bytes = b"") -> bytes:
        marks = TOUCHED | (KNOWN if self.owner() else 0) | (NEW_KEY if more else 0)
        marks |= MAY_TRAVEL | HAS_TRAVELLED if self.travels else 0
        self.count += self.counts
        return (
            sha256(house.encode()).digest()
            + bytes([marks])
            + self.count.to_bytes(4)
            + more
        )

    def new_key(self, house: str, person: str) -> tuple[bytes, bytes]:
        """A new pair of numbers, only for this house."""
        number, (x, y) = new_key()
        name, self.next_name = self.next_name, secrets.token_bytes(16)
        self.keys[name] = Secret(house, person, number)
        point = packed({1: 2, 3: -7, -1: 1, -2: x.to_bytes(32), -3: y.to_bytes(32)})
        kind_of_phone = bytes(16)  # it does not say what it is
        return name, self.slip(
            house, kind_of_phone + len(name).to_bytes(2) + name + point
        )

    def sign(self, house: str, browser: bytes) -> tuple[bytes, bytes, bytes]:
        """Looks for a key for this house. It does not even look at the others."""
        for name, secret in self.keys.items():
            if secret.house == house:
                slip = self.slip(house)
                seal = sign(secret.number, slip + sha256(browser).digest())
                return name, slip, two_numbers(*seal)
        raise No(f"the phone has no key for {house}")


@dataclass
class Browser:
    phone: Phone

    def note(self, kind: str, door: str, question: str) -> bytes:
        """The browser writes down itself at which door we stand. No page can change this."""
        said = {"type": f"webauthn.{kind}", "challenge": question, "origin": door}
        return json.dumps(said | {"crossOrigin": False}, separators=(",", ":")).encode()

    def belongs(self, door: str, house: str) -> None:
        """A page may only ask for keys of its own house."""
        host = door.removeprefix("https://")
        if host != house and not host.endswith("." + house):
            raise No(f"{host} does not belong to {house}")

    def create(self, door: str, house: str, person: str, question: str) -> Letter:
        self.belongs(door, house)
        note = self.note("create", door, question)
        name, slip = self.phone.new_key(house, person)
        return Letter(name, note, slip, b"")

    def get(self, door: str, house: str, question: str) -> Letter:
        self.belongs(door, house)
        note = self.note("get", door, question)
        name, slip, seal = self.phone.sign(house, note)
        return Letter(name, note, slip, seal)
