"""A name server: it knows its own zones, and nothing else."""

import socket
import struct
import sys
import threading
import time
from collections.abc import Callable
from contextlib import suppress
from dataclasses import replace
from pathlib import Path

from messages import ANSWER, AUTHORITATIVE, DESIRED, Code, Kind, Message, read, write
from zones import Zone, load

PORT = 5300  # the real one is 53, but only the administrator may open it


def is_under(name: str, zone: str) -> bool:
    return zone == "." or name == zone or name.endswith("." + zone)


def answer(zones: list[Zone], question: Message) -> Message:
    """What a server says that holds these zones."""
    name, kind = question.name, question.kind
    reply = Message(question.number, name, kind, ANSWER | question.flags & DESIRED)
    reply.room = question.room
    mine = [zone for zone in zones if is_under(name, zone.name)]
    if not mine:
        reply.flags |= Code.REFUSED
        return reply
    zone = max(mine, key=lambda zone: len(zone.name))

    # Has a part of the zone been given to somebody else? Then say whom to ask.
    parts = name.split(".")
    for cut in range(len(parts) - 1, -1, -1):
        below = ".".join(parts[cut:])
        servers = zone.get(below, Kind.NS)
        if servers and len(below) > len(zone.name) and is_under(below, zone.name):
            reply.authority = [*servers]
            for server in servers:
                reply.additional += zone.get(server.value, Kind.A)
            return reply

    reply.flags |= AUTHORITATIVE
    here = zone.records.get(name, {})
    if kind in here:
        reply.answers = [*here[kind]]
    elif Kind.CNAME in here:
        reply.answers = [*here[Kind.CNAME]]
    else:
        start = zone.get(zone.name, Kind.SOA)[0]
        # The last number says how long you may remember that there is nothing.
        patience = int(start.value.split()[-1])
        reply.authority = [replace(start, ttl=min(start.ttl, patience))]
        if not any(is_under(other, name) for other in zone.records):
            reply.flags |= Code.NXDOMAIN
    return reply


class Door:
    """Waits for questions, with UDP and with TCP, and lets a function answer them."""

    def __init__(
        self,
        address: str,
        reply: Callable[[Message], Message],
        *,
        port: int = PORT,
        way: float = 0.0,
    ) -> None:
        # Our small world has no distances, so the server waits these seconds instead.
        self.way = way
        self.reply = reply
        self.heard: list[tuple[str, int]] = []
        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udp.bind((address, port))
        self.tcp = socket.create_server((address, port))
        self.open = True
        works = (self.serve_udp, self.serve_tcp)
        self.threads = [threading.Thread(target=work, daemon=True) for work in works]
        for thread in self.threads:
            thread.start()

    def handle(self, data: bytes, limit: int | None = None) -> bytes:
        try:
            question = read(data)
        except ValueError:
            return data[:2] + struct.pack(">5H", ANSWER | Code.FORMERR, 0, 0, 0, 0)
        self.heard.append((question.name, question.kind))
        time.sleep(self.way)
        return write(self.reply(question), limit or min(question.room, 1232))

    def serve_udp(self) -> None:
        self.udp.settimeout(0.1)
        while self.open:
            with suppress(TimeoutError):
                data, sender = self.udp.recvfrom(4096)
                # Never answer an answer, or two servers could talk for ever.
                if len(data) >= 12 and not data[2] & 0x80:
                    self.udp.sendto(self.handle(data), sender)

    def serve_tcp(self) -> None:
        self.tcp.settimeout(0.1)
        while self.open:
            with suppress(TimeoutError):
                line, _ = self.tcp.accept()
                line.settimeout(2)
                with line, line.makefile("rb") as stream:
                    # TCP has no borders, so the length comes first.
                    while size := stream.read(2):
                        data = self.handle(stream.read(int.from_bytes(size)), 65535)
                        line.sendall(struct.pack(">H", len(data)) + data)

    def close(self) -> None:
        self.open = False
        for thread in self.threads:
            thread.join()
        self.udp.close()
        self.tcp.close()


if __name__ == "__main__":
    own = [load(Path(file)) for file in sys.argv[2:]]
    Door(sys.argv[1], lambda question: answer(own, question))
    print("I answer for", ", ".join(zone.name for zone in own), "at", sys.argv[1], PORT)
