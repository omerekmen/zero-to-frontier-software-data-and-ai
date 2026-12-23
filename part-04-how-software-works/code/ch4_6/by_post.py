"""Sends one megabyte through the small internet: with our own cards, and with TCP.

Needs Linux and the rights of the administrator: sudo python3.15 by_post.py PROGRAM
The program is `post` from the folder postcards."""

import socket
import sys
import time

from internet import Internet
from lossy import bad_luck

SIZE = 1_000_000


def server() -> None:
    with socket.create_server(("", 8000)) as door:
        while True:
            line, _ = door.accept()
            with line:
                received = 0
                while received < SIZE:
                    received += len(line.recv(1_000_000))
                line.sendall(b"complete")


def phone() -> None:
    start = time.perf_counter()
    with socket.create_connection(("server", 8000)) as line:
        line.sendall(bytes(SIZE))
        line.recv(100)
    print(f"{time.perf_counter() - start:.2f} s")


def main(program: str) -> None:
    me = f"{sys.executable} {__file__}"
    with Internet() as world:
        there = world.server.start(f"{me} server")
        address = world.server.address
        for percent in (0, 2):
            world.pyrenees.loses = bad_luck(percent)
            print(f"{percent} percent of all packets get lost")
            receiver = world.server.start(f"{program} receive")
            time.sleep(0.5)
            time_and_cards, sent = world.phone.run(
                f"{program} send {address}"
            ).splitlines()
            arrived = receiver.communicate()[0].strip()
            print("    our cards ", time_and_cards)
            print("    the text  ", "is complete" if arrived == sent else "is damaged")
            print("    TCP       ", world.phone.run(f"{me} phone"), end="")
        there.kill()


if __name__ == "__main__":
    {"server": server, "phone": phone}.get(sys.argv[-1], lambda: main(sys.argv[-1]))()
