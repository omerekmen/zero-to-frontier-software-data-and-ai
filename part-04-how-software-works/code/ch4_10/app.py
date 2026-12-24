"""The app of Rides, as a program that somebody can replace while people ask questions.

Usage: python app.py NAME PORT, or python app.py NAME fd:3 if another program has opened the
door, and passes it on as its file number 3."""

import contextlib
import os
import signal
import socket
import sys
import threading
import time
from pathlib import Path

from web import Answer, Request, talk

LOADING, WORK = 0.5, 0.05  # seconds: to get ready, and for one question


def answer(request: Request) -> Answer:
    match request.method, request.path:
        case "GET", "/price":
            time.sleep(WORK)
            return Answer(200, f"9.33 from {NAME}\n".encode())
        case "GET", "/who":
            names = ("host", "x-forwarded-for", "x-forwarded-proto")
            seen = [f"{name}: {request.headers.get(name)}" for name in names]
            return Answer(200, "\n".join([NAME, *seen, ""]).encode())
        case "GET", "/slow":
            time.sleep(3)
            return Answer(200, b"at last\n")
        case "POST", "/crash":
            with Path(sys.argv[3]).open("a") as file:
                file.write(f"{NAME} has heard the order\n")
            os._exit(1)
        case "POST", _:
            return Answer(201, b"Your ride is ordered\n")
    return Answer(404, b"There is nothing here\n")


def visit(visitor: socket.socket) -> None:
    with contextlib.suppress(OSError, EOFError), visitor:  # some leave before the end
        talk(visitor, 0, answer)


def open_door(words: str) -> socket.socket:
    if words.startswith("fd:"):
        return socket.socket(fileno=int(words[3:]))
    return socket.create_server(("127.0.0.1", int(words)), backlog=128)


def main() -> None:
    leaving = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: leaving.set())
    time.sleep(LOADING)
    door = open_door(sys.argv[2])
    door.settimeout(0.05)
    print("ready", flush=True)
    while not leaving.is_set():
        try:
            visitor, _ = door.accept()
        except TimeoutError:
            continue  # nobody is there, so look again whether we should leave
        threading.Thread(target=visit, args=[visitor]).start()
    door.close()  # nobody new comes in
    # Python only ends when the last thread has given its answer.


if __name__ == "__main__":
    NAME = sys.argv[1]
    main()
