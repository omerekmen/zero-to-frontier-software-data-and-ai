"""The language of the name servers (RFC 1035): messages of bytes, written and read by hand."""

import ipaddress
import re
import struct
from dataclasses import dataclass, field, replace
from enum import IntEnum


class Kind(IntEnum):
    """What a record is about."""

    A = 1  # an address of IPv4
    NS = 2  # a name server
    CNAME = 5  # another name for the same thing
    SOA = 6  # the beginning of a zone
    MX = 15  # the computer that takes the mail
    TXT = 16  # any text
    AAAA = 28  # an address of IPv6
    OPT = 41  # not a real record: "I can take longer messages"
    CAA = 257  # who may issue certificates


class Code(IntEnum):
    """How a question ended."""

    NOERROR = 0
    FORMERR = 1  # I cannot read your question
    SERVFAIL = 2  # something is broken here
    NXDOMAIN = 3  # this name does not exist
    REFUSED = 5  # I do not answer such questions


ANSWER = 0x8000  # this is an answer, and not a question
AUTHORITATIVE = 0x0400  # from a server that holds the zone itself
TRUNCATED = 0x0200  # it was too long, please ask again with TCP
DESIRED = 0x0100  # please find out the whole way for me
AVAILABLE = 0x0080  # yes, I do that


@dataclass(frozen=True)
class Record:
    """One line of the great book."""

    name: str
    kind: int
    ttl: int  # how many seconds you may remember this
    value: str

    def __str__(self) -> str:
        return f"{self.name} {self.ttl} {kind_name(self.kind)} {self.value}"


@dataclass
class Message:
    """A question, or an answer that repeats its question."""

    number: int
    name: str
    kind: int
    flags: int = 0
    answers: list[Record] = field(default_factory=list)
    authority: list[Record] = field(default_factory=list)
    additional: list[Record] = field(default_factory=list)
    room: int = 512  # so many bytes fit into one packet at the other side

    @property
    def code(self) -> int:
        return self.flags & 0x000F


def kind_name(kind: int) -> str:
    return Kind(kind).name if kind in Kind else f"TYPE{kind}"


class Writer:
    """Puts names and numbers behind each other, and writes no name twice."""

    def __init__(self) -> None:
        self.data = bytearray()
        self.places: dict[str, int] = {}

    def numbers(self, form: str, *numbers: int) -> None:
        self.data += struct.pack(">" + form, *numbers)

    def name(self, name: str) -> None:
        if len(name) > 254:
            raise ValueError("a name has at most 255 bytes")
        while name != ".":
            if name in self.places:  # it stands above: two bytes are enough
                self.numbers("H", 0xC000 | self.places[name])
                return
            if len(self.data) < 0x4000:
                self.places[name] = len(self.data)
            label, _, rest = name.partition(".")
            if not 1 <= len(label) <= 63:
                raise ValueError(f"a part of a name has 1 to 63 letters: {name}")
            self.data += bytes([len(label)]) + label.encode("ascii")
            name = rest or "."
        self.data.append(0)

    def record(self, record: Record) -> None:
        self.name(record.name)
        self.numbers("HHIH", record.kind, 1, record.ttl, 0)
        start = len(self.data)
        self.value(record.kind, record.value)
        struct.pack_into(">H", self.data, start - 2, len(self.data) - start)

    def value(self, kind: int, value: str) -> None:
        match kind:
            case Kind.A | Kind.AAAA:
                self.data += ipaddress.ip_address(value).packed
            case Kind.NS | Kind.CNAME:
                self.name(value)
            case Kind.MX:
                rank, name = value.split()
                self.numbers("H", int(rank))
                self.name(name)
            case Kind.TXT:
                for text in re.findall(r'"([^"]*)"', value):
                    self.data += bytes([len(text)]) + text.encode()
            case Kind.SOA:
                first, mail, *numbers = value.split()
                self.name(first)
                self.name(mail)
                self.numbers("5I", *map(int, numbers))
            case Kind.CAA:
                flag, tag, text = value.replace('"', "").split()
                self.data += bytes([int(flag), len(tag)]) + (tag + text).encode()
            case _:
                self.data += bytes.fromhex(value)


def write(message: Message, limit: int = 65535) -> bytes:
    """The message as bytes. If it is too long, only the question stays, with a mark."""
    writer = Writer()
    lists = (message.answers, message.authority, message.additional)
    larger = message.room > 512
    counts = [len(records) for records in lists]
    counts[2] += larger
    writer.numbers("6H", message.number, message.flags, 1, *counts)
    writer.name(message.name)
    writer.numbers("HH", message.kind, 1)
    for records in lists:
        for record in records:
            writer.record(record)
    if larger:
        writer.name(".")
        writer.numbers("HHIH", Kind.OPT, message.room, 0, 0)
    if len(writer.data) <= limit:
        return bytes(writer.data)
    flags = message.flags | TRUNCATED
    return write(replace(message, flags=flags, answers=[], authority=[], additional=[]))


def read_name(data: bytes, place: int) -> tuple[str, int]:
    """The name at this place, and the place behind it."""
    labels: list[str] = []
    behind = 0
    lowest = place
    while length := data[place]:
        if length >= 0xC0:  # a pointer: go on reading at an earlier place
            behind = behind or place + 2
            place = (length & 0x3F) << 8 | data[place + 1]
            if place >= lowest:
                raise ValueError("a pointer must lead backwards")
            lowest = place
        elif length > 63:
            raise ValueError("this is neither a part of a name nor a pointer")
        else:
            labels.append(data[place + 1 : place + 1 + length].decode("ascii").lower())
            place += 1 + length
    name = ".".join(labels) + "."
    if len(name) > 254:
        raise ValueError("a name has at most 255 bytes")
    return name, behind or place + 1


def read_value(data: bytes, place: int, length: int, kind: int) -> str:
    raw = data[place : place + length]
    match kind:
        case Kind.A:
            return str(ipaddress.IPv4Address(raw))
        case Kind.AAAA:
            return str(ipaddress.IPv6Address(raw))
        case Kind.NS | Kind.CNAME:
            return read_name(data, place)[0]
        case Kind.MX:
            return f"{int.from_bytes(raw[:2])} {read_name(data, place + 2)[0]}"
        case Kind.TXT:
            texts = []
            while raw:
                texts.append(f'"{raw[1 : raw[0] + 1].decode()}"')
                raw = raw[raw[0] + 1 :]
            return " ".join(texts)
        case Kind.SOA:
            first, place = read_name(data, place)
            mail, place = read_name(data, place)
            numbers = struct.unpack_from(">5I", data, place)
            return f"{first} {mail} {' '.join(map(str, numbers))}"
        case Kind.CAA:
            end = 2 + raw[1]
            return f'{raw[0]} {raw[2:end].decode()} "{raw[end:].decode()}"'
        case _:
            return raw.hex()


def read(data: bytes) -> Message:
    """The message in these bytes. Whoever sends rubbish causes a ValueError."""
    try:
        number, flags, questions, *counts = struct.unpack_from(">6H", data)
        if questions != 1:
            raise ValueError("exactly one question, please")
        name, place = read_name(data, 12)
        kind, _ = struct.unpack_from(">HH", data, place)
        message = Message(number, name, kind, flags)
        place += 4
        lists = (message.answers, message.authority, message.additional)
        for records, count in zip(lists, counts, strict=True):
            for _ in range(count):
                name, place = read_name(data, place)
                kind, group, ttl, length = struct.unpack_from(">HHIH", data, place)
                place += 10
                if place + length > len(data):
                    raise ValueError("the message ends too early")
                if kind == Kind.OPT:
                    message.room = max(512, group)
                else:
                    value = read_value(data, place, length, kind)
                    records.append(Record(name, kind, ttl, value))
                place += length
    except (struct.error, IndexError, UnicodeDecodeError) as problem:
        raise ValueError("the message is broken") from problem
    return message
