"""How quick is a wide wire that loses a packet now and then? Takes four minutes.

Needs Linux and the rights of the administrator: sudo python3.15 lossy.py"""

import csv
import random
import socket
import sys
import time
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path

from internet import Pair

LOSSES = [0, 0.01, 0.03, 0.1, 0.3, 1, 3]  # percent
METHODS = ["cubic", "bbr"]
WARM_UP, SECONDS = 5, 10


def server() -> None:
    """Sends as much as it can, with the method that the visitor wants."""
    with socket.create_server(("", 8000)) as door:
        while True:
            line, _ = door.accept()
            with line, suppress(OSError):
                method = line.recv(100)
                line.setsockopt(socket.IPPROTO_TCP, socket.TCP_CONGESTION, method)
                while True:
                    line.sendall(bytes(100_000))


def phone(method: str) -> None:
    with socket.create_connection(("server", 8000)) as line:
        line.sendall(method.encode())
        start, received = time.perf_counter(), 0
        while (now := time.perf_counter()) < start + WARM_UP + SECONDS:
            data = line.recv(1_000_000)
            received += len(data) if now > start + WARM_UP else 0
    print(f"{8 * received / SECONDS / 1e6:.2f}")


def bad_luck(percent: float) -> Callable[[bytes], bool]:
    chance = random.Random(46)
    return lambda packet: chance.random() < percent / 100


def main() -> None:
    me = f"{sys.executable} {__file__}"
    rows = []
    with Pair(ms=20, mbit=100) as world:
        world.server.configure("net.ipv4.tcp_no_metrics_save", 1)
        there = world.server.start(f"{me} server")
        time.sleep(1)
        print("lost packets" + "".join(f"{method:>12}" for method in METHODS))
        for loss in LOSSES:
            world.wire.loses = bad_luck(loss)
            speeds = [float(world.phone.run(f"{me} {method}")) for method in METHODS]
            print(f"{loss:10} %" + "".join(f"{speed:7.1f} Mbit" for speed in speeds))
            rows.append([loss, *speeds])
        there.kill()
    with Path("lossy.csv").open("w", newline="") as file:
        csv.writer(file).writerows([["loss", *METHODS], *rows])


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["server"]:
            server()
        case [method]:
            phone(method)
        case _:
            main()
