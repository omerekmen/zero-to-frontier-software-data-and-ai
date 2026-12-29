"""A database of our own, for as long as a program runs.

PostgreSQL is a program like every other one. We give it an empty folder, and it moves in. Nobody
can reach it from outside: it opens no port, only a socket in this folder.

    uv run --frozen own.py                   a database with a whole year of Rides, and psql in front of it
    uv run --frozen own.py < first.sql       the same, for the questions in this file
"""

import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import psycopg

type Line = psycopg.Connection[tuple[object, ...]]

# PostgreSQL refuses to work for somebody who may do everything, and it is right
NOBODY = "postgres" if os.geteuid() == 0 else None


def programs() -> Path:
    """Where are the programs of PostgreSQL 19?"""
    places = [Path(os.environ.get("PG_BIN", "/usr/lib/postgresql/19/bin"))]
    if found := shutil.which("postgres"):
        places.append(Path(found).parent)
    places.append(Path("/opt/homebrew/opt/postgresql@19/bin"))
    for place in places:
        if (place / "initdb").exists():
            return place
    raise SystemExit("PostgreSQL 19 is missing. PG_BIN can say where it is.")


class House:
    """A database server with a folder of its own."""

    process: subprocess.Popen[bytes]

    def __init__(self, folder: Path, **settings: object) -> None:
        self.folder, self.data = folder, folder / "data"
        plan = {
            "listen_addresses": "",
            "unix_socket_directories": folder,
            "max_parallel_workers_per_gather": 0,  # so that a plan has only one worker
            **settings,
        }
        self.plan = [f"--{name}={value}" for name, value in plan.items()]

    def move_in(self) -> None:
        """Makes the folder ready. This happens only once."""
        rules = [
            "--locale-provider=builtin",
            "--builtin-locale=C.UTF-8",
            "--encoding=UTF8",
        ]
        who = ["--username=rides", "--auth=trust", "--no-sync"]
        words = [str(programs() / "initdb"), "-D", str(self.data), *who, *rules]
        subprocess.run(
            words, check=True, stdout=subprocess.DEVNULL, user=NOBODY, cwd="/"
        )

    def open(self) -> None:
        """Starts the server, and waits until it answers."""
        words = [str(programs() / "postgres"), "-D", str(self.data), *self.plan]
        with (self.folder / "log").open("ab") as log:
            self.process = subprocess.Popen(words, stderr=log, user=NOBODY, cwd="/")
        while True:
            try:
                return self.line().close()
            except psycopg.OperationalError:
                if self.process.poll() is not None:
                    raise SystemExit((self.folder / "log").read_text()) from None
                time.sleep(0.01)

    def close(self) -> None:
        """Everybody may finish, and then the lights go out."""
        self.process.send_signal(signal.SIGINT)
        self.process.wait()

    def everybody(self) -> list[int]:
        """All processes that the server has started."""
        children = ["pgrep", "-P", str(self.process.pid)]
        found = subprocess.run(children, check=False, capture_output=True, text=True)
        return [int(word) for word in found.stdout.split()]

    def fall(self) -> None:
        """Stops it exactly here. Nobody can finish anything any more."""
        self.process.send_signal(signal.SIGSTOP)  # so that nobody new can come
        for process in self.everybody():
            os.kill(process, signal.SIGKILL)
        self.process.kill()
        self.process.wait()

    def line(self, **options: object) -> Line:
        """A line to the server. Every statement stands for itself, until we say otherwise."""
        where = {"host": str(self.folder), "user": "rides", "dbname": "postgres"}
        return psycopg.connect(**where, autocommit=True, **options)  # type: ignore[arg-type]


@contextmanager
def house(**settings: object) -> Iterator[House]:
    """An empty database, which is gone when the program ends."""
    with tempfile.TemporaryDirectory(
        prefix="shelf-", ignore_cleanup_errors=True
    ) as name:
        folder = Path(name)
        if NOBODY:
            shutil.chown(folder, NOBODY)
        server = House(folder, **settings)
        server.move_in()
        server.open()
        try:
            yield server
        finally:
            server.close()


if __name__ == "__main__":
    from year import fill

    with house(shared_preload_libraries="pg_stat_statements") as ours:
        with ours.line() as first:
            fill(first)
        psql = [
            str(programs() / "psql"),
            "-h",
            str(ours.folder),
            "-U",
            "rides",
            "postgres",
        ]
        subprocess.run([*psql, *sys.argv[1:]], check=False)
