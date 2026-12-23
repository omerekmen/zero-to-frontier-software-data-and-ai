"""Stands between the phone and the server, and prints every message that passes.

Start rides.py first, then this program, and open http://localhost:8001 in the browser."""

import contextlib
import socket
import threading


def pass_on(source: socket.socket, target: socket.socket, arrow: str) -> None:
    """Carries everything from one side to the other, and shows it on the way."""
    while data := source.recv(65536):
        for line in data.decode(errors="replace").splitlines():
            print(arrow, line)
        print(flush=True)
        target.sendall(data)
    with contextlib.suppress(OSError):  # the other side may have left before
        target.shutdown(socket.SHUT_WR)


with socket.create_server(("localhost", 8001)) as door:
    while True:
        phone, _ = door.accept()
        server = socket.create_connection(("localhost", 8000))
        for one, other, arrow in ((phone, server, ">"), (server, phone, "<")):
            threading.Thread(target=pass_on, args=(one, other, arrow)).start()
