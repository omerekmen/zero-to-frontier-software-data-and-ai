"""What the other programs need: build both servers, open an office, and write letters."""

import json
import socket
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, sleep

HERE = Path(__file__).resolve().parent
NEW = HERE / "rides"
OLD = HERE.parent / "ch6_1" / "rides"
FOUND = 'found 3 7 10 black umbrella\nfound 4 8 11 a "red" wallet\n'
type Process = subprocess.Popen[bytes]


def build(workspace: Path) -> Path:
    """Build a server, and say where it lies. The two have the same name, so each has a folder."""
    out = subprocess.run(
        ["cargo", "metadata", "--format-version=1", "--no-deps", "--offline"],
        cwd=workspace,
        check=True,
        stdout=subprocess.PIPE,
    ).stdout
    target = Path(json.loads(out)["target_directory"]) / workspace.parent.name
    subprocess.run(
        ["cargo", "build", "--release", "-q", "--locked", "--target-dir", target],
        cwd=workspace,
        check=True,
    )
    return target / "release" / "rides"


@contextmanager
def office() -> Iterator[Path]:
    """A folder in which Ana (ride 7) and João (ride 8) have left something."""
    with TemporaryDirectory(prefix="rides-") as name:
        folder = Path(name)
        (folder / "accounts.txt").write_text("ana-17 1 2000\njoao-04 2 500\n")
        (folder / "trips.txt").write_text("7 1\n8 2\n")
        (folder / "day.log").write_text(FOUND)
        yield folder


@dataclass
class Server:
    """A server that runs, the port at which it is open, and what it writes."""

    port: int
    process: Process
    log: Path


@contextmanager
def server(program: Path, folder: Path, *more: str) -> Iterator[Server]:
    """Start a server on the twelfth day, and stop it at the end, if it still runs."""
    log = folder / "server.log"
    start = [str(program), "server", str(folder), "0", "12", *more]
    with log.open("w") as out, subprocess.Popen(start, stdout=out) as process:
        try:
            while not log.read_text().endswith("\n"):
                if process.poll() is not None:
                    raise RuntimeError("the server did not start")
                sleep(0.01)
            port = int(log.read_text().splitlines()[0].rpartition(":")[2])
            yield Server(port, process, log)
        finally:
            process.kill()


def letter(line: str, badge: str) -> bytes:
    """What a phone writes: one line, its badge, and an empty line at the end."""
    head = f"{line} HTTP/1.1\r\nhost: localhost\r\nauthorization: Bearer {badge}"
    return (head + "\r\n\r\n").encode()


def call(port: int) -> socket.socket:
    """A line to the server. Nobody has said anything yet."""
    return socket.create_connection(("127.0.0.1", port), timeout=60)


def ask(port: int, line: str, badge: str) -> tuple[int, str, float]:
    """The status, the body, and how many milliseconds it took."""
    begin = perf_counter()
    with call(port) as phone:
        phone.sendall(letter(line, badge))
        answer = b"".join(iter(lambda: phone.recv(4096), b"")).decode()
    head, _, body = answer.partition("\r\n\r\n")
    return int(head.split()[1]), body, 1e3 * (perf_counter() - begin)
