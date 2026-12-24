"""A small visitor for the web: one connection, and one question after the other."""

import socket
from typing import NamedTuple, Self

from web import PATIENCE, Headers, Stream, read_body, read_headers


class Reply(NamedTuple):
    status: int
    headers: Headers
    body: bytes


def write_request(method: str, path: str, headers: Headers, body: bytes = b"") -> bytes:
    lines = [f"{method} {path} HTTP/1.1"]
    lines += [f"{name}: {value}" for name, value in headers.items()]
    if body or method == "POST":
        lines.append(f"Content-Length: {len(body)}")
    return "\r\n".join([*lines, "", ""]).encode() + body


def read_answer(stream: Stream, method: str) -> Reply:
    version, status, *_ = stream.line().split(" ")
    if version != "HTTP/1.1":
        raise ValueError(f"this is not HTTP/1.1: {version[:20]}")
    headers = read_headers(stream)
    if method == "HEAD" or status in ("204", "304"):
        return Reply(int(status), headers, b"")  # these never have a body
    return Reply(int(status), headers, read_body(stream, headers))


class Client:
    def __init__(self, address: tuple[str, int], host: str = "localhost") -> None:
        self.connection = socket.create_connection(address, PATIENCE)
        self.stream, self.host = Stream(self.connection), host
        self.sent = 0  # bytes

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.connection.close()

    def ask(
        self,
        method: str,
        path: str,
        headers: Headers | None = None,
        body: bytes = b"",
    ) -> Reply:
        question = write_request(
            method, path, {"Host": self.host, **(headers or {})}, body
        )
        self.connection.sendall(question)
        self.sent += len(question)
        self.stream.be_patient(PATIENCE)
        return read_answer(self.stream, method)
