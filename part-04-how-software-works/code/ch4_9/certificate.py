"""Certificates by hand (X.509 in DER): write them, read them, and check a whole chain."""

import base64
import re
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import NamedTuple, Self

from curve import Point
from sha256 import sha256
from sign import is_right, sign

# Everything in a certificate is a box: one byte says what it is, then comes the length.
YES, NUMBER, BITS, BYTES, NAME_OF_A_THING, TEXT, TIME, ROW, SET = (
    *(0x01, 0x02, 0x03, 0x04, 0x06),
    *(0x0C, 0x18, 0x30, 0x31),
)


def box(kind: int, *contents: bytes) -> bytes:
    content = b"".join(contents)
    size = len(content)
    if size < 128:
        return bytes([kind, size]) + content
    width = (size.bit_length() + 7) // 8
    return bytes([kind, 0x80 + width]) + size.to_bytes(width) + content


def boxes(data: bytes) -> Iterator[tuple[int, bytes, bytes]]:
    """The boxes in a row: what it is, its content, and the box as a whole."""
    place = 0
    while place < len(data):
        start, kind, size = place, data[place], data[place + 1]
        place += 2
        if size >= 0x80:
            width = size - 0x80
            size = int.from_bytes(data[place : place + width])
            place += width
        if place + size > len(data):
            raise ValueError("this box is longer than what is left")
        yield kind, data[place : place + size], data[start : place + size]
        place += size


def thing(numbers: str) -> bytes:
    """Algorithms and fields have worldwide names of numbers, such as 2.5.4.3."""
    first, second, *rest = map(int, numbers.split("."))
    result = bytes([40 * first + second])
    for number in rest:
        digits = [number % 128]
        while number := number // 128:
            digits.append(number % 128 + 128)
        result += bytes(reversed(digits))
    return box(NAME_OF_A_THING, result)


def number(value: int) -> bytes:
    return box(NUMBER, value.to_bytes(value.bit_length() // 8 + 1))


def pair(signature: tuple[int, int]) -> bytes:
    return box(ROW, *map(number, signature))


def unpair(data: bytes) -> tuple[int, int]:
    ((_, content, _),) = boxes(data)
    r, s = (int.from_bytes(value) for _, value, _ in boxes(content))
    return r, s


COMMON_NAME = thing("2.5.4.3")
OWN_KEY, USE, NAMES, OFFICE, KEY_OF_OFFICE, PURPOSE = (
    thing(f"2.5.29.{last}") for last in (14, 15, 17, 19, 35, 37)
)
FOR_SERVERS = thing("1.3.6.1.5.5.7.3.1")
OUR_KEYS = box(ROW, thing("1.2.840.10045.2.1"), thing("1.2.840.10045.3.1.7"))  # P-256
OUR_SIGNATURES = box(ROW, thing("1.2.840.10045.4.3.2"))  # ECDSA with SHA-256


class Certificate(NamedTuple):
    whole: bytes
    signed: bytes  # the part that the signature covers
    issuer: str
    owner: str
    begins: datetime
    ends: datetime
    names: list[str]
    key: Point
    is_office: bool  # may this one sign certificates for others?
    signature: tuple[int, int]

    @classmethod
    def read(cls, data: bytes) -> Self:
        ((_, whole, _),) = boxes(data)
        (_, inside, signed), _, (_, bits, _) = boxes(whole)
        signature = unpair(bits[1:])
        if data != box(ROW, signed, OUR_SIGNATURES, box(BITS, b"\0", pair(signature))):
            raise ValueError("this is not a certificate that we understand")
        # First come its version, its number and the kind of its signature.
        _, _, _, issuer, times, owner, keys, *more = boxes(inside)
        begins, ends = (read_time(kind, text) for kind, text, _ in boxes(times[1]))
        _, (_, key, _) = boxes(keys[1])
        point = int.from_bytes(key[2:34]), int.from_bytes(key[34:66])
        names, is_office = [], False
        for _, rows, _ in boxes(b"".join(content for _, content, _ in more)):
            for _, row, _ in boxes(rows):
                (_, _, what), *_, (_, value, _) = boxes(row)
                ((_, value, _),) = boxes(value)
                if what == NAMES:
                    names = [name.decode() for _, name, _ in boxes(value)]
                if what == OFFICE:
                    is_office = (YES, b"\xff") in (
                        (kind, yes) for kind, yes, _ in boxes(value)
                    )
        who = name_in(issuer[1]), name_in(owner[1])
        return cls(data, signed, *who, begins, ends, names, point, is_office, signature)


def read_time(kind: int, text: bytes) -> datetime:
    century = "" if kind == TIME else "20"
    return datetime.strptime(century + text.decode(), "%Y%m%d%H%M%SZ").replace(
        tzinfo=UTC
    )


def name_in(content: bytes) -> str:
    ((_, part, _),) = boxes(content)
    ((_, field, _),) = boxes(part)
    _, (_, name, _) = boxes(field)
    return name.decode()


def write_name(name: str) -> bytes:
    return box(ROW, box(SET, box(ROW, COMMON_NAME, box(TEXT, name.encode()))))


def write(
    owner: str,
    key: Point,
    issuer: str,
    issuer_key: Point,
    issuer_secret: int,
    begins: datetime,
    ends: datetime,
    names: tuple[str, ...] = (),
) -> Certificate:
    """The office confirms with its signature: this key belongs to this owner.

    A certificate without names belongs to an office, and may sign others."""
    ours, theirs = (
        b"\4" + x.to_bytes(32) + y.to_bytes(32) for x, y in (key, issuer_key)
    )
    use = b"\x01\x06" if not names else b"\x07\x80"  # sign certificates, or messages
    extras = [
        box(ROW, OWN_KEY, box(BYTES, box(BYTES, sha256(ours)[:20]))),
        box(ROW, KEY_OF_OFFICE, box(BYTES, box(ROW, box(0x80, sha256(theirs)[:20])))),
        box(ROW, USE, box(YES, b"\xff"), box(BYTES, box(BITS, use))),
    ]
    if names:
        list_of_names = box(ROW, *(box(0x82, name.encode()) for name in names))
        extras += [
            box(ROW, NAMES, box(BYTES, list_of_names)),
            box(ROW, PURPOSE, box(BYTES, box(ROW, FOR_SERVERS))),
        ]
    else:
        is_office = box(ROW, box(YES, b"\xff"))
        extras += [box(ROW, OFFICE, box(YES, b"\xff"), box(BYTES, is_office))]
    signed = box(
        ROW,
        box(0xA0, number(2)),  # version 3 is written as 2
        number(int.from_bytes(sha256(ours + owner.encode())[:16])),
        OUR_SIGNATURES,
        write_name(issuer),
        box(
            ROW,
            *(box(TIME, f"{time:%Y%m%d%H%M%SZ}".encode()) for time in (begins, ends)),
        ),
        write_name(owner),
        box(ROW, OUR_KEYS, box(BITS, b"\0", ours)),
        box(0xA3, box(ROW, *extras)),
    )
    signature = box(BITS, b"\0", pair(sign(issuer_secret, signed)))
    return Certificate.read(box(ROW, signed, OUR_SIGNATURES, signature))


def fits(pattern: str, name: str) -> bool:
    """*.rides.example is good for every name with one more part, and not for two."""
    if pattern.startswith("*."):
        return name.partition(".")[2] == pattern[2:]
    return name == pattern


def complaint(
    chain: list[Certificate], name: str, trusted: list[Certificate], now: datetime
) -> str | None:
    """Checks what a browser checks. Returns None if everything is right."""
    if not any(fits(pattern, name) for pattern in chain[0].names):
        return f"this belongs to {', '.join(chain[0].names)}, and not to {name}"
    one = chain[0]
    for _ in range(5):  # no honest chain is longer
        if not one.begins <= now <= one.ends:
            return f"the certificate of {one.owner} was good until {one.ends:%B %d, %Y}"
        offices = [office for office in trusted + chain if office.owner == one.issuer]
        if not offices:
            return f"nobody here knows {one.issuer}"
        office = offices[0]
        if not office.is_office:
            return f"{office.owner} may not sign for others"
        if not is_right(office.key, one.signed, one.signature):
            return f"the signature of {office.owner} is wrong"
        if office in trusted:
            return None
        one = office
    return "this chain does not end"


def as_text(kind: str, data: bytes) -> str:
    """The form in which such files are kept: letters that survive every mail."""
    letters = base64.b64encode(data).decode()
    lines = [letters[place : place + 64] for place in range(0, len(letters), 64)]
    return "\n".join([f"-----BEGIN {kind}-----", *lines, f"-----END {kind}-----\n"])


def save(path: Path, certificates: list[Certificate]) -> None:
    path.write_text("".join(as_text("CERTIFICATE", one.whole) for one in certificates))


def save_key(path: Path, secret: int, public: Point) -> None:
    """The secret key as OpenSSL and all web servers read it (PKCS 8)."""
    ours = b"\4" + public[0].to_bytes(32) + public[1].to_bytes(32)
    inside = box(
        ROW,
        number(1),
        box(BYTES, secret.to_bytes(32)),
        box(0xA1, box(BITS, b"\0", ours)),
    )
    path.touch(mode=0o600)  # nobody else may read this file
    path.write_text(
        as_text("PRIVATE KEY", box(ROW, number(0), OUR_KEYS, box(BYTES, inside)))
    )


def load(path: Path) -> list[Certificate]:
    found = re.findall(
        "-----BEGIN CERTIFICATE-----(.*?)-----END", path.read_text(), re.DOTALL
    )
    return [Certificate.read(base64.b64decode(text)) for text in found]
