"""HTTP/2 by hand: one connection, many streams, and every byte belongs to a frame."""

import re
import select
import socket
import ssl
from collections.abc import Callable
from dataclasses import dataclass
from enum import IntEnum
from typing import NamedTuple

import web
from hpack import Broken, Table, read_headers, write_headers
from web import Handler, Request, Stream

HELLO = b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"  # every client begins with these 24 bytes
LARGEST = 16_384  # bytes in one frame
PIECE = 4_096  # so much of one answer, and then it is the turn of the next one
MOST_STREAMS = 100
MOST_CANCELLED = 200  # who cancels more often than this does not want answers
END, LAST_HEADERS, PADDED, PRIORITY = 0x1, 0x4, 0x8, 0x20  # flags
ACK = 0x1


class Kind(IntEnum):
    DATA = 0
    HEADERS = 1
    PRIORITY = 2
    RST_STREAM = 3
    SETTINGS = 4
    PUSH_PROMISE = 5
    PING = 6
    GOAWAY = 7
    WINDOW_UPDATE = 8
    CONTINUATION = 9


class Frame(NamedTuple):
    kind: int
    flags: int
    stream: int
    content: bytes

    def __bytes__(self) -> bytes:
        size = len(self.content).to_bytes(3)
        return (
            size
            + bytes([self.kind, self.flags])
            + self.stream.to_bytes(4)
            + self.content
        )


def read_frame(stream: Stream) -> Frame:
    """Nine bytes say how long the frame is, what it is, and to which stream it belongs."""
    head = stream.exactly(9)
    size = int.from_bytes(head[:3])
    if size > LARGEST:
        raise Broken("this frame is too large")
    number = int.from_bytes(head[5:9]) & 0x7FFF_FFFF
    return Frame(head[3], head[4], number, stream.exactly(size))


@dataclass
class Letter:
    """An answer that is still being sent."""

    stream: int
    rest: bytes
    room: int  # so many bytes may still travel in this stream
    urgency: int  # 0 is very urgent, 7 can wait


class Talk:
    def __init__(
        self, connection: socket.socket, number: int, handler: Handler
    ) -> None:
        self.connection, self.number, self.handler = connection, number, handler
        self.stream = Stream(connection)
        self.theirs, self.ours = Table(), Table()  # one table for each direction
        self.room = self.first_room = 65_535  # for the whole connection, and per stream
        self.letters: dict[int, Letter] = {}
        self.unfinished: dict[int, Request] = {}  # their bodies are still arriving
        self.last = self.cancelled = 0
        self.watch: Callable[[str, Frame], None] = lambda arrow, frame: None

    def run(self) -> None:
        self.stream.be_patient(web.PATIENCE)
        if self.stream.exactly(len(HELLO)) != HELLO:
            raise Broken("this is not HTTP/2")
        self.send(Kind.SETTINGS, 0, 0, b"\0\3" + MOST_STREAMS.to_bytes(4))
        while True:
            letter = self.most_urgent()
            if letter is None or self.has_news():
                self.stream.be_patient(web.PATIENCE)
                self.receive(read_frame(self.stream))
            else:
                self.send_piece(letter)

    def has_news(self) -> bool:
        """Has something arrived? A more urgent question should not have to wait."""
        hidden = (
            isinstance(self.connection, ssl.SSLSocket) and self.connection.pending()
        )
        return bool(
            self.stream.rest or hidden or select.select([self.connection], [], [], 0)[0]
        )

    # ----- Sending -----

    def send(self, kind: Kind, flags: int, stream: int, content: bytes = b"") -> None:
        frame = Frame(kind, flags, stream, content)
        self.watch("<", frame)
        self.connection.settimeout(web.PATIENCE)
        self.connection.sendall(bytes(frame))

    def most_urgent(self) -> Letter | None:
        ready = [x for x in self.letters.values() if min(x.room, self.room) > 0]
        return min(ready, key=lambda letter: letter.urgency, default=None)

    def send_piece(self, letter: Letter) -> None:
        size = min(PIECE, letter.room, self.room)
        piece, letter.rest = letter.rest[:size], letter.rest[size:]
        letter.room -= len(piece)
        self.room -= len(piece)
        del self.letters[letter.stream]
        if letter.rest:
            self.letters[letter.stream] = letter  # back to the end of the queue
        self.send(Kind.DATA, 0 if letter.rest else END, letter.stream, piece)

    def answer(self, stream: int, request: Request) -> None:
        answer = web.ask(self.handler, request)
        pieces = answer.body
        body = pieces if isinstance(pieces, bytes) else b"".join(pieces)
        headers = [(":status", str(answer.status))]
        headers += [(name.lower(), value) for name, value in answer.headers]
        if answer.status not in (204, 304):
            headers.append(("content-length", str(len(body))))
        body = b"" if request.method == "HEAD" else body
        flags = LAST_HEADERS | (0 if body else END)
        self.send(Kind.HEADERS, flags, stream, write_headers(headers, self.ours))
        if body:
            wish = re.search(r"u=([0-7])", request.headers.get("priority", ""))
            urgency = int(wish[1]) if wish else 3
            self.letters[stream] = Letter(stream, body, self.first_room, urgency)

    # ----- Receiving -----

    def receive(self, frame: Frame) -> None:
        self.watch(">", frame)
        content = frame.content
        match frame.kind:
            case Kind.HEADERS:
                self.new_request(frame)
            case Kind.DATA if frame.stream in self.unfinished:
                self.more_body(frame)
            case Kind.SETTINGS if not frame.flags & ACK:
                self.new_settings(content)
            case Kind.PING if not frame.flags & ACK:
                self.send(Kind.PING, ACK, 0, content)
            case Kind.WINDOW_UPDATE:
                more = int.from_bytes(content)
                if frame.stream == 0:
                    self.room += more
                elif frame.stream in self.letters:
                    self.letters[frame.stream].room += more
            case Kind.RST_STREAM:  # the visitor does not want this answer any more
                self.letters.pop(frame.stream, None)
                self.unfinished.pop(frame.stream, None)
                self.cancelled += 1
                if self.cancelled > MOST_CANCELLED:
                    raise Broken("nobody needs to cancel so often")
            case Kind.GOAWAY:
                raise EOFError("the visitor leaves")
            case Kind.CONTINUATION | Kind.PUSH_PROMISE:
                raise Broken("this frame does not belong here")

    def new_settings(self, content: bytes) -> None:
        for place in range(0, len(content), 6):
            name = int.from_bytes(content[place : place + 2])
            value = int.from_bytes(content[place + 2 : place + 6])
            if name == 1:
                self.ours.shrink(min(value, 4096))
            if name == 4:
                for letter in self.letters.values():
                    letter.room += value - self.first_room
                self.first_room = value
        self.send(Kind.SETTINGS, ACK, 0)

    def new_request(self, frame: Frame) -> None:
        if frame.stream % 2 == 0 or frame.stream <= self.last:
            raise Broken(
                "the number of a new stream must be odd, and larger than before"
            )
        self.last = frame.stream
        content = frame.content
        if frame.flags & PADDED:
            content = content[1 : len(content) - content[0]]
        if frame.flags & PRIORITY:
            content = content[5:]
        flags = frame.flags
        while not flags & LAST_HEADERS:
            more = read_frame(self.stream)
            if more[:3:2] != (Kind.CONTINUATION, frame.stream):
                raise Broken("the headers of a stream must not be interrupted")
            content, flags = content + more.content, more.flags
            if len(content) > 65_536:
                raise Broken("too many headers")
        headers: dict[str, str] = {}
        for name, value in read_headers(content, self.theirs):
            glue = "; " if name == "cookie" else ", "
            headers[name] = headers[name] + glue + value if name in headers else value
        method, target = headers.pop(":method", ""), headers.pop(":path", "")
        headers["host"] = headers.pop(":authority", headers.get("host", ""))
        headers.pop(":scheme", None)
        path, _, query = target.partition("?")
        request = Request(method, path, query, headers, connection=self.number)
        if len(self.letters) + len(self.unfinished) >= MOST_STREAMS:
            self.send(Kind.RST_STREAM, 0, frame.stream, (7).to_bytes(4))  # try again
        elif frame.flags & END:
            self.answer(frame.stream, request)
        else:
            self.unfinished[frame.stream] = request

    def more_body(self, frame: Frame) -> None:
        request = self.unfinished[frame.stream]
        content = frame.content
        if frame.flags & PADDED:
            content = content[1 : len(content) - content[0]]
        request.body += content
        if len(request.body) > web.LONGEST_BODY:
            raise Broken("this is too much")
        if frame.content:
            size = len(frame.content).to_bytes(4)
            self.send(Kind.WINDOW_UPDATE, 0, 0, size)  # there is room again
            self.send(Kind.WINDOW_UPDATE, 0, frame.stream, size)
        if frame.flags & END:
            self.answer(frame.stream, self.unfinished.pop(frame.stream))


def talk(connection: socket.socket, number: int, handler: Handler) -> None:
    visit = Talk(connection, number, handler)
    try:
        visit.run()
    except (Broken, IndexError):  # a rule is broken, or a frame is too short
        visit.send(Kind.GOAWAY, 0, 0, visit.last.to_bytes(4) + (1).to_bytes(4))
        web.hang_up(connection)
