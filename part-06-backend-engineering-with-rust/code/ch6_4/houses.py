"""What the other programs need: build the houses, open them, and ask them something."""

import json
import os
import shutil
import subprocess
import sys
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import cache
from http.client import HTTPConnection, HTTPResponse
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
from typing import IO, Any

type Json = dict[str, Any]

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("HOUSE_OUT", HERE / "out"))
HOTEL = "hotel-harbour"
RUST = {"rust": "rides", "short": "rides", "utoipa": "others"}
PROGRAMS = {"rust": "house", "short": "examples/short", "utoipa": "with_utoipa"}
STACKS = ["fastapi", "aspnet", "spring"]


@cache
def build(workspace: Path) -> Path:
    """Build everything in a workspace, and say where the programs lie."""
    call = ["cargo", "metadata", "--format-version=1", "--no-deps", "--offline"]
    out = subprocess.run(call, cwd=workspace, check=True, stdout=subprocess.PIPE).stdout
    call = [
        "cargo",
        "build",
        "--release",
        "-q",
        "--locked",
        "--workspace",
        "--bins",
        "--examples",
    ]
    subprocess.run(call, cwd=workspace, check=True)
    return Path(json.loads(out)["target_directory"]) / "release"


@cache
def way_to(name: str) -> list[str]:
    """How does one open this house?"""
    if name in RUST:
        return [str(build(HERE / RUST[name]) / PROGRAMS[name])]
    folder = HERE / "stacks"
    if name == "fastapi":
        return [sys.executable, str(folder / "python/house.py")]
    if name == "aspnet":
        project, out = str(folder / "dotnet/house"), str(OUT / "dotnet")
        call = ["dotnet", "build", project, "-c", "Release", "--artifacts-path", out]
        subprocess.run([*call, "-v", "q", "--nologo"], check=True, stdout=sys.stderr)
        return ["dotnet", str(OUT / "dotnet/bin/house/release/house.dll")]
    call = ["mvn", "-q", "-B", f"-Dout={OUT}/java", "package", "-DskipTests"]
    subprocess.run(call, cwd=folder / "java", check=True, stdout=sys.stderr)
    return ["java", "-jar", str(OUT / "java/house.jar")]


@dataclass
class Answer:
    """What has come back."""

    status: int
    kind: str
    letter: bytes
    fields: Mapping[str, str] = field(default_factory=dict)

    def json(self) -> Any:
        """The letter, if it is JSON."""
        return json.loads(self.letter)


@dataclass
class House:
    """A house that is open. Some of them have a second port for the second language."""

    name: str
    port: int
    second_port: int
    process: subprocess.Popen[bytes]
    keys: IO[bytes]
    log: Path

    def ask(
        self,
        wish: str,
        letter: object = None,
        badge: str = HOTEL,
        **fields: str,
    ) -> Answer:
        """One question, such as `GET /v1/things`, on a line of its own."""
        with self.line(wish, letter, badge, **fields) as answer:
            kind = (answer.headers.get("content-type") or "").partition(";")[0]
            return Answer(answer.status, kind, answer.read(), dict(answer.headers))

    @contextmanager
    def line(
        self,
        wish: str,
        letter: object = None,
        badge: str = HOTEL,
        **fields: str,
    ) -> Iterator[HTTPResponse]:
        """The same, but the answer is not read yet, and perhaps it never ends."""
        method, _, address = wish.partition(" ")
        signs = letter if isinstance(letter, bytes) else json.dumps(letter).encode()
        head = {"Authorization": f"Bearer {badge}"} if badge else {}
        if letter is not None:
            head["Content-Type"] = "application/json"
        head |= {name.replace("_", "-"): value for name, value in fields.items()}
        phone = HTTPConnection("127.0.0.1", self.port, timeout=20)
        try:
            phone.request(method, address, None if letter is None else signs, head)
            yield phone.getresponse()
        finally:
            phone.close()

    def find(self, ride: int, what: str) -> None:
        """Ben calls: something was left in his car."""
        self.keys.write(f"{ride} {what}\n".encode())
        self.keys.flush()

    def says(self) -> str:
        """Everything that the house has written so far."""
        return self.log.read_text()


@contextmanager
def evening(more: str = "") -> Iterator[Path]:
    """A folder with the evening of this chapter, and perhaps with more finds."""
    with TemporaryDirectory(prefix="evening-") as name:
        folder = Path(name)
        for file in (HERE / "evening").iterdir():
            shutil.copy(file, folder)
        with (folder / "day.log").open("a") as day:
            day.write(more)
        yield folder


@contextmanager
def opened(
    name: str, bank: int = 250, more: str = "", core: str = "", **env: str
) -> Iterator[House]:
    """Open a house on the twelfth day, and close it at the end, if it is still open."""
    way = [*cores(*map(int, core)), *way_to(name)]
    with evening(more) as folder:
        log = folder / "house.log"
        call = [*way, "server", str(folder), "0", "12", str(bank)]
        with (
            log.open("w") as out,
            subprocess.Popen(
                call,
                stdin=subprocess.PIPE,
                stdout=out,
                stderr=out,
                env={**os.environ, "PYTHONPATH": str(HERE), **env},
            ) as process,
        ):
            try:
                assert process.stdin is not None
                port = port_of(process, log, "open at")
                second = port_of(process, log, "gRPC at") if name in STACKS else port
                yield House(name, port, second, process, process.stdin, log)
            finally:
                process.kill()


def port_of(process: subprocess.Popen[bytes], log: Path, sign: str) -> int:
    """Wait until the house says where it is."""
    until = perf_counter() + 60
    while process.poll() is None and perf_counter() < until:
        for line in log.read_text().splitlines(keepends=True):
            if sign in line and line.endswith("\n"):
                return int(line.rpartition(":")[2])
        sleep(0.01)
    raise RuntimeError(f"it did not open: {log.read_text()}")


def cores(*numbers: int) -> list[str]:
    """Put this in front of a program, and it runs only on these cores."""
    found = shutil.which("taskset")
    if found is None or not numbers or max(numbers) >= (os.cpu_count() or 1):
        return []
    return [found, "-c", ",".join(map(str, numbers))]
