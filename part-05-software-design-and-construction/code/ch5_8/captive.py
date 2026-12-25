"""Two guests at the same time. How long may a connection to the database live?"""

import sqlite3
import tempfile
from collections.abc import Callable, Iterator
from itertools import islice
from pathlib import Path

type Open = Callable[[], sqlite3.Connection]


class Refused(Exception):
    pass


def ask(open_shelf: Open, guest: str, *, has_money: bool) -> Iterator[str]:
    """One guest at the desk. At every `yield`, the computer turns to somebody else."""
    db = open_shelf()
    while True:
        try:
            with db:  # everything, or nothing
                db.execute("INSERT INTO requests VALUES (?)", (guest,))
                yield f"{guest}: we ask the bank"
                if not has_money:
                    raise Refused
            yield f"{guest}: your car is coming"
            return
        except Refused:
            yield f"{guest}: the bank says no"
            return
        except sqlite3.OperationalError:
            yield f"{guest}: please wait"


def play(open_shelf: Open, turns: str) -> Iterator[str]:
    """Whose turn is it? After the list, both go on until everybody has an answer."""
    guests = {
        "Ana": ask(open_shelf, "Ana", has_money=True),
        "Carl": ask(open_shelf, "Carl", has_money=False),
    }
    for guest in turns.split() + ["Ana", "Carl"] * 3:
        yield from islice(guests[guest], 1)


SCENES = [
    ("one connection for all, and the bank answers Ana first", "Ana Carl Ana Carl"),
    ("one connection for all, and the bank answers Carl first", "Ana Carl Carl Ana"),
    ("a new connection for every guest", "Ana Carl Ana Carl"),
]


def evening(title: str, turns: str) -> Iterator[str]:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "rides.db"
        opened = [sqlite3.connect(path)]
        opened[0].execute("CREATE TABLE requests (guest TEXT)")

        def the_same() -> sqlite3.Connection:
            return opened[0]

        def a_new_one() -> sqlite3.Connection:
            opened.append(sqlite3.connect(path, timeout=0))
            return opened[-1]

        yield from play(the_same if title.startswith("one") else a_new_one, turns)
        kept = [guest for (guest,) in opened[0].execute("SELECT * FROM requests")]
        yield f"in the database: {', '.join(kept) or 'nobody'}"
        for db in opened:
            db.close()


def main() -> None:
    for title, turns in SCENES:
        print(title)
        for line in evening(title, turns):
            print(f"  {line}")


if __name__ == "__main__":
    main()
