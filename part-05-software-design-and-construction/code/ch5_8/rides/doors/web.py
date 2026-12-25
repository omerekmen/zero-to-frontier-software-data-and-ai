"""The way from the network to a function. Only this file knows what a socket is."""

from collections.abc import Callable
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


@dataclass(frozen=True)
class Question:
    method: str
    path: str
    body: str = ""


@dataclass(frozen=True)
class Answer:
    status: int
    kind: str
    body: str


type Door = Callable[[Question], Answer]


def server(doors: dict[str, Door], port: int = 0) -> ThreadingHTTPServer:
    """Every question goes to the first door whose address fits."""

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode()
            question = Question(self.command, self.path, body)
            door = next(doors[start] for start in doors if self.path.startswith(start))
            answer = door(question)
            data = answer.body.encode()
            self.send_response(answer.status)
            self.send_header("Content-Type", f"{answer.kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        do_POST = do_GET

        def log_message(self, format: str, *args: object) -> None:
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
