"""What the other programs need: build the doors, open them, and write letters to them."""

import json
import os
import shutil
import socket
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
from typing import Self

HERE = Path(__file__).resolve().parent
RUST = ["by_hand", "with_hyper", "with_axum", "with_actix"]
SMALL = [
    "hyper",
    "axum",
    "axum_alone",
    "actix",
    "ntex",
    "salvo",
    "poem",
    "rocket",
    "warp",
]
NOTE = b'{"ring":"Costa","floor":3}'
FOUND = 'found 3 7 10 black umbrella\nfound 4 8 11 a "red" wallet\n'
type Process = subprocess.Popen[bytes]


@cache
def build(workspace: Path) -> Path:
    """Build everything in a workspace, and say where the programs lie."""
    call = ["cargo", "metadata", "--format-version=1", "--no-deps", "--offline"]
    out = subprocess.run(call, cwd=workspace, check=True, stdout=subprocess.PIPE).stdout
    call = ["cargo", "build", "--release", "-q", "--locked", "--workspace"]
    subprocess.run(call, cwd=workspace, check=True)
    return Path(json.loads(out)["target_directory"]) / "release"


@contextmanager
def office(things: str = FOUND, people: int = 0) -> Iterator[Path]:
    """A folder in which Ana (ride 7) and João (ride 8) have left something.

    If you want a crowd, everybody else has lost an umbrella, too: guest 1000 is badge-1000.
    """
    with TemporaryDirectory(prefix="doors-") as name:
        folder = Path(name)
        crowd = range(1_000, 1_000 + people)
        accounts = "ana-17 1 2000\njoao-04 2 500\n"
        accounts += "".join(f"badge-{n} {n} 2000\n" for n in crowd)
        (folder / "accounts.txt").write_text(accounts)
        trips = "7 1\n8 2\n" + "".join(f"{n} {n}\n" for n in crowd)
        (folder / "trips.txt").write_text(trips)
        found = "".join(f"found {n} {n} 10 umbrella\n" for n in crowd)
        (folder / "day.log").write_text(things + found)
        yield folder


@dataclass
class Door:
    """A server that runs."""

    port: int
    process: Process
    log: Path

    def says(self) -> str:
        """Everything that it has written so far."""
        return self.log.read_text()


@contextmanager
def opened(start: list[str], folder: Path, bank: int = 250) -> Iterator[Door]:
    """Open a door on the twelfth day, and close it at the end, if it is still open."""
    log = folder / "server.log"
    call = [*start, "server", str(folder), "0", "12", str(bank)]
    with (
        log.open("w") as out,
        subprocess.Popen(call, stdout=out, stderr=out) as process,
    ):
        try:
            until = perf_counter() + 60
            while "open at" not in log.read_text() or not log.read_text().endswith(
                "\n"
            ):
                if process.poll() is not None or perf_counter() > until:
                    raise RuntimeError(f"{start[0]} did not open")
                sleep(0.01)
            line = next(
                line for line in log.read_text().splitlines() if "open at" in line
            )
            yield Door(int(line.rpartition(":")[2]), process, log)
        finally:
            process.kill()


@contextmanager
def small(start: list[str], log: Path) -> Iterator[Door]:
    """Open one of the small houses. It gets a port that is free at the moment."""
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    with (
        log.open("w") as out,
        subprocess.Popen([*start, str(port)], stdout=out, stderr=out) as process,
    ):
        try:
            until = perf_counter() + 60
            while perf_counter() < until:
                try:
                    socket.create_connection(("127.0.0.1", port)).close()
                    break
                except ConnectionRefusedError:
                    sleep(0.01)
            yield Door(port, process, log)
        finally:
            process.kill()


@dataclass
class Answer:
    """What came back."""

    status: int
    fields: dict[str, str]
    body: bytes

    def json(self) -> object:
        """The body, if it is JSON."""
        return json.loads(self.body)


def letter(wish: str, badge: str = "", body: bytes = b"", **fields: str) -> bytes:
    """One letter: a wish such as `GET /things`, and a counted body, if there is one."""
    rows = [f"{wish} HTTP/1.1", "host: rides"]
    rows += [f"authorization: Bearer {badge}"] if badge else []
    rows += [f"{name.replace('_', '-')}: {value}" for name, value in fields.items()]
    if body and "transfer_encoding" not in fields:
        rows.append(f"content-length: {len(body)}")
    return "\r\n".join([*rows, "", ""]).encode() + body


class Phone:
    """A line to a server. What has arrived, and is not read yet, lies in `table`."""

    def __init__(self, port: int, patience: float = 20) -> None:
        self.line = socket.create_connection(("127.0.0.1", port), timeout=patience)
        self.line.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.table = b""

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.line.close()

    def write(self, signs: bytes) -> None:
        """Send these signs."""
        self.line.sendall(signs)

    def more(self) -> bool:
        """Wait for more signs. False: the other side has hung up."""
        signs = self.line.recv(65_536)
        self.table += signs
        return bool(signs)

    def read(self, only_head: bool = False) -> Answer:
        """The next answer. Our phone knows only counted bodies and pieces."""
        while b"\r\n\r\n" not in self.table:
            if not self.more():
                raise EOFError("no answer")
        head, _, self.table = self.table.partition(b"\r\n\r\n")
        first, *rows = head.decode().split("\r\n")
        fields = {
            name.lower(): value.strip()
            for name, _, value in (row.partition(":") for row in rows)
        }
        status = int(first.split()[1])
        if only_head or status in (100, 204):
            return Answer(status, fields, b"")
        if fields.get("transfer-encoding") == "chunked":
            return Answer(status, fields, self.pieces())
        return Answer(status, fields, self.take(int(fields.get("content-length", 0))))

    def take(self, count: int) -> bytes:
        """Exactly so many signs."""
        while len(self.table) < count:
            if not self.more():
                raise EOFError("half an answer")
        signs, self.table = self.table[:count], self.table[count:]
        return signs

    def pieces(self) -> bytes:
        """Piece after piece, up to the empty one."""
        body = b""
        while True:
            while b"\r\n" not in self.table:
                if not self.more():
                    raise EOFError("half an answer")
            size, _, self.table = self.table.partition(b"\r\n")
            piece = self.take(int(size, 16) + 2)
            if piece == b"\r\n":
                return body
            body += piece[:-2]


def ask(
    port: int, wish: str, badge: str = "", body: bytes = b"", **fields: str
) -> Answer:
    """One letter on a line of its own, and its answer."""
    with Phone(port) as phone:
        phone.write(letter(wish, badge, body, **fields))
        return phone.read(only_head=wish.startswith("HEAD"))


def cores(*numbers: int) -> list[str]:
    """Put this in front of a program, and it runs only on these cores."""
    found = shutil.which("taskset")
    if found is None or not numbers or max(numbers) >= (os.cpu_count() or 1):
        return []
    return [found, "-c", ",".join(map(str, numbers))]
