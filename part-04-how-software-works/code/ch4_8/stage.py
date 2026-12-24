"""Everything for a measurement: a server, a wire, and a real browser at its other end.

Needs Linux, Chrome, and the rights of the administrator."""

import tempfile
import time
from pathlib import Path
from typing import NamedTuple, Self

import two
from browser import Browser, Visitor
from keys import make_keys, server_keys
from web import Handler, Server
from wire import SERVER, Wire

NAMES = ("rides.example", "museum.test")
REPORT = """
new Promise((done) => setTimeout(() => done(
  ["navigation", "resource"].flatMap((kind) => performance.getEntriesByType(kind)).map(
    (e) => [new URL(e.name).pathname, e.nextHopProtocol, e.startTime, e.requestStart,
            e.responseStart, e.responseEnd, e.transferSize])), 300))
"""


class Loaded(NamedTuple):
    """What the browser tells about one file. All times are milliseconds."""

    path: str
    language: str
    wanted: float
    asked: float
    begins: float
    ends: float
    size: int


class Stage:
    def __init__(self, *flags: str) -> None:
        self.folder = tempfile.TemporaryDirectory()
        self.place = Path(self.folder.name)
        self.finger = make_keys(self.place, *NAMES)
        trust = f"--ignore-certificate-errors-spki-list={self.finger}"
        self.wire = Wire()
        names = dict.fromkeys(NAMES, SERVER)
        self.browser = self.wire.phone.do(Browser, trust, *flags, names=names)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.browser.__exit__()
        self.folder.cleanup()

    def open_server(self, handler: Handler, language: str = "http/1.1") -> str:
        """Starts one of our servers at the far end. Returns its address for a browser."""
        keys = server_keys(self.place, language)
        server = self.wire.server.do(Server, handler, (SERVER, 0), keys)
        server.languages["h2"] = two.talk
        server.start()
        return f"https://rides.example:{server.address[1]}"

    def load(self, visitor: Visitor, address: str) -> tuple[list[Loaded], float]:
        """Opens a page. Returns what has arrived when, and when something was to be seen."""
        visitor.open(address)
        files = [Loaded(*row) for row in visitor.run(REPORT)]
        paint = (
            "performance.getEntriesByName('first-contentful-paint')[0]?.startTime ?? 0"
        )
        return files, float(visitor.run(paint))

    def new_load(self, address: str) -> tuple[list[Loaded], float]:
        """The same for somebody who has never been there."""
        with Visitor(self.browser) as visitor:
            result = self.load(visitor, address)
        time.sleep(0.1)  # the old connections say goodbye
        return result
