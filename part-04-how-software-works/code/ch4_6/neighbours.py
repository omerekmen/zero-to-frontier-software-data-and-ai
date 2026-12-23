"""Three computers at home, with cables to a switch that is made by hand.

Needs Linux and the rights of the administrator: sudo python3.15 neighbours.py"""

import time
from ipaddress import IPv4Address

from internet import Computer, Node, Wire, World, shell

EVERYBODY = b"\xff" * 6
ARP, IP = b"\x08\x06", b"\x08\x00"  # what is inside of a frame


class Ethernet(Computer):
    kind = 0x1002  # its wire carries frames


class Switch:
    """Learns who lives behind which door, and sends every frame only there."""

    def __init__(self) -> None:
        self.name = "switch"
        self.wires: list[Wire] = []
        self.doors: dict[bytes, Wire] = {}

    def receive(self, frame: bytes, wire: Wire) -> None:
        target, source = frame[:6], frame[6:12]
        self.doors[source] = wire  # whoever sends from there also lives there
        for door in [self.doors[target]] if target in self.doors else self.wires:
            if door is not wire:
                door.carry(frame, self)


class Home(World):
    def __init__(self) -> None:
        self.switch = Switch()
        self.cards = {EVERYBODY: "everybody"}  # the address of every network card
        self.computers: dict[str, Computer] = {}
        numbers = {"router": 1, "phone": 20, "laptop": 30}
        names = {name: f"192.168.1.{number}" for name, number in numbers.items()}
        for name, address in names.items():
            computer = Ethernet(name, address, "192.168.1.1", names)
            card = f"02:00:00:00:00:{numbers[name]:02}"
            shell(f"ip -n {name} link set {name} address {card}")
            self.cards[bytes.fromhex(card.replace(":", ""))] = name
            self.computers[name] = computer
            wire = Wire(computer, self.switch, ms=0)
            wire.watch = lambda sender, frame, _, name=name: self.note(
                sender, frame, name
            )

    def note(self, sender: Node, frame: bytes, door: str) -> None:
        if sender is self.switch or frame[12:14] not in (ARP, IP):
            return
        content = frame[14:]
        if frame[12:14] == IP:
            what = f"a packet for {IPv4Address(content[16:20])}"
        else:
            who, whom = IPv4Address(content[14:18]), IPv4Address(content[24:28])
            answer = f"{who} lives at {content[8:14].hex(':')}"
            what = answer if content[7] == 2 else f"Who has {whom}? Tell {who}"
        print(f"{door:7}to {self.cards[frame[:6]]:11}{what}")


with Home() as home:
    phone = home.computers["phone"]
    for address in ("198.51.100.10", "192.168.1.30"):
        print(f"$ ping -c 1 {address}")
        phone.run(f"ping -c 1 -W 1 {address}")
        time.sleep(0.1)
