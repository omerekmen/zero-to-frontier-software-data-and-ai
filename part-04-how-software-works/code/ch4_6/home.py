"""Two devices at home, and one address outside.

Needs Linux and the rights of the administrator: sudo python3.15 home.py"""

import contextlib
import socket
import sys
import time
from ipaddress import IPv4Address

from internet import Internet


def server() -> None:
    with socket.create_server(("", 8000)) as door:
        while True:
            connection, (address, port) = door.accept()
            print(f"the server sees        {address}:{port}", flush=True)
            connection.close()


def visitor(name: str) -> None:
    here = ("", 5000)  # both use the same port, and know nothing of each other
    with socket.create_connection(("server", 8000), 3, source_address=here) as line:
        address, port = line.getsockname()
        print(f"the {name:6} believes    {address}:{port}")
        line.recv(100)


def stranger(address: str) -> None:
    """Somebody out in the world wants to visit the phone."""
    try:
        socket.create_connection((address, 5000), timeout=3)
    except OSError as error:
        print(f"to {address:16}{type(error).__name__}: {error}")


def main() -> None:
    me = f"{sys.executable} {__file__}"
    with Internet() as world:
        there = world.server.start(f"{me} server")
        assert there.stdout
        time.sleep(1)
        for computer in (world.phone, world.laptop):
            print(computer.run(f"{me} {computer.name}"), end="")
            print(there.stdout.readline(), end="")
        print("\nthe table of the home router")
        for (inside, port), outside in world.home.table.items():
            who = f"{IPv4Address(inside)}:{int.from_bytes(port)}"
            print(f"    {who:20}  <->  port {int.from_bytes(outside)}")
        print("\na stranger wants to come in")
        for address in ("203.0.113.7", "192.168.1.20"):
            print(f"    {world.server.run(f'{me} {address}')}", end="")
        there.kill()


if __name__ == "__main__":
    with contextlib.suppress(KeyboardInterrupt):
        match sys.argv[1:]:
            case ["server"]:
                server()
            case ["phone" | "laptop" as name]:
                visitor(name)
            case [address]:
                stranger(address)
            case _:
                main()
