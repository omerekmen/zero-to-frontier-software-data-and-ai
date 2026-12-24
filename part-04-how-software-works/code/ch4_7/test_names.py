"""Tests for the messages, the zones, the name server and the resolver."""

import random
from collections.abc import Callable
from dataclasses import replace

import pytest

import messages
from ask import fits
from messages import Code, Kind, Message, Record
from name_server import answer
from resolver import Resolver
from world import HERE, SERVERS
from zones import load, read_zone

ZONES = {
    address: [load(HERE / f"{zone}.zone") for zone in zones]
    for address, _, zones in SERVERS
}


class Clock:
    """A clock that only moves when we want it."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def on_paper(server: str, name: str, kind: int) -> Message:
    """Asks a name server without a network, but with real bytes."""
    question = messages.read(messages.write(Message(7, name, kind)))
    return messages.read(messages.write(answer(ZONES[server], question)))


def test_a_message_survives_the_way_through_bytes() -> None:
    records = [
        record
        for zones in ZONES.values()
        for zone in zones
        for kinds in zone.records.values()
        for same in kinds.values()
        for record in same
    ]
    records += [
        Record("rides.example.", Kind.TXT, 60, '"v=spf1 -all" "two texts"'),
        Record("rides.example.", Kind.AAAA, 60, "2001:db8::10"),
        Record("rides.example.", Kind.CAA, 60, '0 issue "letsencrypt.org"'),
    ]
    before = Message(1, "rides.example.", Kind.A, 0, records, room=1232)
    assert messages.read(messages.write(before)) == before


def test_a_pointer_must_lead_backwards() -> None:
    head = bytes.fromhex("0001 0000 0001 0000 0000 0000")
    with pytest.raises(ValueError, match="backwards"):
        messages.read(head + b"\xc0\x0c" + b"\0\1\0\1")  # it points to itself


def test_rubbish_is_refused_and_nothing_else_happens() -> None:
    dice = random.Random(47)
    good = messages.write(on_paper("127.0.0.3", "rides.example.", Kind.A))
    for _ in range(20_000):
        data = bytearray(good[: dice.randint(0, len(good))])
        for _ in range(min(3, len(data))):
            data[dice.randrange(len(data))] = dice.randrange(256)
        try:
            messages.read(bytes(data))
        except ValueError:
            pass


def test_a_missing_dot() -> None:
    zone = read_zone(
        "$ORIGIN rides.example.\n"
        "@ IN SOA ns1 hostmaster 1 1 1 1 1\n"
        "www IN CNAME rides.example\n"
    )
    www = zone.get("www.rides.example.", Kind.CNAME)
    assert www[0].value == "rides.example.rides.example."


@pytest.mark.parametrize(
    ("name", "kind", "code", "values", "questions"),
    [
        ("rides.example.", Kind.A, Code.NOERROR, ["198.51.100.10"], 3),
        (
            "www.rides.example.",
            Kind.A,
            Code.NOERROR,
            ["rides.example.", "198.51.100.10"],
            4,
        ),
        ("museum.test.", Kind.A, Code.NOERROR, ["127.0.0.7"], 3),
        ("rides.example.", Kind.AAAA, Code.NOERROR, [], 3),
        ("nobody.rides.example.", Kind.A, Code.NXDOMAIN, [], 3),
        ("nobody.", Kind.A, Code.NXDOMAIN, [], 1),
    ],
)
def test_the_way_from_the_root(
    name: str, kind: Kind, code: Code, values: list[str], questions: int
) -> None:
    resolver = Resolver(on_paper)
    found = resolver.find(name, kind)
    assert (found[0], [record.value for record in found[1]]) == (code, values)
    assert len(resolver.asked) == questions


def test_the_memory_ends() -> None:
    clock = Clock()
    resolver = Resolver(on_paper, clock)
    seen = []
    for clock.now in (0, 299, 301, 3601):  # api may be remembered for 300 seconds
        resolver.asked.clear()
        resolver.find("api.rides.example.", Kind.A)
        seen.append(len(resolver.asked))
    assert seen == [3, 0, 1, 1]


def test_a_server_may_only_speak_about_its_own_zone() -> None:
    def liar(server: str, name: str, kind: int) -> Message:
        reply = on_paper(server, name, kind)
        if server == "127.0.0.6":
            foreign = Record("rides.example.", Kind.A, 86400, "203.0.113.66")
            reply.answers.append(foreign)
            reply.additional.append(foreign)
        return reply

    resolver = Resolver(liar)
    resolver.find("houses.test.", Kind.A)
    assert resolver.find("rides.example.", Kind.A)[1][0].value == "198.51.100.10"


@pytest.mark.parametrize(
    "change",
    [
        lambda m: replace(m, number=m.number + 1),
        lambda m: replace(m, name="houses.test."),
        lambda m: replace(m, flags=0),
    ],
)
def test_only_the_answer_to_my_question_counts(
    change: Callable[[Message], Message],
) -> None:
    question = Message(7, "rides.example.", Kind.A)
    good = on_paper("127.0.0.5", "rides.example.", Kind.A)
    assert fits(question, good)
    assert not fits(question, change(good))


def test_two_zones_that_wait_for_each_other() -> None:
    """The servers of one zone have names in the other, and nobody knows an address."""

    def circle(server: str, name: str, kind: int) -> Message:
        zone, other = ("a.", "b.") if name.endswith("a.") else ("b.", "a.")
        sign = Record(zone, Kind.NS, 60, f"ns.{other}")
        return Message(7, name, kind, messages.ANSWER, authority=[sign])

    assert Resolver(circle).find("www.a.", Kind.A) == (Code.SERVFAIL, [])
