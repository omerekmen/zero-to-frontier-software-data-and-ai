"""Opens a Redis of our own, for as long as a program runs. The folder `ch6_7` has to stand next to this one.

    uv run --frozen board.py cargo run --release --example price

The program finds the way to it in `BOARD`, and the number of its process in `BOARD_PROCESS`. The way is
a file in a folder, and there is no network at all, so that nobody else can reach it.
"""

import os
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "ch6_7"
sys.path.append(str(OLD))

from cloakroom import Answer, Redis, at_work
from others import Box, box
from shelf import House, Line, ask, filled, house, quickly

sys.path.remove(str(OLD))

__all__ = [
    "HERE",
    "Answer",
    "Board",
    "House",
    "Line",
    "Redis",
    "ask",
    "at_work",
    "board",
]
__all__ += ["filled", "house", "quickly"]


class Board:
    """A Redis in a box, and the file through which one talks to it."""

    def __init__(self, here: Box, door: Path) -> None:
        self.box, self.door = here, door

    def line(self) -> Redis:
        """A new line to it."""
        return Redis(self.door)

    def process(self) -> int:
        """The number of its process. With it, we can see how much it works."""
        told = self.box.docker("inspect", "--format", "{{.State.Pid}}", self.box.id)
        return int(told)

    def said(self, chapter: str) -> dict[str, str]:
        """What it says about itself."""
        rows = str(self.line().ask("INFO", chapter)).splitlines()
        return dict(row.split(":", 1) for row in rows if ":" in row)


@contextmanager
def board(*settings: str) -> Iterator[Board]:
    """An empty one. The settings are those of Redis, such as `--maxmemory`, `10mb`."""
    with TemporaryDirectory(prefix="board-") as name:
        folder = Path(name)
        folder.chmod(0o777)  # the one in the box is another user
        door = ("--unixsocket", "/door/redis", "--unixsocketperm", "777")
        with box(
            "redis",
            *("--network", "none", "-v", f"{folder}:/door"),
            command=("redis-server", *door, *settings),
        ) as here:
            yield Board(here, folder / "redis")


if __name__ == "__main__":
    with board() as here:
        told = os.environ | {
            "BOARD": str(here.door),
            "BOARD_PROCESS": str(here.process()),
        }
        sys.exit(subprocess.run(sys.argv[1:], env=told, check=False).returncode)
