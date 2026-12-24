"""Our small world of names, on addresses that never leave this computer.

python world.py                  starts it, with a resolver at 127.0.0.1, until Ctrl+C
sudo python world.py COMMAND     runs a command on a computer that knows only this world
"""

import os
import subprocess
import sys
import tempfile
import threading
from functools import partial
from pathlib import Path
from typing import Self

from ask import ask
from name_server import PORT, Door, answer
from resolver import Resolver
from zones import load

HERE = Path(__file__).parent / "zones"
SERVERS = [  # address, the way there and back in seconds, and the zones
    ("127.0.0.2", 0.010, ["root"]),
    ("127.0.0.3", 0.020, ["example"]),
    ("127.0.0.4", 0.020, ["test"]),
    ("127.0.0.5", 0.030, ["rides.example"]),
    ("127.0.0.6", 0.040, ["houses.test", "museum.test"]),
]
FILES = {  # what a computer reads before it asks anybody
    "/etc/nsswitch.conf": "hosts: files dns\n",
    "/etc/hosts": "127.0.0.1 localhost\n",
    "/etc/resolv.conf": "nameserver 127.0.0.53\n",
}


class World:
    """All name servers of the small world, as long as the with block runs."""

    def __init__(self, port: int = PORT) -> None:
        self.doors = [
            Door(
                address,
                partial(answer, [load(HERE / f"{zone}.zone") for zone in zones]),
                port=port,
                way=way,
            )
            for address, way, zones in SERVERS
        ]

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        for door in self.doors:
            door.close()


def move_in(files: dict[str, str]) -> None:
    """From now on, this process has a network and some files in /etc of its own."""
    os.unshare(os.CLONE_NEWNET | os.CLONE_NEWNS)
    subprocess.run(["mount", "--make-rprivate", "/"], check=True)
    for path, text in files.items():
        with tempfile.NamedTemporaryFile("w", delete_on_close=False) as file:
            file.write(text)
            file.close()
            os.chmod(file.name, 0o644)
            subprocess.run(["mount", "--bind", file.name, path], check=True)
    subprocess.run(["ip", "link", "set", "lo", "up"], check=True)
    for address in ("198.51.100.10", "198.51.100.11"):  # the servers of Rides
        subprocess.run(["ip", "address", "add", address, "dev", "lo"], check=True)


def run(command: list[str]) -> tuple[str, list[tuple[str, int]]]:
    """What a command says in our small world, and what it has asked the resolver."""
    with World(port=53):
        door = Door("127.0.0.53", Resolver(partial(ask, port=53)).reply, port=53)
        done = subprocess.run(command, capture_output=True, text=True, check=False)
        door.close()
    return done.stdout + done.stderr, door.heard


if __name__ == "__main__":
    if len(sys.argv) > 1:
        move_in(FILES)
        print(run(sys.argv[1:])[0], end="")
    else:
        with World():
            door = Door("127.0.0.1", Resolver().reply)
            print(f"Ask me: dig -p {PORT} @127.0.0.1 rides.example")
            try:
                threading.Event().wait()
            except KeyboardInterrupt:
                door.close()
