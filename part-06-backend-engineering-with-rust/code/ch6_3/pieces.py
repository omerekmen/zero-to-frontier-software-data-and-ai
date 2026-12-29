"""A line brings signs, and no letters. In how many pieces does a letter arrive?

python pieces.py
"""

import socket
from collections.abc import Iterator
from contextlib import contextmanager
from threading import Thread
from time import sleep


@contextmanager
def line() -> Iterator[tuple[socket.socket, socket.socket]]:
    """A line between a phone and a house, both on this computer."""
    with socket.create_server(("127.0.0.1", 0)) as door:
        phone = socket.create_connection(door.getsockname())
        house, _ = door.accept()
        with phone, house:
            yield phone, house


def arrives(signs: int) -> list[int]:
    """Send so many signs in one go, and note how many of them each `recv` brings."""
    with line() as (phone, house):
        sender = Thread(target=phone.sendall, args=(signs * b"x",))
        sender.start()
        pieces: list[int] = []
        while sum(pieces) < signs:
            pieces.append(len(house.recv(65_536)))
        sender.join()
    return pieces


def ten_letters() -> list[int]:
    """Send ten letters of 200 signs, one after the other. The house is busy for a moment."""
    with line() as (phone, house):
        phone.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        for _ in range(10):
            phone.sendall(200 * b"x")
        sleep(0.05)
        return [len(house.recv(65_536))]


if __name__ == "__main__":
    for size in (200, 20_000, 200_000, 2_000_000):
        got = arrives(size)
        print(
            f"1 letter of {size:>9,} signs: {len(got):>3} piece{'s' if len(got) > 1 else ''}, "
            f"the smallest {min(got):,}, the largest {max(got):,}"
        )
    got = ten_letters()
    print(f"10 letters of     200 signs: {len(got):>3} piece, with {got[0]:,} signs")
