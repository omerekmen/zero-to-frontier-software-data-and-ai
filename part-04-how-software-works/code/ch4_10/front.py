"""One door for many houses. Every question goes to the program for which it is meant."""

import contextlib
import itertools
import socket
import time

from client import Reply, read_answer
from web import Answer, Refused, Request, Server, Stream

KNOCK, PATIENCE = 1.0, 2.0  # seconds to open the door, and to answer
REST = 5.0  # so long we leave a house alone if it did not open
TWICE_IS_FINE = {"GET", "HEAD", "OPTIONS", "PUT", "DELETE"}
# These lines are only for the next one on the way, and never for the one behind.
NEXT_ONE_ONLY = {
    "connection",
    "content-length",
    "keep-alive",
    "proxy-connection",
    "te",
    "trailer",
    "transfer-encoding",
    "upgrade",
}

type Address = tuple[str, int]


def rewrite(request: Request, visitor: str) -> bytes:
    """Never pass the bytes of a stranger on. Write down what you have understood."""
    named = request.headers.get("connection", "").lower().split(",")
    away = NEXT_ONE_ONLY | {name.strip() for name in named}
    headers = {
        name: value
        for name, value in request.headers.items()
        if name not in away and "_" not in name  # some apps read X_Name as X-Name
    }
    headers |= {  # our own lines come last, so nobody can replace them
        "host": request.headers["host"],
        "x-forwarded-for": visitor,
        "x-forwarded-proto": "http",
        "connection": "close",
        "content-length": str(len(request.body)),
    }
    method = "GET" if request.method == "HEAD" else request.method
    path = f"{request.path}?{request.query}" if request.query else request.path
    lines = [f"{method} {path} HTTP/1.1"]
    lines += [f"{name}: {value}" for name, value in headers.items()]
    return "\r\n".join([*lines, "", ""]).encode("latin-1") + request.body


def ask(line: socket.socket, letter: bytes) -> Reply:
    line.sendall(letter)
    stream = Stream(line)
    stream.be_patient(PATIENCE)
    return read_answer(stream, "GET")


def give_back(reply: Reply) -> Answer:
    away = NEXT_ONE_ONLY | {"date"}  # our server writes these itself
    lines = [
        (name, value)
        for name, values in reply.headers.items()
        for value in values.split("\n")  # each cookie has a line of its own
        if name not in away
    ]
    return Answer(reply.status, reply.body, lines)


class Front(Server):
    def __init__(self, houses: dict[str, list[Address]], address: Address) -> None:
        super().__init__(self.pass_on, address)
        self.houses = houses
        self.rests: dict[Address, float] = {}  # who did not open, and until when
        self.turns = itertools.count()
        self.visitors: dict[int, str] = {}

    def visit(self, connection: socket.socket, number: int) -> None:
        with contextlib.suppress(OSError):
            self.visitors[number] = connection.getpeername()[0]
            super().visit(connection, number)
        self.visitors.pop(number, None)

    def in_order(self, name: str) -> list[Address]:
        """Everybody has a turn. Whoever did not open lately comes last."""
        houses, now = self.houses[name], time.monotonic()
        first = next(self.turns) % len(houses)
        turn = houses[first:] + houses[:first]
        return sorted(turn, key=lambda house: self.rests.get(house, 0) > now)

    def pass_on(self, request: Request) -> Answer:
        name = request.headers["host"].partition(":")[0].lower()
        if name not in self.houses:
            return Answer(421, b"Nobody with this name lives here\n")
        letter = rewrite(request, self.visitors[request.connection])
        failure = Answer(502, b"Nobody opens\n")
        for house in self.in_order(name):
            try:
                line = socket.create_connection(house, KNOCK)
            except OSError:
                self.rests[house] = time.monotonic() + REST
                continue  # this house has not heard the question, so we ask the next one
            with line:
                try:
                    return give_back(ask(line, letter))
                except TimeoutError:
                    failure = Answer(504, b"The answer takes too long\n")
                except (OSError, EOFError, ValueError, Refused):
                    failure = Answer(502, b"The answer was cut off\n")
            if request.method not in TWICE_IS_FINE:
                break  # it has heard the question, and perhaps it has already obeyed
        return failure
