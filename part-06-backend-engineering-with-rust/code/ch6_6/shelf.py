"""Opens the shelf of chapter 6.5 with its whole year, and starts a program in front of it.

    uv run --frozen shelf.py cargo run --release --example hotel

The program finds the folder of the database in `SHELF`. When it ends, the database is gone. The
folder `ch6_5` has to stand next to this one.
"""

import os
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHELF = HERE.parent / "ch6_5"
sys.path.append(str(SHELF))

from own import House, house
from year import fill

sys.path.remove(str(SHELF))  # other files have the same names there and in chapter 6.4

__all__ = ["HERE", "House", "address", "filled", "house"]


@contextmanager
def filled(**settings: object) -> Iterator[House]:
    """A PostgreSQL of our own, with a million rides and both lists of chapter 6.5."""
    with house(max_connections=300, **settings) as here:
        with here.line() as line:
            fill(line)
            line.execute((SHELF / "lists.sql").read_bytes())
            line.execute("VACUUM ANALYZE")
            line.execute("CHECKPOINT")
        yield here


def address(here: House, database: str = "postgres") -> str:
    """The address, as most programs want to have it."""
    return f"postgres://rides@localhost/{database}?host={here.folder}"


if __name__ == "__main__":
    with filled(shared_preload_libraries="pg_stat_statements") as here:
        told = os.environ | {"SHELF": str(here.folder)}
        sys.exit(subprocess.run(sys.argv[1:], env=told, check=False).returncode)
