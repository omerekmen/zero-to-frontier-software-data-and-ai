"""Ten positions of a driver, one every 20 ms. The fourth one gets lost on the way.

Needs Linux and the rights of the administrator: sudo python3.15 ten.py"""

import csv
import socket
import sys
import time
from pathlib import Path

from internet import Internet

UDP = socket.AF_INET, socket.SOCK_DGRAM
NUMBERS = range(1, 11)


def note(message: str) -> None:
    """Writes down how long a message has been on its way."""
    _, number, sent = message.split()
    print(number, 1000 * (time.perf_counter() - float(sent)), flush=True)


def listen() -> None:
    with socket.create_server(("", 9000)) as door, socket.socket(*UDP) as letterbox:
        letterbox.bind(("", 9000))
        connection, _ = door.accept()
        letterbox.settimeout(1)
        for _ in NUMBERS[1:]:  # one of them will never come
            note(letterbox.recv(1500).decode())
        for message in connection.makefile():
            note(message)


def send() -> None:
    with (
        socket.create_connection(("server", 9000)) as line,
        socket.socket(*UDP) as post,
    ):
        line.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)  # do not collect
        post.connect(("server", 9000))
        for way in (post, line):
            for number in NUMBERS:
                way.sendall(f"position {number} {time.perf_counter()}\n".encode())
                time.sleep(0.02)
            time.sleep(0.2)


def main() -> None:
    me = f"{sys.executable} {__file__}"
    unlucky = {17, 6}  # one packet of UDP, and one of TCP

    def loses(packet: bytes) -> bool:
        if b"position 4 " in packet and packet[9] in unlucky:
            unlucky.remove(packet[9])
            return True
        return False

    with Internet() as world:
        world.access.loses = loses
        there = world.server.start(f"{me} listen")
        time.sleep(1)
        world.phone.run(f"{me} send")
        lines = [line.split() for line in there.communicate()[0].splitlines()]
    print("message   " + "".join(f"{number:5}" for number in NUMBERS))
    rows = []
    for way, notes in (("UDP", lines[:9]), ("TCP", lines[9:])):
        ms = {int(number): float(time) for number, time in notes}
        print(
            way,
            "ms   ",
            "".join(f"{ms[n]:5.0f}" if n in ms else "    –" for n in NUMBERS),
        )
        rows += [[way, n, round(ms[n], 1) if n in ms else ""] for n in NUMBERS]
    with Path("ten.csv").open("w", newline="") as file:
        csv.writer(file).writerows([["way", "message", "ms"], *rows])


if __name__ == "__main__":
    {"listen": listen, "send": send}.get(sys.argv[-1], main)()
