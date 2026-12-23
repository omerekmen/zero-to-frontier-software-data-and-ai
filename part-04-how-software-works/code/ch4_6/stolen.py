"""A router in Porto claims a part of our network. Who gets the visitors?

Needs Linux and the rights of the administrator: sudo python3.15 stolen.py"""

import socket
import sys
import time
from ipaddress import IPv4Network

from internet import Computer, Internet, gossip


def server(greeting: str) -> None:
    with socket.create_server(("", 8000)) as door:
        while True:
            connection, _ = door.accept()
            with connection:
                connection.sendall(greeting.encode())


def phone() -> None:
    with socket.create_connection(("198.51.100.10", 8000), timeout=3) as connection:
        print(connection.recv(100).decode())


def main() -> None:
    me = f"{sys.executable} {__file__}"
    with Internet() as world:
        thief = Computer("thief", "198.51.100.10", "198.51.100.1", {})
        world.plug_in(thief, world.porto, ms=0)
        programs = [
            world.server.start(f"{me} server 'I am the server of Rides'"),
            thief.start(f"{me} server 'I am the server of Rides, really!'"),
        ]
        time.sleep(1)

        def look(what: str) -> None:
            gossip(world.routers)
            print(what)
            for network, (_, chain) in sorted(world.lisbon.routes.items()):
                if network.overlaps(IPv4Network("198.51.100.0/24")):
                    print(f"    {network!s:16} by {' > '.join(chain[1:])}")
            print(f"    198.51.100.10 says: {world.phone.run(f'{me} phone')}", end="")

        look("The table in Lisbon, and what the phone hears:")
        world.porto.networks.append(IPv4Network("198.51.100.0/25"))
        look("Porto claims one half of our network:")
        world.centre.networks.append(IPv4Network("198.51.100.0/26"))
        look("We claim a quarter of it, which is even more precise:")
        for program in programs:
            program.kill()


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["server", greeting]:
            server(greeting)
        case ["phone"]:
            phone()
        case _:
            main()
