"""How long does it take to read the first question of a browser?"""

import http.client
import io
import socket
import sys
import time
from collections.abc import Callable
from pathlib import Path

from web import Stream, read_request

ROUNDS = 20_000
text = Path(sys.argv[1]).read_text().strip()
question = (text.replace("\n", "\r\n") + "\r\n\r\n").encode()


def measure(name: str, work: Callable[[], object]) -> None:
    begin = time.perf_counter()
    for _ in range(ROUNDS):
        work()
    print(f"{name:28}{1e9 * (time.perf_counter() - begin) / ROUNDS:8,.0f} ns")


def ours() -> None:
    stream.rest = question
    read_request(stream)


def library() -> None:
    file = io.BytesIO(question)
    file.readline()
    http.client.parse_headers(file)


stream = Stream(socket.socket())
measure("Python, http.client", library)
measure("Python, web.py", ours)
