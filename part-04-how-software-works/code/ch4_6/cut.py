"""What do two programs notice when the wire between them is cut? Takes 18 minutes.

Needs Linux and the rights of the administrator: sudo python3.15 cut.py"""

import socket
import sys
import time
from threading import Thread

import internet

LONGEST = 1_050  # seconds
KEEP_ALIVE = {socket.TCP_KEEPIDLE: 5, socket.TCP_KEEPINTVL: 2, socket.TCP_KEEPCNT: 3}


def server() -> None:
    """Tells for every message how long it has been on its way."""

    def read(connection: socket.socket) -> None:
        for line in connection.makefile():
            print(f"{time.perf_counter() - float(line):.1f}", flush=True)

    with socket.create_server(("", 8000)) as door:
        while True:
            Thread(target=read, args=(door.accept()[0],), daemon=True).start()


def until_an_error_comes(name: str, connection: socket.socket, sends: bool) -> None:
    start = time.perf_counter()
    if sends:
        connection.sendall(b"0\n")
    connection.settimeout(LONGEST)
    try:
        connection.recv(100)
    except OSError as error:
        seconds = time.perf_counter() - start
        what = "no error yet" if seconds >= LONGEST else error.strerror
        print(f"{name:32}{what} after {seconds:.0f} s", flush=True)


def phone() -> None:
    lines = [socket.create_connection(("server", 8000)) for _ in range(5)]
    input()  # now the wire is cut
    start = time.perf_counter()
    lines[0].sendall(f"{start}\n".encode())
    print(f"{1000 * (time.perf_counter() - start):.1f}", flush=True)
    input()  # now it is whole again
    lines[1].setsockopt(socket.IPPROTO_TCP, socket.TCP_USER_TIMEOUT, 10_000)
    lines[2].setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
    for option, value in KEEP_ALIVE.items():
        lines[2].setsockopt(socket.IPPROTO_TCP, option, value)
    input()  # now it is cut for ever
    for name, line, sends in (
        ("sends", lines[3], True),
        ("sends, with a limit of 10 s", lines[1], True),
        ("only waits", lines[4], False),
        ("only waits, with signs of life", lines[2], False),
    ):
        Thread(target=until_an_error_comes, args=(name, line, sends)).start()


def main() -> None:
    with internet.Internet() as world:
        me = f"{sys.executable} {__file__}"
        there = world.server.start(f"{me} server")
        time.sleep(1)
        here = world.phone.start(f"{me} phone")
        assert here.stdin and here.stdout and there.stdout
        time.sleep(1)
        print("The wire is cut for 10 seconds, and the phone sends a message.")
        world.access.cut = True
        print(file=here.stdin, flush=True)
        print(f"    sendall returns after {here.stdout.readline().strip()} ms")
        time.sleep(10)
        world.access.cut = False
        print(f"    the message arrives after {there.stdout.readline().strip()} s")
        print(file=here.stdin, flush=True)
        time.sleep(10)
        print("The wire is cut for ever. What does the phone notice?", flush=True)
        world.access.cut = True
        print(file=here.stdin, flush=True)
        for line in here.stdout:
            print(f"    {line.rstrip()}", flush=True)
        there.kill()


if __name__ == "__main__":
    {"phone": phone, "server": server}.get(sys.argv[-1], main)()
