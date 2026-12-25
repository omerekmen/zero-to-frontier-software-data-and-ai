"""A bank for tests. It says yes to everything, and writes down what it has heard."""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from typing import Any

type Letters = list[tuple[str, Any]]


@contextmanager
def toy_bank(heard: Letters) -> Iterator[str]:
    class Counter(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            letter = self.rfile.read(int(self.headers["Content-Length"]))
            heard.append((self.path, json.loads(letter)))
            self.send_response(201)
            self.end_headers()

        def log_message(self, *_: object) -> None: ...

    bank = HTTPServer(("127.0.0.1", 0), Counter)
    Thread(target=bank.serve_forever, args=(0.01,), daemon=True).start()
    try:
        yield f"http://127.0.0.1:{bank.server_port}"
    finally:
        bank.shutdown()
        bank.server_close()
