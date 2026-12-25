"""Somebody falls over. Who can still do his work? Three houses, four scenes each."""

import sqlite3
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from typing import NamedTuple

from rides.road import Far, NoAnswer

HERE = Path(__file__).parent
HOUSES = {"one house": "one", "four houses": "village", "slips on a rail": "slips"}
VICTIMS = ["", "maps", "billing", "post"]


class Result(NamedTuple):
    car: str  # does Carl get a car while somebody is missing?
    bill: str  # and Ana, who arrives in this moment: is there a bill, and when?
    letter: str


class Street:
    """The programs of one scene. Each of them is a real process."""

    def __init__(self, house: str, folder: Path) -> None:
        self.house, self.folder = house, folder
        self.running: dict[str, subprocess.Popen[str]] = {}
        self.ports: dict[str, str] = {}

    def open(self, who: str) -> None:
        """Starts a program, and waits until it says that it is open."""
        others = [self.ports[one] for one in self.neighbours(who)]
        words = [] if self.house == "one" else [who]
        command = [sys.executable, "-m", f"rides.{self.house}", *words]
        program = subprocess.Popen(
            [*command, self.ports.get(who, "0"), str(self.folder), *others],
            cwd=HERE,
            stdout=subprocess.PIPE,
            text=True,
        )
        assert program.stdout
        self.ports[who] = program.stdout.readline().strip()
        self.running[who] = program

    def neighbours(self, who: str) -> list[str]:
        if who != "booking" or self.house == "one":
            return []
        return ["maps", "billing", "post"] if self.house == "village" else ["maps"]

    def close(self, who: str) -> None:
        """Not politely: the program is gone from one moment to the next."""
        program = self.running.pop(who)
        program.kill()
        program.wait()
        if program.stdout:
            program.stdout.close()

    def count(self, part: str, table: str) -> int:
        name = "rides" if self.house == "one" else part
        with closing(sqlite3.connect(self.folder / f"{name}.db")) as db:
            [number] = db.execute(f"SELECT count(*) FROM {table}").fetchone()
        return int(number)

    def wait_for(self, part: str, table: str, seconds: float) -> bool:
        end = time.monotonic() + seconds
        while not self.count(part, table):
            if time.monotonic() > end:
                return False
            time.sleep(0.01)
        return True


def play(house: str, victim: str) -> Result:
    with tempfile.TemporaryDirectory() as folder:
        street = Street(house, Path(folder))
        parts = (
            ["booking"] if house == "one" else ["maps", "billing", "post", "booking"]
        )
        for part in parts:
            street.open(part)
        booking = Far(int(street.ports["booking"]))
        booking.ask("ana", "station", "castle")

        if victim:  # in one house, everybody falls over together
            gone = "booking" if house == "one" else victim
            street.close(gone)
        car = "yes" if heard(booking, "ask", "carl", "market", "airport") else "no"
        heard(booking, "arrive", 1)
        books = {"bill": ("billing", "bills"), "letter": ("post", "letters")}
        now = {name: street.wait_for(*where, 0.3) for name, where in books.items()}

        if victim:  # after a while, somebody finds the switch
            street.open(gone)
        later = {name: street.wait_for(*where, 0.5) for name, where in books.items()}
        for part in parts:
            street.close(part)
    when = {
        name: "now" if now[name] else "later" if later[name] else "never"
        for name in books
    }
    return Result(car, when["bill"], when["letter"])


def heard(booking: Far, wish: str, *words: object) -> bool:
    try:
        getattr(booking, wish)(*words)
    except NoAnswer:
        return False
    return True


def scenes() -> Iterator[tuple[str, list[Result]]]:
    for victim in VICTIMS:
        yield victim, [play(house, victim) for house in HOUSES.values()]


def main() -> None:
    print(f"{'who is missing':16}" + "".join(f"{name:21}" for name in HOUSES).rstrip())
    print(" " * 16 + ("car  bill   letter   " * 3).rstrip())
    for victim, results in scenes():
        cells = "".join(f"{r.car:5}{r.bill:7}{r.letter:9}" for r in results)
        print(f"{victim or 'nobody':16}{cells}".rstrip())


if __name__ == "__main__":
    main()
