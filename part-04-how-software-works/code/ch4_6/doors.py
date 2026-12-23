"""Seven doors, and what happens when somebody knocks. Takes two minutes.

Needs Linux and the rights of the administrator: sudo python3.15 doors.py"""

import socket
import sys
import time

from internet import Internet

DOORS = {
    "a program is waiting": ("198.51.100.10", 8000),
    "nobody is waiting": ("198.51.100.10", 8001),
    "waiting, but only at localhost": ("198.51.100.10", 8002),
    "a program that hangs": ("198.51.100.10", 8003),
    "a firewall that says nothing": ("198.51.100.10", 5432),
    "no such computer": ("198.51.100.99", 8000),
    "no such network": ("198.18.0.1", 8000),
}


def knock(address: str, port: int, limit: float | None) -> str:
    """Tries to order a ride, and tells how far it comes."""
    start = time.perf_counter()
    done = ""
    try:
        with socket.create_connection((address, port), timeout=limit) as line:
            done = f"connected after {1000 * (time.perf_counter() - start):.0f} ms, "
            line.sendall(b"Lisbon 4.2\n")
            line.recv(100)
            what = "answer"
    except OSError as error:
        what = f"{type(error).__name__}: {error.strerror or error}"
    seconds = time.perf_counter() - start
    after = f"{1000 * seconds:.0f} ms" if seconds < 10 else f"{seconds:.0f} s"
    return f"{done}{what} after {after}"


def server() -> None:
    with (
        socket.create_server(("", 8000)) as door,
        socket.create_server(("localhost", 8002)),
        socket.create_server(("", 8003)),  # nobody ever accepts a visitor here
    ):
        while True:
            line, _ = door.accept()
            with line:
                line.recv(100)
                line.sendall(b"724 cents\n")


def phone() -> None:
    for name, (address, port) in DOORS.items():
        print(f"{name:32}{knock(address, port, limit=3)}")
    firewall = DOORS["a firewall that says nothing"]
    print(f"{'the firewall, without a limit':32}{knock(*firewall, limit=None)}")


def main() -> None:
    me = f"{sys.executable} {__file__}"
    with Internet() as world:
        world.entrance.loses = lambda packet: packet[22:24] == (5432).to_bytes(2)
        there = world.server.start(f"{me} server")
        time.sleep(1)
        print(world.phone.run(f"{me} phone"), end="")
        there.kill()


if __name__ == "__main__":
    {"server": server, "phone": phone}.get(sys.argv[-1], main)()
