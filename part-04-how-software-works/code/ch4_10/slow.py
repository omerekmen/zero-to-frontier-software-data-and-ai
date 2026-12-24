"""What slow visitors cost, without and with a server in front of the app.

Usage, as administrator: python slow.py FOLDER NGINX, with the programs that the compiler has
written, and with an unpacked image of nginx."""

import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

from client import Client
from wire import SERVER, Wire

APP, FRONT = 8000, 8080
SLOW, SPOON = 4, 10_000  # so many slow visitors, and so many bytes every 0.1 seconds
SETTINGS = f"""
daemon off;
error_log /dev/null;
events {{}}
http {{
    log_format times '$uri $request_time $upstream_response_time';
    access_log /tmp/times.log times;
    server {{
        listen {FRONT};
        location / {{ proxy_pass http://{SERVER}:{APP}; }}
    }}
}}
"""


def connect(port: int) -> socket.socket:
    line = socket.socket()
    line.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 2 * SPOON)
    line.connect((SERVER, port))
    return line


def read_slowly(line: socket.socket) -> None:
    line.sendall(
        b"GET /map HTTP/1.1\r\nHost: rides.example\r\nConnection: close\r\n\r\n"
    )
    while line.recv(SPOON):
        time.sleep(0.1)
    line.close()


def begin(words: list[str | Path]) -> subprocess.Popen[bytes]:
    return subprocess.Popen(words)


def main(programs: Path, root: Path) -> None:
    wire = Wire()
    wire.change(ms=60, mbit=100)
    root.joinpath("tmp/slow.conf").write_text(SETTINGS)
    log = root / "tmp/times.log"
    log.unlink(missing_ok=True)
    app: list[str | Path] = [programs / "rides", "pool", f"{SERVER}:{APP}", str(SLOW)]
    front: list[str | Path] = ["chroot", root, "nginx", "-c", "/tmp/slow.conf"]
    servers = [wire.server.do(begin, words) for words in (app, front)]
    time.sleep(1)
    for name, port in (
        ("without a server in front", APP),
        ("with nginx in front", FRONT),
    ):
        crowd = [
            threading.Thread(target=read_slowly, args=[wire.phone.do(connect, port)])
            for _ in range(SLOW)
        ]
        opened = time.perf_counter()
        for visitor in crowd:
            visitor.start()
        time.sleep(0.5)
        with wire.phone.do(Client, (SERVER, port), "rides.example") as ben:
            asked = time.perf_counter()
            answer = ben.ask("GET", "/price?city=Porto&km=2")
            waited = time.perf_counter() - asked
        assert answer.body == b"4.80\n"
        for visitor in crowd:
            visitor.join()
        print(f"{name}: Ben waits {waited:.2f} s", end=", ")
        print(f"and the map takes {time.perf_counter() - opened:.1f} s")
    for server in servers:
        server.terminate()
        server.wait()
    print("nginx has written down for whom it worked, and for how long:")
    lines = [line.split() for line in log.read_text().splitlines()]
    for path in ("/map", "/price"):
        visitor, app = (
            max(float(line[column]) for line in lines if line[0] == path)
            for column in (1, 2)
        )
        print(f"  {path:7} the visitor {visitor:.3f} s, the app {app:.3f} s")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
