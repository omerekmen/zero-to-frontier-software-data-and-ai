"""How long does a page of a certain size need, when an answer takes 100 ms?

Needs Linux and the rights of the administrator: sudo python3.15 stairs.py"""

import csv
import socket
import sys
import time
from pathlib import Path

from internet import Pair

KB = [1, 2, 3, 4, 6, 8, 10, 12, 14, 15, 17, 20, 25, 30, 35, 40, 43, 44, 50, 60, 70, 80]
KB += [90, 100, 102, 120, 150, 180, 215, 220, 260, 320, 380, 440, 455, 540, 640, 760]
KB += [900, 920, 1000]


def server() -> None:
    """Whoever sends a number gets so many bytes."""
    with socket.create_server(("", 8000)) as door:
        door.setsockopt(socket.IPPROTO_TCP, socket.TCP_CONGESTION, b"cubic")
        while True:
            line, _ = door.accept()
            with line:
                line.sendall(bytes(int(line.recv(100))))


def phone() -> None:
    for size in KB:
        with socket.create_connection(("server", 8000)) as line:
            start, missing = time.perf_counter(), 1000 * size
            line.sendall(str(missing).encode())
            while missing:
                missing -= len(line.recv(1_000_000))
            print(size, round(1000 * (time.perf_counter() - start), 1))


def main() -> None:
    me = f"{sys.executable} {__file__}"
    with Pair(ms=50) as world:
        world.server.configure(
            "net.ipv4.tcp_no_metrics_save", 1
        )  # begin anew every time
        there = world.server.start(f"{me} server")
        time.sleep(1)
        rows = [line.split() for line in world.phone.run(f"{me} phone").splitlines()]
        there.kill()
    print("     KB       ms")
    for size, ms in rows:
        print(f"{size:>7}{float(ms):9.0f}")
    with Path("stairs.csv").open("w", newline="") as file:
        csv.writer(file).writerows([["kb", "ms"], *rows])


if __name__ == "__main__":
    {"server": server, "phone": phone}.get(sys.argv[-1], main)()
