"""A small internet on one computer.

The phone, the laptop and the server are real computers of Linux, each one in a network
namespace. The wires and the routers between them are objects of this program, and real
packets travel through them. Needs Linux and the rights of the administrator."""

import fcntl
import heapq
import itertools
import os
import select
import shlex
import shutil
import struct
import subprocess
import threading
import time
from collections.abc import Callable, Iterable
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
from typing import NamedTuple, Protocol, Self

ICMP, TCP, UDP = 1, 6, 17  # which language the content of a packet speaks
TOO_OLD, TOO_LARGE = (11, 0), (3, 4)  # reasons of a complaint
NO_NETWORK, NO_COMPUTER = (3, 0), (3, 1)


class Clock:
    """Does everything at the right moment."""

    def __init__(self) -> None:
        self.now = time.perf_counter()
        self.plan: list[tuple[float, int, Callable[[], None]]] = []
        self.tickets = itertools.count()
        self.computers: dict[int, Computer] = {}
        self.running = True

    def later(self, seconds: float, action: Callable[[], None]) -> None:
        heapq.heappush(self.plan, (self.now + seconds, next(self.tickets), action))

    def run(self) -> None:
        while self.running:
            rest = self.plan[0][0] - time.perf_counter() if self.plan else 0.1
            for end in select.select(self.computers, [], [], max(0, rest))[0]:
                computer, packet = self.computers[end], os.read(end, 65536)
                self.now = time.perf_counter()
                computer.wires[0].carry(packet, computer)
            while self.plan and self.plan[0][0] <= time.perf_counter():
                self.now, _, action = heapq.heappop(self.plan)
                action()


clock = Clock()

# ----- Packets are only rows of bytes -----


def checksum(data: bytes | bytearray) -> bytes:
    """Adds up all pairs of bytes, brings back what is too much, and turns every bit."""
    data = data + bytes(len(data) % 2)
    total = sum(struct.unpack(f"!{len(data) // 2}H", data))
    while total > 0xFFFF:
        total = (total >> 16) + (total & 0xFFFF)
    return (0xFFFF - total).to_bytes(2)


def change(packet: bytes, *changes: tuple[int, bytes]) -> bytes:
    """Puts new bytes at some places, and then writes the checksums anew."""
    new = bytearray(packet)
    for place, value in changes:
        new[place : place + len(value)] = value
    new[10:12] = bytes(2)
    new[10:12] = checksum(new[:20])
    protocol = new[9]
    place = {ICMP: 22, TCP: 36, UDP: 26}[protocol]
    new[place : place + 2] = bytes(2)
    # TCP and UDP also protect the two addresses, the protocol and the length
    more = new[12:20] + struct.pack("!HH", protocol, len(new) - 20)
    new[place : place + 2] = checksum(new[20:] if protocol == ICMP else more + new[20:])
    return bytes(new)


# ----- Wires -----


class Node(Protocol):
    name: str
    wires: list["Wire"]

    def receive(self, packet: bytes, wire: "Wire") -> None: ...


class Wire:
    """Carries packets between two ends: a little later, and sometimes never."""

    def __init__(self, one: Node, other: Node, ms: float, mbit: float = 1000) -> None:
        self.one, self.other = one, other
        self.length = ms / 1000  # seconds from one end to the other
        self.width = 1e6 * mbit  # bits per second
        self.room = 0.05  # so many seconds of work may wait in front of the wire
        self.free_at = {one.name: 0.0, other.name: 0.0}  # each direction for itself
        self.largest = 1500  # bytes
        self.cut = False
        self.loses: Callable[[bytes], bool] = lambda packet: False
        self.watch: Callable[[Node, bytes, bool], None] | None = None
        one.wires.append(self)
        other.wires.append(self)

    def far_end(self, node: Node) -> Node:
        return self.other if node is self.one else self.one

    def carry(self, packet: bytes, sender: Node) -> None:
        begins = max(clock.now, self.free_at[sender.name])  # others are waiting, too
        full = begins - clock.now > self.room or len(packet) > self.largest
        lost = self.cut or full or self.loses(packet)
        if self.watch:
            self.watch(sender, packet, lost)
        if lost:
            return
        ends = begins + 8 * len(packet) / self.width  # a wide wire is quicker here
        arrives = ends + self.length  # and a short wire here
        self.free_at[sender.name] = ends
        receiver = self.far_end(sender)
        clock.later(arrives - clock.now, lambda: receiver.receive(packet, self))


# ----- Routers -----


class Route(NamedTuple):
    wire: Wire | None  # where to send the packet. None: this network is here
    chain: list[str]  # the names of all routers on the way


class Router:
    """Looks at the address of a packet, and hands it to the next one. Nothing else."""

    def __init__(self, name: str, address: str, *networks: str) -> None:
        self.name, self.address = name, IPv4Address(address)
        self.networks = [IPv4Network(network) for network in networks]
        self.routes: dict[IPv4Network, Route] = {}
        self.wires: list[Wire] = []
        self.silent = False  # some routers never complain

    def look_up(self, address: IPv4Address) -> Route | None:
        """Several entries can fit. The longest one wins, because it says the most."""
        fitting = [network for network in self.routes if address in network]
        if not fitting:
            return None
        return self.routes[max(fitting, key=lambda network: network.prefixlen)]

    def believes(self, network: IPv4Network, chain: list[str]) -> bool:
        return True  # whatever a neighbour tells (exercise 12)

    def receive(self, packet: bytes, wire: Wire) -> None:
        target, steps_left = IPv4Address(packet[16:20]), packet[8]
        route = self.look_up(target)
        if target == self.address:
            self.answer(packet)
        elif steps_left <= 1:
            self.complain(packet, TOO_OLD)
        elif route is None:
            self.complain(packet, NO_NETWORK)
        elif route.wire is None:
            self.complain(packet, NO_COMPUTER)
        elif len(packet) > route.wire.largest:
            self.complain(packet, TOO_LARGE, route.wire.largest)
        else:
            self.send(change(packet, (8, bytes([steps_left - 1]))), route.wire)

    def send(self, packet: bytes, wire: Wire) -> None:
        wire.carry(packet, self)

    def answer(self, packet: bytes) -> None:
        """Somebody has asked with `ping` whether we are there."""
        if packet[9] == ICMP and packet[20] == 8:
            to_sender = (12, self.address.packed), (16, packet[12:16])
            self.reply(change(packet, (8, bytes([64])), *to_sender, (20, bytes(1))))

    def complain(self, packet: bytes, reason: tuple[int, int], limit: int = 0) -> None:
        """Tells the sender why its packet cannot arrive."""
        if self.silent or (packet[9] == ICMP and packet[20] != 8):
            return  # never complain about a complaint
        quote = packet[:28]
        content = bytes(reason) + bytes(4) + limit.to_bytes(2) + quote
        header = struct.pack("!BxHxxxxBBxx", 0x45, 20 + len(content), 64, ICMP)
        header += self.address.packed + packet[12:16]
        self.reply(change(header + content))

    def reply(self, packet: bytes) -> None:
        route = self.look_up(IPv4Address(packet[16:20]))
        if route and route.wire:
            self.send(packet, route.wire)


class HomeRouter(Router):
    """Hides a whole home behind a single address."""

    def __init__(self, name: str, inside: str, outside: str) -> None:
        super().__init__(name, inside)
        self.outside = IPv4Address(outside).packed
        self.table: dict[tuple[bytes, bytes], bytes] = {}  # who inside: port outside
        self.ports = itertools.count(40000)

    def send(self, packet: bytes, wire: Wire) -> None:
        if wire is self.wires[-1]:  # out into the world
            place = 24 if packet[9] == ICMP else 20  # where the port of the sender is
            who = packet[12:16], packet[place : place + 2]
            if who not in self.table:
                self.table[who] = next(self.ports).to_bytes(2)
            packet = change(packet, (12, self.outside), (place, self.table[who]))
        super().send(packet, wire)

    def receive(self, packet: bytes, wire: Wire) -> None:
        if packet[16:20] != self.outside:
            super().receive(packet, wire)
            return
        place = 24 if packet[9] == ICMP else 22  # where the port of the receiver is
        quotes = packet[9] == ICMP and packet[20] != 0  # a complaint quotes our packet
        if quotes:
            place = 52 if packet[37] == ICMP else 48
        for (address, port), port_outside in self.table.items():
            if port_outside == packet[place : place + 2]:
                quoted = [(40, address)] if quotes else []
                packet = change(packet, (16, address), (place, port), *quoted)
                super().receive(packet, wire)
                return
        # Nobody at home has asked for this packet. It ends here, without a word.


def gossip(routers: Iterable[Router]) -> None:
    """Every router tells its neighbours which networks it can reach, and through whom.
    This goes on until nobody hears anything new. The shortest chain wins."""
    tables: dict[str, dict[IPv4Network, Route]] = {}
    for router in routers:
        fixed = {n: r for n, r in router.routes.items() if not r.chain}
        here = {network: Route(None, [router.name]) for network in router.networks}
        tables[router.name] = here | fixed
    news = True
    while news:
        news = False
        for router, wire in [(r, w) for r in routers for w in r.wires if not w.cut]:
            neighbour = wire.far_end(router)
            if not isinstance(neighbour, Router) or neighbour.name not in tables:
                continue
            table = tables[neighbour.name]
            for network, route in tables[router.name].items():
                if not route.chain or neighbour.name in route.chain:
                    continue  # only for us, or the way would lead in a circle
                chain = [neighbour.name, *route.chain]
                shorter = network not in table or len(chain) < len(table[network].chain)
                if shorter and neighbour.believes(network, chain):
                    table[network] = Route(wire, chain)
                    news = True
    for router in routers:
        router.routes = tables[router.name]


# ----- Computers -----


def shell(command: str) -> None:
    subprocess.run(shlex.split(command), check=True)


class Computer:
    """A real computer of Linux, with one end of a wire."""

    kind = 0x1001  # its wire carries packets of IP

    def __init__(
        self, name: str, address: str, gateway: str, names: dict[str, str]
    ) -> None:
        self.name, self.address = name, IPv4Address(address)
        self.wires: list[Wire] = []
        self.remove()
        shell(f"ip netns add {name}")
        self.end = os.open("/dev/net/tun", os.O_RDWR)
        request = struct.pack("16sH22x", name.encode(), self.kind)
        fcntl.ioctl(self.end, 0x400454CA, request)  # a new wire, and we hold its end
        shell(f"ip link set {name} netns {name}")
        shell(f"ip -n {name} address add {address}/24 dev {name}")
        shell(f"ip -n {name} link set {name} up")
        shell(f"ip -n {name} link set lo up")
        shell(f"ip -n {name} route add default via {gateway}")
        folder = Path("/etc/netns", name)
        folder.mkdir(parents=True)
        lines = [f"{address} {name}\n" for name, address in names.items()]
        folder.joinpath("hosts").write_text("127.0.0.1 localhost\n" + "".join(lines))
        clock.computers[self.end] = self

    def remove(self) -> None:
        shutil.rmtree(Path("/etc/netns", self.name), ignore_errors=True)
        subprocess.run(
            f"ip netns delete {self.name} 2> /dev/null", shell=True, check=False
        )

    def configure(self, name: str, value: object) -> None:
        """Changes a setting of its kernel."""
        shell(f"ip netns exec {self.name} sysctl -qw '{name}={value}'")

    def receive(self, packet: bytes, wire: Wire) -> None:
        os.write(self.end, packet)

    def start(self, command: str) -> subprocess.Popen[str]:
        """Starts a program on this computer."""
        words = ["ip", "netns", "exec", self.name, *shlex.split(command)]
        pipe, both = subprocess.PIPE, subprocess.STDOUT
        return subprocess.Popen(words, stdin=pipe, stdout=pipe, stderr=both, text=True)

    def run(self, command: str) -> str:
        """Runs a program on this computer, and returns what it says."""
        return self.start(command).communicate()[0]


class World:
    """Computers, wires and routers. They run as long as the `with` block lasts."""

    def __enter__(self) -> Self:
        self.thread = threading.Thread(target=clock.run)
        self.thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        clock.running = False
        self.thread.join()
        for computer in clock.computers.values():
            computer.remove()


class Pair(World):
    """The phone and the server, with a single wire between them."""

    def __init__(self, ms: float, mbit: float = 1000) -> None:
        names = {"phone": "10.0.0.2", "server": "10.0.0.1"}
        self.phone = Computer("phone", "10.0.0.2", "10.0.0.1", names)
        self.server = Computer("server", "10.0.0.1", "10.0.0.2", names)
        self.wire = Wire(self.phone, self.server, ms, mbit)


class Internet(World):
    """The map: a home in Lisbon, a data centre near Paris, and two ways between them."""

    def __init__(self) -> None:
        self.home = HomeRouter("home", "192.168.1.1", "203.0.113.7")
        self.lisbon = Router("lisbon", "203.0.113.1", "203.0.113.0/24")
        self.madrid = Router("madrid", "192.0.2.1", "192.0.2.1/32")
        self.paris = Router("paris", "192.0.2.2", "192.0.2.2/32")
        self.porto = Router("porto", "192.0.2.3", "192.0.2.3/32")
        self.london = Router("london", "192.0.2.4", "192.0.2.4/32")
        self.centre = Router("centre", "198.51.100.1", "198.51.100.0/24")
        self.routers = [self.lisbon, self.madrid, self.paris, self.porto]
        self.routers += [self.london, self.centre]
        names = {r.name: str(r.address) for r in [self.home, *self.routers]}
        names["server"] = "198.51.100.10"
        self.phone = Computer("phone", "192.168.1.20", "192.168.1.1", names)
        self.laptop = Computer("laptop", "192.168.1.30", "192.168.1.1", names)
        self.server = Computer("server", "198.51.100.10", "198.51.100.1", names)
        self.wifi = self.plug_in(self.phone, self.home, ms=1)
        self.plug_in(self.laptop, self.home, ms=1)
        self.plug_in(self.server, self.centre, ms=0)
        self.access = Wire(self.lisbon, self.home, ms=2)
        Wire(self.lisbon, self.madrid, ms=6)
        self.pyrenees = Wire(self.madrid, self.paris, ms=10)
        self.entrance = Wire(self.paris, self.centre, ms=1)
        Wire(self.lisbon, self.porto, ms=3)
        Wire(self.porto, self.london, ms=12)
        Wire(self.london, self.paris, ms=4)
        self.home.routes[IPv4Network("0.0.0.0/0")] = Route(self.access, [])
        self.lisbon.routes[IPv4Network("203.0.113.7/32")] = Route(self.access, [])
        gossip(self.routers)

    def plug_in(self, computer: Computer, router: Router, ms: float) -> Wire:
        wire = Wire(computer, router, ms)
        router.routes[IPv4Network(f"{computer.address}/32")] = Route(wire, [])
        return wire


if __name__ == "__main__":
    with Internet():
        print("The small internet is running. Open another terminal, and sit down at")
        print("the phone, the laptop or the server: sudo ip netns exec phone bash")
        input("Enter ends it. ")
