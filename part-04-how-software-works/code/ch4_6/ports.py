"""How many connections can one computer open to the same door in a minute?

Needs Linux and the rights of the administrator: sudo python3.15 ports.py"""

import itertools
import socket
import sys
import time

from internet import Pair


def server() -> None:
    with socket.create_server(("", 8000), backlog=1000) as door:
        while True:
            door.accept()[0].recv(100)  # waits until the visitor has gone


def phone() -> None:
    """Opens a connection, closes it, and opens the next one, until it cannot any more."""
    for number in itertools.count():
        try:
            socket.create_connection(("server", 8000)).close()
        except OSError as error:
            print(f"after {number} connections: {error}")
            return


def main() -> None:
    me = f"{sys.executable} {__file__}"
    with Pair(ms=0) as world:
        first, last = world.phone.run("sysctl -n net.ipv4.ip_local_port_range").split()
        many = int(last) - int(first) + 1
        print(f"ports for our own connections: {first} to {last}, which is {many}")
        world.phone.configure("net.ipv4.ip_local_port_range", "40000 40099")
        print("now we allow only 100 of them")
        there = world.server.start(f"{me} server")
        time.sleep(1)
        print(world.phone.run(f"{me} phone"), end="")
        waiting = world.phone.run("ss -Htan state time-wait").splitlines()
        print(f"closed, but still waiting: {len(waiting)}")
        print(f"so with all ports: {many / 60:.0f} new connections per second")
        there.kill()


if __name__ == "__main__":
    {"server": server, "phone": phone}.get(sys.argv[-1], main)()
