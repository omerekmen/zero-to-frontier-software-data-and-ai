"""A web server from the socket upwards. It speaks HTTP/1.1 and hides nothing."""

import contextlib
import itertools
import logging
import re
import socket
import ssl
import threading
import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from email.utils import formatdate
from http import HTTPStatus
from typing import NoReturn

LONGEST_LINE = 8_000  # bytes
MOST_HEADERS = 100
LONGEST_BODY = 1_000_000
PATIENCE = 10.0  # seconds for a whole message, and for the silence between two of them
NAME = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+")  # letters, digits, a few signs
ONLY_ONCE = {"host", "content-length", "transfer-encoding"}
GLUE = {"cookie": "; ", "set-cookie": "\n"}  # for several lines with the same name
log = logging.getLogger(__name__)

type Headers = dict[str, str]  # the names in small letters


@dataclass
class Request:
    method: str
    path: str
    query: str
    headers: Headers
    body: bytes = b""
    connection: int = 0  # which of the connections has brought it


@dataclass
class Answer:
    status: int
    body: bytes | Iterable[bytes] = b""
    headers: list[tuple[str, str]] = field(default_factory=list)


type Handler = Callable[[Request], Answer]


class Refused(Exception):
    """We do not understand this message, or we do not want to."""

    def __init__(self, status: int, reason: str) -> None:
        super().__init__(reason)
        self.status = status


def refuse(status: int, reason: str) -> NoReturn:
    raise Refused(status, reason)


# ----- Reading -----


class Stream:
    """The bytes of a connection. What comes after one message belongs to the next."""

    def __init__(self, connection: socket.socket) -> None:
        self.connection = connection
        self.rest = b""  # has arrived, but nobody has read it yet
        self.received = 0  # bytes
        self.until = 0.0

    def be_patient(self, seconds: float) -> None:
        self.until = time.monotonic() + seconds

    def more(self) -> None:
        self.connection.settimeout(max(0.001, self.until - time.monotonic()))
        data = self.connection.recv(65_536)
        if not data:
            raise EOFError("the other side has hung up")
        self.received += len(data)
        self.rest += data

    def line(self) -> str:
        while (end := self.rest.find(b"\r\n")) < 0 and len(self.rest) <= LONGEST_LINE:
            self.more()
        if not 0 <= end <= LONGEST_LINE:
            refuse(431, "a line is too long")
        line, self.rest = self.rest[:end], self.rest[end + 2 :]
        if b"\n" in line or b"\r" in line or b"\0" in line:
            refuse(400, "a line contains the end of another line")
        return line.decode("latin-1")

    def exactly(self, size: int) -> bytes:
        while len(self.rest) < size:
            self.more()
        part, self.rest = self.rest[:size], self.rest[size:]
        return part


def read_headers(stream: Stream) -> Headers:
    headers: Headers = {}
    for _ in range(MOST_HEADERS):
        line = stream.line()
        if not line:  # an empty line: the headers are over
            return headers
        name, colon, value = line.partition(":")
        if not colon or not NAME.fullmatch(name):
            refuse(400, f"this is not a header: {line[:20]!r}")
        name, value = name.lower(), value.strip(" \t")
        if name in headers:
            if name in ONLY_ONCE:
                refuse(400, f"{name} stands there twice")
            value = headers[name] + GLUE.get(name, ", ") + value
        headers[name] = value
    refuse(431, "too many headers")


def read_chunks(stream: Stream) -> Iterator[bytes]:
    """The body comes in pieces. In front of each one stands its length, and 0 ends it."""
    total = 0
    while True:
        digits = stream.line().partition(";")[0]
        if not re.fullmatch("[0-9a-fA-F]{1,8}", digits):
            refuse(400, "this is not the length of a chunk")
        size = int(digits, 16)
        total += size
        if total > LONGEST_BODY:
            refuse(413, "this is too much")
        if size == 0:
            break
        yield stream.exactly(size)
        if stream.line():
            refuse(400, "a chunk is longer than it says")
    read_headers(stream)  # a few more headers may follow at the end


def read_body(stream: Stream, headers: Headers) -> bytes:
    """There are two ways to say where a body ends. Never believe both at once."""
    length, coding = headers.get("content-length"), headers.get("transfer-encoding")
    if length is not None and coding is not None:
        refuse(400, "two ways to end: which one is true?")
    if coding is not None:
        if coding.lower() != "chunked":
            refuse(501, f"we do not know the coding {coding}")
        return b"".join(read_chunks(stream))
    if length is None:
        return b""
    if not re.fullmatch("[0-9]{1,15}", length):
        refuse(400, "this is not a length")
    if int(length) > LONGEST_BODY:
        refuse(413, "this is too much")
    return stream.exactly(int(length))


def read_request(stream: Stream) -> Request:
    first = stream.line()
    parts = first.split(" ")
    if len(parts) != 3 or not NAME.fullmatch(parts[0]) or parts[1][:1] != "/":
        refuse(400, f"this is not a request: {first[:20]!r}")
    method, target, version = parts
    if version != "HTTP/1.1":
        refuse(505, f"we do not speak {version[:20]}")
    headers = read_headers(stream)
    if "host" not in headers:
        refuse(400, "whom do you want to see? Host is missing")
    path, _, query = target.partition("?")
    return Request(method, path, query, headers, read_body(stream, headers))


# ----- Writing -----


def write_answer(answer: Answer, method: str, last: bool) -> Iterator[bytes]:
    """The answer as bytes, in as few pieces as possible."""
    status, body = HTTPStatus(answer.status), answer.body
    lines = [f"HTTP/1.1 {status} {status.phrase}", f"Date: {formatdate(usegmt=True)}"]
    lines += [f"{name}: {value}" for name, value in answer.headers]
    if last:
        lines.append("Connection: close")
    if not isinstance(body, bytes):
        lines.append("Transfer-Encoding: chunked")
    elif status not in (HTTPStatus.NO_CONTENT, HTTPStatus.NOT_MODIFIED):
        lines.append(f"Content-Length: {len(body)}")
    if any("\r" in line or "\n" in line for line in lines):
        raise ValueError("a header must not contain the end of a line")
    head = "\r\n".join([*lines, "", ""]).encode("latin-1")
    if method == "HEAD":
        yield head  # the same headers, but never a body
    elif isinstance(body, bytes):
        yield head + body
    else:
        yield head
        for piece in body:
            if piece:  # an empty chunk would be the end
                yield f"{len(piece):x}\r\n".encode() + piece + b"\r\n"
        yield b"0\r\n\r\n"


# ----- The server -----


def ask(handler: Handler, request: Request) -> Answer:
    """A mistake in our own program must not become a silence for the visitor."""
    try:
        return handler(request)
    except (OSError, EOFError):
        raise  # nobody is there any more
    except Exception:
        # The details are for us, and not for the visitor.
        log.exception("%s %s", request.method, request.path)
        return Answer(500, b"This is our mistake, and not yours\n")


def talk(connection: socket.socket, number: int, handler: Handler) -> None:
    """Answers one request after the other, until one of the two has had enough."""
    stream = Stream(connection)
    last = False
    while not last:
        stream.be_patient(PATIENCE)
        method = "GET"
        try:
            request = read_request(stream)
            request.connection = number
            method = request.method
            last = request.headers.get("connection", "").lower() == "close"
            answer = ask(handler, request)
        except Refused as refusal:
            # Where does the next message begin? Nobody knows any more, so we hang up.
            last = True
            answer = Answer(refusal.status, f"{refusal}\n".encode())
        connection.settimeout(PATIENCE)
        for piece in write_answer(answer, method, last):
            connection.sendall(piece)
    hang_up(connection)


def hang_up(connection: socket.socket) -> None:
    """Whoever leaves too quickly can destroy the last answer on its way (chapter 4.6)."""
    connection.shutdown(socket.SHUT_WR)
    connection.settimeout(1)
    for _ in range(100):
        if not connection.recv(65_536):
            break


class Server:
    """Opens the door, and gives every visitor a thread of their own (chapter 4.5)."""

    def __init__(
        self,
        handler: Handler,
        address: tuple[str, int] = ("127.0.0.1", 0),
        keys: ssl.SSLContext | None = None,
    ) -> None:
        self.handler, self.keys = handler, keys
        self.door = socket.create_server(address, backlog=128)
        self.address: tuple[str, int] = self.door.getsockname()[:2]
        self.numbers = itertools.count(1)
        self.languages = {"http/1.1": talk}  # two.py adds a second one

    def start(self) -> "Server":
        threading.Thread(target=self.serve, daemon=True).start()
        return self

    def serve(self) -> None:
        while True:
            connection, _ = self.door.accept()
            connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            visit = (connection, next(self.numbers))
            threading.Thread(target=self.visit, args=visit, daemon=True).start()

    def visit(self, connection: socket.socket, number: int) -> None:
        # Silent for too long, or gone without a word: this happens all the time.
        with contextlib.suppress(OSError, EOFError), connection:
            connection.settimeout(PATIENCE)
            if self.keys is None:
                talk(connection, number, self.handler)
                return
            with self.keys.wrap_socket(connection, server_side=True) as secret:
                language = secret.selected_alpn_protocol() or "http/1.1"
                self.languages[language](secret, number, self.handler)
