"""What does the lock cost in trips? Measured over a line of 60 ms there and back.

Needs Linux, the rights of the administrator, and the wire of chapter 4.8."""

import contextlib
import socket
import ssl
import statistics
import tempfile
import threading
import time
from pathlib import Path

from wire import SERVER, Wire

from offices import Papers

ANSWER = b"HTTP/1.1 200 OK\r\nContent-Length: 4\r\n\r\n7.05"
TWO, THREE = ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3


def serve(door: socket.socket, keys: ssl.SSLContext | None) -> None:
    while True:
        connection, _ = door.accept()
        connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        with contextlib.suppress(OSError), connection:
            talk = (
                keys.wrap_socket(connection, server_side=True) if keys else connection
            )
            talk.recv(4096)
            talk.sendall(ANSWER)
            talk.recv(4096)


def visit(
    port: int, trust: ssl.SSLContext | None, old: ssl.SSLSession | None = None
) -> tuple[float, ssl.SSLSession | None]:
    """How long until the first byte of the answer? And what may we keep for next time?"""
    begin = time.perf_counter()
    with socket.create_connection((SERVER, port)) as wire:
        wire.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        if trust is None:
            wire.sendall(b"GET / HTTP/1.1\r\nHost: rides.example\r\n\r\n")
            wire.recv(4096)
            return time.perf_counter() - begin, None
        with trust.wrap_socket(
            wire, server_hostname="rides.example", session=old
        ) as talk:
            talk.sendall(b"GET / HTTP/1.1\r\nHost: rides.example\r\n\r\n")
            talk.recv(4096)
            return time.perf_counter() - begin, talk.session


def main(folder: Path) -> None:
    papers = Papers.new("rides.example")
    wire = Wire()
    print("60 ms there and back                    trips   first byte   packets")
    for name, version, known in (
        ("HTTP", None, False),
        ("HTTPS with TLS 1.2", TWO, False),
        ("HTTPS with TLS 1.2, a known visitor", TWO, True),
        ("HTTPS with TLS 1.3", THREE, False),
        ("HTTPS with TLS 1.3, a known visitor", THREE, True),
    ):
        keys = trust = None
        if version:
            keys, trust = papers.for_openssl(folder)
            trust.minimum_version = trust.maximum_version = version
        door = wire.server.do(socket.create_server, (SERVER, 0), backlog=16)
        threading.Thread(target=serve, args=(door, keys), daemon=True).start()
        port = door.getsockname()[1]
        wire.change()
        _, ticket = wire.phone.do(visit, port, trust)
        times, packets = [], []
        for _ in range(9):
            wire.change(ms=60)
            seconds, _ = wire.phone.do(visit, port, trust, ticket if known else None)
            times.append(seconds * 1000)
            time.sleep(0.2)
            packets.append(wire.packets)
        middle = statistics.median(times)
        print(
            f"{name:40}{middle / 60:5.1f}{middle:10.0f} ms{statistics.median(packets):10.0f}"
        )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        main(Path(folder))
