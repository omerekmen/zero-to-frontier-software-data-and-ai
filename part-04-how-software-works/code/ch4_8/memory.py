"""The memory of a browser, by hand: the most important rules of RFC 9111."""

import re
from collections.abc import Callable
from dataclasses import dataclass

from client import Client, Reply
from rides_page import Page
from web import Server

DAY = 24 * 3600


@dataclass
class Note:
    reply: Reply
    since: float  # when did we hear this, or when was it confirmed?


def rules(reply: Reply) -> dict[str, str]:
    """Turns "public, max-age=60" into a dictionary."""
    parts = reply.headers.get("cache-control", "").lower().split(",")
    pairs = [part.strip().partition("=") for part in parts]
    return {name: value for name, _, value in pairs}


class Memory:
    def __init__(
        self,
        ask: Callable[[str, dict[str, str]], Reply],
        clock: Callable[[], float],
        shared: bool = False,
    ) -> None:
        self.ask, self.clock, self.shared = ask, clock, shared
        self.notes: dict[str, Note] = {}
        self.count = {"memory": 0, "unchanged": 0, "new": 0}

    def get(self, path: str, headers: dict[str, str] | None = None) -> Reply:
        note = self.notes.get(path)
        if note and self.is_fresh(note):
            self.count["memory"] += 1
            return note.reply  # nothing travels at all
        headers = dict(headers or {})
        if note and "etag" in note.reply.headers:
            headers["If-None-Match"] = note.reply.headers["etag"]
        reply = self.ask(path, headers)
        if reply.status == 304 and note:
            self.count["unchanged"] += 1
            note.since = self.clock()
            return note.reply  # only a few bytes have travelled
        self.count["new"] += 1
        if self.may_keep(reply):
            self.notes[path] = Note(reply, self.clock())
        return reply

    def is_fresh(self, note: Note) -> bool:
        said = rules(note.reply)
        age = self.clock() - note.since
        return "no-cache" not in said and age < int(said.get("max-age", 0))

    def may_keep(self, reply: Reply) -> bool:
        said = rules(reply)
        foreign = self.shared and "private" in said
        return reply.status == 200 and "no-store" not in said and not foreign


def visit(memory: Memory) -> None:
    """Loads the page and everything that it mentions, as a browser does."""
    page = memory.get("/").body.decode()
    for path in re.findall(r'(?:src|href)="(/[^"]+)"', page):
        memory.get(path)
    memory.get("/rides.json")  # this is what app.js does


if __name__ == "__main__":
    time = 0.0
    old, new = Page(), Page(more_style="h1 { color: green }")
    client = Client(Server(old).start().address)
    memory = Memory(lambda path, more: client.ask("GET", path, more), lambda: time)
    print("                    questions   unchanged   new   from memory   bytes")
    for name, moment, page in (
        ("the first visit", 0, old),
        ("a minute later", 60, old),
        ("a month later", 30 * DAY, old),
        ("a new stylesheet", 31 * DAY, new),
    ):
        if page is new:
            client = Client(Server(new).start().address)
        time = moment
        memory.count = dict.fromkeys(memory.count, 0)
        before = client.stream.received
        visit(memory)
        count = memory.count
        asked = count["unchanged"] + count["new"]
        print(
            f"{name:20}{asked:9}{count['unchanged']:12}{count['new']:6}"
            f"{count['memory']:14}{client.stream.received - before:8,}"
        )
