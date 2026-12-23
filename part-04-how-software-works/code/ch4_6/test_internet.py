"""Tests the routers and the switch without a real computer, so without any special rights."""

import heapq
import socket
import struct
from ipaddress import IPv4Address, IPv4Network

import pytest

import glued
import packet as example
from internet import (
    ICMP,
    UDP,
    HomeRouter,
    Route,
    Router,
    Wire,
    change,
    checksum,
    clock,
    gossip,
)


class Box:
    """Stands at the end of a wire, and keeps everything that arrives."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.wires: list[Wire] = []
        self.packets: list[bytes] = []

    def receive(self, packet: bytes, wire: Wire) -> None:
        self.packets.append(packet)


def everything_arrives() -> None:
    while clock.plan:
        clock.now, _, action = heapq.heappop(clock.plan)
        action()


def letter(source: str, target: str, port: int, steps: int = 64) -> bytes:
    addresses = IPv4Address(source).packed + IPv4Address(target).packed
    header = struct.pack("!BxHxxxxBBxx", 0x45, 30, steps, UDP) + addresses
    return change(header + struct.pack("!HHHxx", port, 9000, 10) + b"hi")


def test_checksum_of_a_real_packet() -> None:
    header = bytearray(example.PACKET[:20])
    header[10:12] = bytes(2)
    assert checksum(header) == example.PACKET[10:12]


def test_the_longest_entry_wins() -> None:
    router = Router("r", "192.0.2.1")
    for network in ("0.0.0.0/0", "10.0.0.0/8", "10.20.0.0/16", "10.20.5.64/26"):
        router.routes[IPv4Network(network)] = Route(None, [network])
    for address, network in (
        ("10.20.5.70", "10.20.5.64/26"),
        ("10.20.5.130", "10.20.0.0/16"),
        ("8.8.8.8", "0.0.0.0/0"),
    ):
        assert router.look_up(IPv4Address(address)) == Route(None, [network])


def test_gossip_finds_another_way() -> None:
    a, b, c, d = (Router(n, f"192.0.2.{i}") for i, n in enumerate("abcd", 1))
    goal = IPv4Network("198.51.100.0/24")
    d.networks.append(goal)
    short = Wire(a, d, ms=1)
    long = [Wire(a, b, ms=1), Wire(b, c, ms=1), Wire(c, d, ms=1)]
    gossip([a, b, c, d])
    assert a.routes[goal].chain == ["a", "d"]
    short.cut = True
    gossip([a, b, c, d])
    assert a.routes[goal].chain == ["a", "b", "c", "d"]
    long[1].cut = True
    gossip([a, b, c, d])
    assert goal not in a.routes


def test_a_packet_cannot_travel_for_ever() -> None:
    phone, router, other = (
        Box("phone"),
        Router("r", "192.0.2.1"),
        Router("s", "192.0.2.2"),
    )
    to_phone, between = Wire(phone, router, ms=1), Wire(router, other, ms=1)
    here, there = IPv4Network("10.0.0.2/32"), IPv4Network("0.0.0.0/0")
    router.routes = {here: Route(to_phone, []), there: Route(between, [])}
    other.routes = {there: Route(between, [])}  # sends everything back: a circle
    to_phone.carry(letter("10.0.0.2", "198.51.100.10", 5000), phone)
    everything_arrives()
    [complaint] = phone.packets
    assert complaint[9] == ICMP
    assert complaint[20:22] == bytes([11, 0])  # too many steps


def test_two_devices_behind_one_address() -> None:
    phone, laptop, world = Box("phone"), Box("laptop"), Box("world")
    home = HomeRouter("home", "192.168.1.1", "203.0.113.7")
    for box, address in ((phone, "192.168.1.20/32"), (laptop, "192.168.1.30/32")):
        home.routes[IPv4Network(address)] = Route(Wire(box, home, ms=1), [])
    outside = Wire(world, home, ms=1)
    home.routes[IPv4Network("0.0.0.0/0")] = Route(outside, [])
    for box, address in ((phone, "192.168.1.20"), (laptop, "192.168.1.30")):
        box.wires[0].carry(letter(address, "198.51.100.10", 5000), box)
    everything_arrives()
    sources = [packet[12:16] for packet in world.packets]
    assert sources == [home.outside, home.outside]
    ports = [packet[20:22] for packet in world.packets]
    assert ports[0] != ports[1]
    for port in reversed(ports):  # the answers
        server = IPv4Address("198.51.100.10").packed
        answer = (12, server), (16, home.outside), (22, port)
        outside.carry(change(world.packets[0], *answer), world)
    outside.carry(letter("198.51.100.10", "203.0.113.7", 8000), world)  # a stranger
    everything_arrives()
    for box, address in ((phone, "192.168.1.20"), (laptop, "192.168.1.30")):
        [arrived] = box.packets
        assert arrived[16:20] == IPv4Address(address).packed
        assert int.from_bytes(arrived[22:24]) == 5000


def test_a_message_that_comes_in_pieces() -> None:
    one, other = socket.socketpair()
    with one, other:
        for byte in b"\x00\x00\x00\x05hello":
            one.sendall(bytes([byte]))
        assert glued.receive(other) == b"hello"
        one.sendall(b"\xff\xff\xff\xff")
        with pytest.raises(ValueError, match="No, thank you"):
            glued.receive(other)
        one.sendall(b"\x00\x00\x00\x05he")
        one.shutdown(socket.SHUT_WR)
        with pytest.raises(ConnectionError):
            glued.receive(other)
