"""Two questions, typed by hand, and the two ways to say where an answer ends."""

import socket
from collections.abc import Iterator

from web import Answer, Request, Server

QUESTIONS = b"""\
GET /price HTTP/1.1
Host: rides.example

GET /search HTTP/1.1
Host: rides.example
Connection: close

"""


def search() -> Iterator[bytes]:
    """Nobody knows yet how long this answer will be."""
    yield b"We are looking for a car. "
    yield b"Ben comes in 4 minutes."


def handler(request: Request) -> Answer:
    if request.path == "/price":
        return Answer(200, "7.05 €".encode())
    return Answer(200, search())


def show(arrow: str, data: bytes) -> None:
    for line in data.splitlines(keepends=True):
        print(arrow, line.decode().replace("\r", "\\r").replace("\n", "\\n"))


server = Server(handler).start()
with socket.create_connection(server.address) as visitor:
    questions = QUESTIONS.replace(b"\n", b"\r\n")
    show(">", questions)
    visitor.sendall(questions)  # both at once, without waiting for the first answer
    with visitor.makefile("rb") as answers:
        show("<", answers.read())
