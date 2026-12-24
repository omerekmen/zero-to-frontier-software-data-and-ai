"""Reads the text file of a zone (RFC 1035, section 5), with one record on each line."""

import re
from dataclasses import dataclass, field
from pathlib import Path

from messages import Kind, Record


@dataclass
class Zone:
    """One page of the great book: all records that one owner looks after."""

    name: str = ""
    records: dict[str, dict[int, list[Record]]] = field(default_factory=dict)

    def add(self, record: Record) -> None:
        here = self.records.setdefault(record.name, {})
        here.setdefault(record.kind, []).append(record)

    def get(self, name: str, kind: int) -> list[Record]:
        return self.records.get(name, {}).get(kind, [])


def absolute(name: str, origin: str) -> str:
    """A name without a dot at its end is only the beginning of a name."""
    if name == "@":
        return origin
    if name.endswith("."):
        return name.lower()
    return f"{name}.".lower() if origin == "." else f"{name}.{origin}".lower()


def read_zone(text: str) -> Zone:
    zone = Zone()
    origin, ttl, name = ".", 3600, "@"
    for line in text.splitlines():
        words = re.findall(r'"[^"]*"|;.*|[^\s;]+', line)
        words = [word for word in words if word[0] != ";"]  # without the comment
        if not words:
            continue
        if words[0] == "$ORIGIN":
            origin = words[1]
            continue
        if words[0] == "$TTL":
            ttl = int(words[1])
            continue
        if not line[0].isspace():
            name = words.pop(0)
        own_ttl = int(words.pop(0)) if words[0].isdigit() else ttl
        if words[0] == "IN":  # the internet; nobody uses the other groups any more
            del words[0]
        kind = Kind[words.pop(0)]
        match kind:
            case Kind.NS | Kind.CNAME:
                words[0] = absolute(words[0], origin)
            case Kind.MX:
                words[1] = absolute(words[1], origin)
            case Kind.SOA:
                words[:2] = [absolute(word, origin) for word in words[:2]]
                zone.name = absolute(name, origin)
        zone.add(Record(absolute(name, origin), kind, own_ttl, " ".join(words)))
    if not zone.name:
        raise ValueError("a zone needs a record of the kind SOA")
    return zone


def load(path: Path) -> Zone:
    return read_zone(path.read_text())
