"""Opens the shelf of chapter 6.5 with its whole year. The folder `ch6_5` has to stand next to this one."""

import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "ch6_5"
sys.path.append(str(OLD))

from asks import ask, quickly
from own import House, Line, house
from year import fill

sys.path.remove(str(OLD))

__all__ = ["HERE", "House", "Line", "ask", "filled", "house", "quickly"]


@contextmanager
def filled(**settings: object) -> Iterator[Line]:
    """A line to a PostgreSQL of our own, with a million rides and both lists of chapter 6.5."""
    with house(**settings) as here, here.line() as line:
        fill(line)
        line.execute((OLD / "lists.sql").read_bytes())
        line.execute("VACUUM ANALYZE")
        yield line
