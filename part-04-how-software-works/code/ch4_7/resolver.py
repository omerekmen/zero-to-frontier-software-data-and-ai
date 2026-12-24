"""A resolver: it begins at the root, follows the signs, and remembers what it has seen."""

import threading
import time
from collections.abc import Callable
from dataclasses import replace

from ask import ask
from messages import ANSWER, AVAILABLE, DESIRED, Code, Kind, Message, Record
from name_server import is_under

ROOT = [Record(".", Kind.NS, 518400, "ns.root.")]
ROOT_ADDRESS = [Record("ns.root.", Kind.A, 518400, "127.0.0.2")]

type Key = tuple[str, int]  # a name and a kind
type Found = tuple[int, list[Record]]  # how it ended, and what there is
type Asker = Callable[[str, str, int], Message]
type Clock = Callable[[], float]


class Memory:
    """Remembers records, and that there are none, until their time is over."""

    def __init__(self, clock: Clock) -> None:
        self.clock = clock
        self.notes: dict[Key, tuple[float, int, list[Record]]] = {}

    def keep(self, key: Key, records: list[Record], ttl: int, code: int = 0) -> None:
        self.notes[key] = (self.clock() + ttl, code, records)

    def get(self, key: Key) -> Found | None:
        until, code, records = self.notes.get(key, (0.0, 0, []))
        left = until - self.clock()
        if left <= 0:
            return None
        return code, [replace(record, ttl=int(left)) for record in records]


class Resolver:
    def __init__(self, asker: Asker = ask, clock: Clock = time.monotonic) -> None:
        self.asker = asker
        self.memory = Memory(clock)
        self.asked: list[tuple[str, str, Message]] = []
        self.depth = 0
        self.lock = threading.Lock()

    def find(self, name: str, kind: int) -> Found:
        """All records on the way: first the aliases, and then the answer."""
        found: list[Record] = []
        for _ in range(8):
            code, records = self.look_up(name, kind)
            found += records
            if not records or records[-1].kind == kind:
                return code, found
            name = records[-1].value  # an alias: begin again with the other name
        return Code.SERVFAIL, []

    def look_up(self, name: str, kind: int) -> Found:
        """The records with this name, or its alias."""
        for wanted in (kind, Kind.CNAME):
            if note := self.memory.get((name, wanted)):
                return note
        zone, servers = self.nearest(name)
        for _ in range(20):
            reply = self.question(zone, servers, name, kind)
            if reply is None:
                break
            own = [r for r in reply.answers if r.name == name]
            for wanted in (kind, Kind.CNAME):
                if records := [r for r in own if r.kind == wanted]:
                    self.learn(records)
                    return reply.code, records
            signs = [r for r in reply.authority if r.kind == Kind.NS]
            if not signs:
                return self.nothing(reply, name, kind)
            below = signs[0].name
            closer = below != zone and is_under(below, zone) and is_under(name, below)
            if not closer:
                break
            self.learn(signs)
            for server in signs:
                self.learn([r for r in reply.additional if r.name == server.value])
            zone, servers = below, signs
        return Code.SERVFAIL, []

    def nearest(self, name: str) -> tuple[str, list[Record]]:
        """The lowest zone above this name whose servers we still know."""
        while name != ".":
            if (note := self.memory.get((name, Kind.NS))) and note[1]:
                return name, note[1]
            name = name.partition(".")[2] or "."
        return ".", ROOT

    def question(
        self, zone: str, servers: list[Record], name: str, kind: int
    ) -> Message | None:
        """Asks one server after the other, until one of them says something useful."""
        for server in servers:
            for record in self.address(server.value, zone):
                try:
                    reply = self.asker(record.value, name, kind)
                except OSError, ValueError:  # it is silent, or it talks rubbish
                    continue
                self.asked.append((record.value, zone, reply))
                if reply.code in (Code.NOERROR, Code.NXDOMAIN):
                    for records in (reply.answers, reply.additional):
                        # A server may only speak about its own zone.
                        records[:] = [r for r in records if is_under(r.name, zone)]
                    return reply
        return None

    def address(self, server: str, zone: str) -> list[Record]:
        if zone == ".":
            return ROOT_ADDRESS
        if note := self.memory.get((server, Kind.A)):
            return note[1]
        # The name of the server is itself a name. To find it, we begin once more, but not
        # if the way there leads through this same zone, and not for ever.
        if is_under(server, zone) or self.depth > 4:
            return []
        self.depth += 1
        try:
            return self.find(server, Kind.A)[1][-1:]
        finally:
            self.depth -= 1

    def learn(self, records: list[Record]) -> None:
        if records:
            key = records[0].name, records[0].kind
            self.memory.keep(key, records, min(r.ttl for r in records))

    def nothing(self, reply: Message, name: str, kind: int) -> Found:
        """Remember also that there is nothing, as long as the owner of the zone wants."""
        ttl = next((r.ttl for r in reply.authority if r.kind == Kind.SOA), 0)
        kinds = Kind if reply.code == Code.NXDOMAIN else [kind]
        for each in kinds:
            self.memory.keep((name, each), [], ttl, reply.code)
        return reply.code, []

    def reply(self, question: Message) -> Message:
        """The same for other computers: a question comes in, an answer goes out."""
        with self.lock:
            code, found = self.find(question.name, question.kind)
        flags = ANSWER | question.flags & DESIRED | AVAILABLE | code
        reply = Message(question.number, question.name, question.kind, flags, found)
        reply.room = question.room
        return reply
