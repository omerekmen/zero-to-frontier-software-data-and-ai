"""Shows every packet of a visit, as the phone sees them.

Needs Linux and the rights of the administrator: sudo python3.15 visit.py"""

import itertools
import socket
import struct
import sys
import time
from collections.abc import Callable

from internet import Internet, Node, clock, gossip

FLAGS = {2: "SYN", 1: "FIN", 4: "RST"}


class Recorder:
    """Writes down the packets of TCP that pass the Wi-Fi at home."""

    def __init__(self, world: Internet) -> None:
        self.lines: list[tuple[float, str]] = []
        self.first: dict[str, int] = {}  # both sides begin to count at a secret number
        world.wifi.watch = self.watch
        self.delay = world.wifi.length

    def watch(self, sender: Node, packet: bytes, lost: bool) -> None:
        who, other = (
            ("phone", "server") if sender.name == "phone" else ("server", "phone")
        )
        when = clock.now if who == "phone" else clock.now + self.delay
        number, confirmed, size, flags = struct.unpack("!IIBB", packet[24:34])
        text = packet[20 + 4 * (size >> 4) :]
        start = self.first.setdefault(who, number)
        what = [name for bit, name in FLAGS.items() if flags & bit]
        if text:
            what.append(f"bytes {number - start} to {number - start + len(text) - 1}")
        if flags & 16:
            what.append(f"ACK {confirmed - self.first[other]}")
        words = f'"{text.decode().strip()}"' if 0 < len(text) < 100 else ""
        self.lines.append((when, f"{who:8}{', '.join(what):30}{words}".rstrip()))

    def show(self) -> None:
        start = self.lines[0][0]
        for when, line in sorted(self.lines):
            print(f"{1000 * (when - start):6.1f} ms  {line}")


def server() -> None:
    """Answers "ride" with a price, and everything else with a map of 8 packets."""
    with socket.create_server(("", 8000)) as door:
        while True:
            line, _ = door.accept()
            with line:
                wish = line.recv(100)
                line.sendall(b"724 cents\n" if wish == b"ride\n" else bytes(8 * 1448))


def phone(wish: str) -> None:
    with socket.create_connection(("server", 8000), timeout=3) as line:
        line.sendall(f"{wish}\n".encode())
        while line.recv(100_000):
            pass


def loses_one(number: int) -> Callable[[bytes], bool]:
    """Bad luck for one of the full packets."""
    full = itertools.count(1)
    return lambda packet: len(packet) == 1500 and next(full) == number


def main() -> None:
    me = f"{sys.executable} {__file__}"
    with Internet() as world:
        there = world.server.start(f"{me} server")
        time.sleep(1)

        def record(title: str, wish: str) -> None:
            recorder = Recorder(world)
            world.phone.run(f"{me} {wish}")
            time.sleep(0.2)
            print(title)
            recorder.show()

        record("One question, one answer", "ride")
        world.entrance.loses = loses_one(3)
        record("\nA map of 8 packets, and one of them gets lost", "map")
        world.pyrenees.cut = True
        gossip(world.routers)
        world.entrance.loses = loses_one(6)
        record("\nFor exercise 7", "map")
        there.kill()


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["server"]:
            server()
        case [wish]:
            phone(wish)
        case _:
            main()
