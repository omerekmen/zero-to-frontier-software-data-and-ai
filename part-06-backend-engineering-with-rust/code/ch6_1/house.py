"""What the other programs need: build Rides, open an office, and write letters to it."""

import json
import socket
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep

RIDES = Path(__file__).parent / "rides"


def build(*what: str) -> Path:
    """Build one program of the workspace, and say where it lies."""
    cargo = ["cargo", "build", "--release", "--quiet", "--message-format=json", *what]
    out = subprocess.run(
        cargo, cwd=RIDES, check=True, stdout=subprocess.PIPE, text=True
    ).stdout
    lines = (json.loads(line) for line in out.splitlines())
    return Path([line["executable"] for line in lines if line.get("executable")][-1])


@contextmanager
def office(found: str) -> Iterator[Path]:
    """A folder in which Ana (ride 7) and João (ride 8) have left something."""
    with TemporaryDirectory(prefix="rides-") as name:
        folder = Path(name)
        (folder / "accounts.txt").write_text("ana-17 1 2000\njoao-04 2 500\n")
        (folder / "trips.txt").write_text("7 1\n8 2\n")
        (folder / "day.log").write_text(found)
        yield folder


@contextmanager
def server(program: Path, folder: Path, day: int = 12) -> Iterator[int]:
    """Start the server, say at which port it is open, and pull the plug at the end."""
    path = folder / "server.log"
    begin = len(path.read_text()) if path.exists() else 0
    with path.open("a") as log:
        start = [str(program), "server", str(folder), "0", str(day)]
        with subprocess.Popen(start, stdout=log) as process:
            try:
                yield port_of(path, begin, process)
            finally:
                process.kill()  # SIGKILL: no goodbye, and no time to tidy up


def port_of(log: Path, begin: int, process: subprocess.Popen[bytes]) -> int:
    """The first thing that a new server writes into its log is its address."""
    while process.poll() is None:
        sleep(0.01)
        new = log.read_text()[begin:]
        if new.endswith("\n"):
            return int(new.rpartition(":")[2])
    raise RuntimeError("the server did not start")


def letter(line: str, badge: str) -> str:
    """What a phone writes: one line, its badge, and an empty line at the end."""
    return (
        f"{line} HTTP/1.1\r\nhost: localhost\r\nauthorization: Bearer {badge}\r\n\r\n"
    )


def send(port: int, text: str) -> str:
    """Send one letter, and read until the server hangs up."""
    with socket.create_connection(("127.0.0.1", port), timeout=10) as phone:
        phone.sendall(text.encode())
        return b"".join(iter(lambda: phone.recv(4096), b"")).decode()


def ask(port: int, line: str, badge: str) -> tuple[int, str]:
    """The status and the body of the answer."""
    head, _, body = send(port, letter(line, badge)).partition("\r\n\r\n")
    return int(head.split()[1]), body
