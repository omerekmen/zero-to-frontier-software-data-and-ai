"""Small things work, and large things hang. One wire takes only packets of 1400 bytes.

Needs Linux and the rights of the administrator: sudo python3.15 too_large.py"""

import socket
import sys
import time
from contextlib import suppress
from threading import Thread

from internet import Internet

SMALL, LARGE = 500, 50_000


def serve(connection: socket.socket) -> None:
    with connection, suppress(OSError):  # some visitors leave early
        connection.sendall(bytes(int(connection.recv(100))))


def server() -> None:
    with socket.create_server(("", 8000)) as door:
        while True:
            Thread(target=serve, args=(door.accept()[0],)).start()


def phone(size: int) -> None:
    start = time.perf_counter()
    received = 0
    with socket.create_connection(("server", 8000), timeout=10) as connection:
        connection.sendall(str(size).encode())
        try:
            while received < size:
                received += len(connection.recv(100_000))
            print(f"{1000 * (time.perf_counter() - start):10.0f} ms")
        except TimeoutError:
            print(f"{'nothing':>10}")


def main() -> None:
    me = f"{sys.executable} {__file__}"
    with Internet() as world:
        there = world.server.start(f"{me} server")
        time.sleep(1)

        def visit(what: str) -> None:
            world.server.run("ip route flush cache")  # forget what you have learned
            answers = [world.phone.run(f"{me} {size}") for size in (SMALL, LARGE)]
            print(what.ljust(42), *(answer.rstrip() for answer in answers))

        print(" " * 42, f"{SMALL:7} bytes {LARGE:7} bytes")
        visit("all wires take 1500 bytes")
        world.pyrenees.largest = 1400
        visit("one takes 1400, and its router complains")
        for router in world.routers:
            router.silent = True
        visit("the same, but the router says nothing")
        world.server.configure("net.ipv4.tcp_mtu_probing", 1)
        visit("the server tries smaller packets by itself")
        there.kill()


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["server"]:
            server()
        case [size]:
            phone(int(size))
        case _:
            main()
