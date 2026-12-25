"""The door to the world: requests come in, and JSON goes out."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

from .desk import Desk
from .shelf import Shelf


def answer(
    shelf: Shelf, desk: Desk, path: str, body: dict[str, Any]
) -> tuple[int, Any]:
    """The status and the answer to one request."""
    match path.strip("/").split("/"):
        case ["rides"]:
            return 201, {"ride": shelf.order(body["guest"], body["card"])}
        case ["rides", number, "finish"]:
            try:
                return 200, {
                    "cents": desk.finish(int(number), body["km"], body["hour"])
                }
            except LookupError as problem:
                return 404, {"problem": str(problem)}
    return 404, {"problem": "nobody lives here"}


def server(shelf: Shelf, desk: Desk, port: int = 0) -> HTTPServer:
    class Door(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            status, words = answer(shelf, desk, self.path, body)
            self.send_response(status)
            self.end_headers()
            self.wfile.write(json.dumps(words).encode())

        def log_message(self, *_: object) -> None: ...

    return HTTPServer(("127.0.0.1", port), Door)
