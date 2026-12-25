"""The pipe. HTTP comes in, and HTTP goes out. What it means, others know."""

import json
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any
from urllib.parse import parse_qsl, urlsplit


@dataclass(frozen=True)
class Question:
    method: str
    path: str
    asked: Mapping[str, str] = field(default_factory=dict)  # behind the question mark
    headers: Mapping[str, str] = field(default_factory=dict)
    body: bytes = b""


@dataclass(frozen=True)
class Answer:
    status: int
    body: Any = None
    headers: Mapping[str, str] = field(default_factory=dict)


def serve(port: int, door: Callable[[Question], Answer]) -> None:
    class Web(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            address = urlsplit(self.path)
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            asked = dict(parse_qsl(address.query))
            headers = {name.title(): value for name, value in self.headers.items()}
            answer = door(Question(self.command, address.path, asked, headers, body))
            text = json.dumps(answer.body).encode()
            self.send_response(answer.status)
            says = {"Content-Type": "application/json", **answer.headers}
            for name, value in says.items():
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(text)))
            self.end_headers()
            self.wfile.write(text)

        do_POST = do_PUT = do_DELETE = do_GET

        def log_message(self, format: str, *args: object) -> None:
            pass

    with HTTPServer(("127.0.0.1", port), Web) as house:
        print(house.server_port, flush=True)  # now we are open
        try:
            house.serve_forever()
        except KeyboardInterrupt:
            sys.exit()
