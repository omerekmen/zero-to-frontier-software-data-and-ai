"""The road between two houses: a part answers questions from the network."""

import json
import sys
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any
from urllib.request import urlopen


class NoAnswer(Exception):
    """Nobody is at home, or nobody has answered in time."""


class Far:
    """Somebody who lives in another house. Every question goes over the road."""

    def __init__(self, port: int) -> None:
        self.address = f"http://127.0.0.1:{port}"

    def __getattr__(self, wish: str) -> Callable[..., Any]:
        def ask(*words: object) -> Any:
            try:
                question = json.dumps(words).encode()
                with urlopen(f"{self.address}/{wish}", question, timeout=2) as answer:
                    return json.load(answer)
            except OSError as error:
                raise NoAnswer(wish) from error

        return ask


def open_house(port: int, **wishes: Callable[..., object]) -> None:
    """Opens a front door. Only these wishes are heard, and one after the other."""

    class Door(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            words = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            status, answer = 200, b"null"
            try:
                answer = json.dumps(wishes[self.path[1:]](*words)).encode()
            except (LookupError, TypeError, ValueError, NoAnswer) as error:
                # One guest has bad luck, and the house stays open.
                status, answer = 500, json.dumps(repr(error)).encode()
            self.send_response(status)
            self.send_header("Content-Length", str(len(answer)))
            self.end_headers()
            self.wfile.write(answer)

        def log_message(self, format: str, *args: object) -> None:
            pass

    with HTTPServer(("127.0.0.1", port), Door) as house:
        print(house.server_port, flush=True)  # now we are open
        try:
            house.serve_forever()
        except KeyboardInterrupt:
            sys.exit()
