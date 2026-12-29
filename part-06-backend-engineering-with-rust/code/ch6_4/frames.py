"""What does a gRPC call look like on the line? We speak HTTP/2 by hand, and look at every frame.

A frame begins with nine signs: its length (three of them), its kind, its flags, and the number of
the conversation. So nobody ever has to look for the end of something.
"""

import socket
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Self

from houses import HOTEL, House, opened
from phone import badge
from promise import lost_pb2 as say

HELLO = b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"
KINDS = {
    0: "DATA",
    1: "HEADERS",
    3: "RST_STREAM",
    4: "SETTINGS",
    6: "PING",
    7: "GOAWAY",
    8: "WINDOW_UPDATE",
}
DATA, HEADERS, SETTINGS, PING = 0, 1, 4, 6
END, WHOLE = 1, 4  # flags: this was the last frame, and: the head is complete
SERVICE = "/rides.lost.v1.LostThings/"

# There are 61 names that everybody knows by heart, and some of them have a value, too. We meet these.
KNOWN = {8: (":status", "200"), 12: (":status", "400"), 13: (":status", "404")}
KNOWN |= {22: ("allow", ""), 24: ("cache-control", ""), 28: ("content-length", "")}
KNOWN |= {31: ("content-type", ""), 33: ("date", ""), 61: ("www-authenticate", "")}

# Signs that come often are short: "0" has five bits, and "~" has thirteen. For every sign, this
# says how many bits it has (one letter for a number from 5 to 30). The bits follow from it.
LENGTHS = (
    "dnsssssssoussussssssssusssssssss6aacd68baa8b8666555666666678f6ca"
    "d67777777777777777777777878djde6f56565666577666567655677777fbeds"
    "kmkkmmmnmnnnnnonoomnonnnnlmnmnnomlkmmnnlnmmolmnnllmlnmnnkmmmnmmn"
    "qqkjmnmpqqqrrqopjlqrrqrollqqsrrrkoklmllnmmppooqnqrqqrrrrrsrrrrrq"
)


def code() -> dict[str, int]:
    """Shorter codes come first, and codes of the same length follow each other."""
    bits, found, last = 0, {}, 0
    for length, sign in sorted((int(x, 36), n) for n, x in enumerate(LENGTHS)):
        bits <<= length - last
        found[f"{bits:0{length}b}"] = sign
        bits, last = bits + 1, length
    return found


CODE = code()


def unpacked(signs: bytes) -> str:
    """A text in which the common signs are short."""
    text, part = "", ""
    for bit in "".join(f"{sign:08b}" for sign in signs):
        part += bit
        if part in CODE:
            text, part = text + chr(CODE[part]), ""
    return text


class Names:
    """Both sides keep a list of the names that have come once. Then they only say a number."""

    def __init__(self) -> None:
        self.new: list[tuple[str, str]] = []
        self.signs = b""

    def number(self, bits: int) -> int:
        """A small number fits into the rest of a sign. A larger one needs more of them."""
        most = (1 << bits) - 1
        number, self.signs = self.signs[0] & most, self.signs[1:]
        shift = 0
        while number >= most:
            sign, self.signs = self.signs[0], self.signs[1:]
            number += (sign & 127) << shift
            shift += 7
            if sign < 128:
                break
        return number

    def text(self) -> str:
        """First its length, and then the text."""
        short = self.signs[0] & 128
        length = self.number(7)
        text, self.signs = self.signs[:length], self.signs[length:]
        return unpacked(text) if short else text.decode()

    def known(self, number: int) -> tuple[str, str]:
        """The first 61 are the same for everybody. After them come our own ones."""
        return KNOWN[number] if number <= 61 else self.new[number - 62]

    def read(self, signs: bytes) -> Iterator[tuple[str, str]]:
        """The fields of a head."""
        self.signs = signs
        while self.signs:
            first = self.signs[0]
            if first & 128:  # name and value have come before
                yield self.known(self.number(7))
            elif first & 224 == 32:  # so long may the list be
                self.number(5)
            else:
                keep = bool(first & 64)
                number = self.number(6 if keep else 4)
                name = self.known(number)[0] if number else self.text()
                pair = name, self.text()
                if keep:
                    self.new.insert(0, pair)
                yield pair


@dataclass
class Frame:
    """One frame."""

    kind: int
    flags: int
    stream: int
    body: bytes

    def __bytes__(self) -> bytes:
        head = len(self.body).to_bytes(3) + bytes([self.kind, self.flags])
        return head + self.stream.to_bytes(4) + self.body


class Line:
    """A line on which we write every sign ourselves."""

    def __init__(self, house: House) -> None:
        self.line = socket.create_connection(
            ("127.0.0.1", house.second_port), timeout=20
        )
        self.arrived = self.line.makefile("rb")
        self.names = Names()
        self.seen: list[tuple[str, Frame, str]] = []

    def __enter__(self) -> Self:
        self.line.sendall(HELLO)
        self.write(Frame(SETTINGS, 0, 0, b""))
        return self

    def __exit__(self, *_: object) -> None:
        self.line.close()

    def write(self, frame: Frame, about: str = "") -> None:
        self.line.sendall(bytes(frame))
        self.seen.append(("we", frame, about))

    def read(self) -> Frame:
        """First nine signs, and they say how many more there are."""
        head = self.arrived.read(9)
        length, kind, flags = int.from_bytes(head[:3]), head[3], head[4]
        stream = int.from_bytes(head[5:])
        frame = Frame(kind, flags, stream, self.arrived.read(length))
        about = ""
        if kind == HEADERS:
            fields = self.names.read(frame.body)
            about = ", ".join(
                f"{name}: {value}" for name, value in fields if name != "date"
            )
        elif kind == DATA:
            about = envelope(frame.body)
        self.seen.append(("the house", frame, about))
        if kind == SETTINGS and not flags & END:
            self.write(Frame(SETTINGS, END, 0, b""), "I have read it")
        if kind == PING and not flags & END:
            self.write(Frame(PING, END, 0, frame.body), "I am still here")
        return frame

    def ask(self, stream: int, function: str, letter: bytes) -> None:
        """A question: a head with names and values, and a message in its envelope."""
        head = {
            ":method": "POST",
            ":scheme": "http",
            ":path": SERVICE + function,
            ":authority": "rides.example",
            "content-type": "application/grpc",
            "te": "trailers",
            **dict(badge(HOTEL)),
        }
        signs = b"".join(
            b"\0"
            + bytes([len(name)])
            + name.encode()
            + bytes([len(value)])
            + value.encode()
            for name, value in head.items()
        )
        self.write(
            Frame(HEADERS, WHOLE, stream, signs), f":path: {SERVICE}{function}, …"
        )
        letter = b"\0" + len(letter).to_bytes(4) + letter
        self.write(Frame(DATA, END, stream, letter), envelope(letter))

    def until_the_end_of(self, stream: int) -> None:
        """Read until the house has said its last word in this conversation."""
        while True:
            frame = self.read()
            if frame.stream == stream and frame.flags & END:
                return


def envelope(signs: bytes) -> str:
    """Five signs: is it packed, and how long is it? And then the message."""
    length = int.from_bytes(signs[1:5])
    return f"{signs[0]:02x} {signs[1:5].hex()} ({length}), {signs[5:13].hex(' ')}…"


def show(line: Line) -> None:
    """One row for every frame."""
    print(f"{'who':10}{'length':>7}  {'kind':14}{'about':>6}  what")
    for who, frame, about in line.seen:
        end = "END" if frame.flags & END and frame.kind in (DATA, HEADERS) else ""
        stream = frame.stream or ""
        text = f"{about[:88]} {end}".rstrip()
        print(
            f"{who:10}{len(frame.body):>7}  {KINDS[frame.kind]:14}{stream:>6}  {text}"
        )


def one_question(house: House) -> None:
    """Everything that is said for one thing."""
    with Line(house) as line:
        line.ask(1, "GetThing", say.GetThingRequest(thing="5").SerializeToString())
        line.until_the_end_of(1)
        line.ask(3, "GetThing", say.GetThingRequest(thing="3").SerializeToString())
        line.until_the_end_of(3)
        show(line)


def two_at_once(house: House) -> None:
    """The first question needs a quarter of a second. Nobody has to wait for it."""
    with Line(house) as line:
        bring = say.BringThingRequest(thing="6", ring="Reception", floor=-1)
        line.ask(1, "BringThing", bring.SerializeToString())
        line.ask(3, "GetThing", say.GetThingRequest(thing="7").SerializeToString())
        line.until_the_end_of(1)
        order = [
            f"{frame.stream}"
            for who, frame, _ in line.seen
            if frame.stream and who != "we"
        ]
        print(
            "\nwe ask 1 (slow) and 3 (quick), and the frames come back in this order:",
            *order,
        )


def main() -> None:
    with opened("rust") as house:
        one_question(house)
        two_at_once(house)


if __name__ == "__main__":
    main()
