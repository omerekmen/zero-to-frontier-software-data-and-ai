"""One small server, built in three ways. Usage: servers.py processes|threads|loop PORT"""

import os
import signal
import socket
import sys
import time
from threading import Thread

import loop

FARES = {"Lisbon": (325, 95), "Madrid": (350, 110), "Porto": (300, 90)}  # in cents
DATABASE = 0.01  # seconds for one question to the database


def answer(question: bytes) -> bytes:
    """From b"Lisbon 6.4" to b"933"."""
    city, km = question.decode().split()
    start, per_km = FARES[city]
    return b"%d\n" % round(start + per_km * float(km))


def serve(connection: socket.socket) -> None:
    """Belongs to one visitor, and waits whenever the visitor waits."""
    with connection:
        while question := connection.recv(1000):
            time.sleep(DATABASE)
            connection.sendall(answer(question))


def with_processes(door: socket.socket) -> None:
    signal.signal(signal.SIGCHLD, signal.SIG_IGN)  # no zombies (chapter 4.3)
    while True:
        connection, _ = door.accept()
        if os.fork() == 0:
            door.close()  # only the parent opens the door
            serve(connection)
            os._exit(0)
        connection.close()  # the child has its own


def with_threads(door: socket.socket) -> None:
    while True:
        connection, _ = door.accept()
        Thread(target=serve, args=(connection,)).start()


async def serve_politely(connection: socket.socket) -> None:
    """The same work, but at every await, the thread belongs to the others."""
    with connection:
        while question := await loop.read(connection):
            await loop.pause(DATABASE)
            connection.sendall(answer(question))


async def open_door(door: socket.socket) -> None:
    while True:
        await loop.wait_for(door)
        connection, _ = door.accept()
        loop.ready.append(serve_politely(connection))


if __name__ == "__main__":
    kind, port = sys.argv[1], int(sys.argv[2])
    with socket.create_server(("localhost", port), backlog=4096) as door:
        match kind:
            case "processes":
                with_processes(door)
            case "threads":
                with_threads(door)
            case "loop":
                loop.run(open_door(door))
