"""An order in two pieces takes 40 ms longer. Two good ideas get in each other's way."""

import socket
import time
from threading import Thread

ROUNDS = 50


def server(door: socket.socket) -> None:
    """Answers as soon as an order is complete: one line with the city, one with the km."""
    connection, _ = door.accept()
    with connection, connection.makefile("rb") as lines:
        while lines.readline() and lines.readline():
            connection.sendall(b"724 cents\n")


def ms_per_order(pieces: list[bytes], at_once: bool = False) -> float:
    with socket.create_server(("localhost", 0)) as door:
        Thread(target=server, args=(door,)).start()
        with socket.create_connection(door.getsockname()) as phone:
            phone.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, at_once)
            start = time.perf_counter()
            for _ in range(ROUNDS):
                for piece in pieces:
                    phone.sendall(piece)
                phone.recv(100)
            return 1000 * (time.perf_counter() - start) / ROUNDS


two, one = [b"Lisbon\n", b"4.2\n"], [b"Lisbon\n4.2\n"]
print(f"in two pieces                {ms_per_order(two):6.2f} ms for each order")
print(f"in two pieces, TCP_NODELAY   {ms_per_order(two, at_once=True):6.2f} ms")
print(f"in one piece                 {ms_per_order(one):6.2f} ms")
