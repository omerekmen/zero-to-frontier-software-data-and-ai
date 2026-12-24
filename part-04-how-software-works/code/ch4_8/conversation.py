"""The same visit in HTTP/2: which frames travel, and how much do the headers weigh?"""

import socket
import tempfile
import time
from pathlib import Path

import two
from browser import Browser, Visitor
from client import write_request
from hpack import Header, Table, read_headers
from keys import make_keys, server_keys
from rides_page import Page
from web import Handler, Server

frames: list[tuple[str, two.Frame]] = []


def talk(connection: socket.socket, number: int, handler: Handler) -> None:
    visit = two.Talk(connection, number, handler)
    visit.watch = lambda arrow, frame: frames.append((arrow, frame))
    visit.run()


def text_size(headers: list[Header]) -> int:
    """How many bytes the same request would have in HTTP/1.1."""
    said = dict(headers)
    method, path = said.pop(":method"), said.pop(":path")
    said["host"] = said.pop(":authority")
    del said[":scheme"]
    return len(write_request(method, path, said))


with tempfile.TemporaryDirectory() as folder:
    finger = make_keys(Path(folder), "rides.example")
    server = Server(Page(), keys=server_keys(Path(folder), "h2"))
    server.languages["h2"] = talk
    port = server.start().address[1]
    flag = f"--ignore-certificate-errors-spki-list={finger}"
    names = {"rides.example": "127.0.0.1"}
    with Browser(flag, names=names) as browser, Visitor(browser) as visitor:
        visitor.open(f"https://rides.example:{port}/")
        time.sleep(0.5)

table = Table()
sizes = []
for arrow, frame in frames:
    note = ""
    if arrow == ">" and frame.kind == two.Kind.HEADERS:
        headers = read_headers(
            frame.content[5:], table
        )  # Chrome begins with a priority
        size = text_size(headers)
        sizes.append((size, len(frame.content)))
        note = f"{dict(headers)[':path']} ({size} bytes as text)"
    if len(sizes) <= 6:
        name = two.Kind(frame.kind).name
        print(
            f"{arrow} stream {frame.stream:2}  {name:14}{len(frame.content):6} bytes  {note}".rstrip()
        )
print("...")
print(
    f"{len(sizes)} requests: {sum(a for a, _ in sizes):,} bytes as text, "
    f"{sum(b for _, b in sizes):,} bytes in HTTP/2"
)
