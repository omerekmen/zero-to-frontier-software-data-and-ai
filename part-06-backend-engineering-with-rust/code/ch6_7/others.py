"""Opens the programs of others, each one in a box of its own, and throws the box away afterwards.

They come as official images from Docker Hub. We name each one by its fingerprint, so that nobody can
give us something else under the same name. Nothing in them can be reached from outside.
"""

import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMAGES = {
    "redis": "redis:8.12.2@sha256:1a83f8503a70bf0197c8a1dbf96a12ade5954714e9170955cc6e9159431b7a71",
    "mongo": "mongo:9.0.9@sha256:798193aa1672bb8afd04afd2d1cca5db88e9f2f4a269215e984fbb9ecebcdee5",
    "cassandra": "cassandra:5.0.9@sha256:f65a731d1f9cb554205ef5af05ee62b7607076b4b63e4606f52319e84b53db6f",
    "neo4j": "neo4j:5.26-community@sha256:1d8d184679210c332c1ce719bc6b4d17dbed03ee80c419d0c10296fe6ecf3fd5",
}
# What each of them needs to know, how one talks to it, and a small question for the first moment.
SETTINGS = {
    "redis": [],
    "mongo": [],
    "cassandra": ["-e", "MAX_HEAP_SIZE=1G", "-e", "HEAP_NEWSIZE=256M"],
    "neo4j": ["-e", "NEO4J_AUTH=none"],
}
SHELLS = {
    "redis": ["redis-cli"],
    "mongo": ["mongosh", "--quiet"],
    "cassandra": ["cqlsh", "--no-color"],
    "neo4j": ["cypher-shell", "--format", "plain"],
}
AWAKE = {
    "redis": ("PING", "PONG"),
    "mongo": ("20 + 22", "42"),
    "cassandra": ("SHOW VERSION", "Cassandra"),
    "neo4j": ("RETURN 20 + 22;", "42"),
}


class Box:
    """A program of others that is running."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.id = ""

    def docker(self, *words: str, told: str | None = None, check: bool = True) -> str:
        """Asks Docker for something, and gives back what it says."""
        done = subprocess.run(
            ["docker", *words], input=told, check=False, capture_output=True, text=True
        )
        if check and done.returncode:
            raise SystemExit(done.stderr or done.stdout)
        return done.stdout + (done.stderr if not check else "")

    def open(self, *options: str, command: tuple[str, ...] = ()) -> None:
        """Starts it, and waits until it answers."""
        words = ["run", "--detach", *SETTINGS[self.name], *options, IMAGES[self.name]]
        self.id = self.docker(*words, *command).strip()
        self.wait()

    def wait(self) -> None:
        """Asks again and again, until the right answer comes. Some of them need half a minute."""
        question, answer = AWAKE[self.name]
        for _ in range(600):
            done = subprocess.run(
                ["docker", "exec", "-i", self.id, *SHELLS[self.name]],
                input=question + "\n",
                check=False,
                capture_output=True,
                text=True,
            )
            if done.returncode == 0 and answer in done.stdout:
                return
            time.sleep(0.2)
        raise SystemExit(f"{self.name} does not answer")

    def ask(self, told: str, *options: str, check: bool = True) -> str:
        """Gives a text to its own shell, as if somebody had typed it."""
        words = ["exec", "-i", self.id, *SHELLS[self.name], *options]
        return self.docker(*words, told=told, check=check)

    def fall(self) -> None:
        """Pulls the plug, and opens it again. Its disk is still the same."""
        self.docker("kill", "--signal", "KILL", self.id)
        self.docker("wait", self.id)
        self.docker("start", self.id)
        self.wait()

    def address(self, port: int) -> tuple[str, int]:
        """Where can we reach it from here?"""
        where = "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}"
        return self.docker("inspect", "--format", where, self.id).strip(), port


@contextmanager
def box(name: str, *options: str, command: tuple[str, ...] = ()) -> Iterator[Box]:
    """One of the four, for as long as we need it."""
    ours = Box(name)
    try:
        ours.open(*options, command=command)
        yield ours
    finally:
        if ours.id:
            ours.docker("rm", "--force", "--volumes", ours.id)


if __name__ == "__main__":
    with box(sys.argv[1]) as here:
        print(here.ask(sys.stdin.read()), end="")
