"""Nights for the old program: what goes in, and what comes out."""

import datetime
import random
import tempfile
from collections.abc import Iterable, Iterator
from pathlib import Path
from types import ModuleType
from typing import NamedTuple
from unittest.mock import patch

HERE = Path(__file__).parent
NOVEMBER = [datetime.date(2026, 11, day) for day in range(1, 31)]


class Night(NamedTuple):
    """The day on which the program runs, and the rides that it finds."""

    today: datetime.date
    rides: str


class Answer(NamedTuple):
    """The two files that the program leaves behind."""

    bank: str
    debts: str


def clock(today: datetime.date) -> type[datetime.date]:
    """A calendar on which it is always the same day."""

    class Clock(datetime.date):
        @classmethod
        def today(cls) -> datetime.date:  # type: ignore[override]
            return today

    return Clock


def play(program: ModuleType, night: Night) -> Answer:
    """Gives a program a folder and a calendar of its own, and reads what it writes."""
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder)
        (home / "rides.txt").write_text(night.rides)
        with patch.object(program.datetime, "date", clock(night.today)):
            program.go(folder)
        bank, debts = home / "bank.txt", home / "debts.txt"
        return Answer(bank.read_text(), debts.read_text() if debts.exists() else "")


def ordinary(dice: random.Random, today: datetime.date) -> Night:
    """A night as there are many: five to nine drivers, and mostly cards."""
    lines = []
    for driver in dice.sample(range(1, 25), dice.randint(5, 9)):
        for _ in range(dice.randint(3, 14)):
            paid = dice.choices(["card", "cash", "voucher"], [70, 22, 8])[0]
            lines.append(f"{driver};{paid};{325 + 95 * dice.randint(2, 18)}\n")
    dice.shuffle(lines)
    return Night(today, "".join(lines))


def invented(dice: random.Random) -> Night:
    """A night that is not ordinary at all: few rides, strange prices, broken lines."""
    lines = []
    for driver in dice.sample([1, 2, 10, 17, 20], dice.randint(0, 4)):
        kinds = dice.choice([["card"], ["cash"], ["card", "cash", "voucher"]])
        for _ in range(dice.choice([1, 2, 9, 10, 11])):
            cents = dice.choice([0, 1, 4, 5, dice.randint(0, 3000)])
            lines.append(f"{driver};{dice.choice(kinds)};{cents}\n")
        lines += dice.sample(
            ["", "", "\n", f"{driver};card\n", f"{driver};voucher;\n"], 1
        )
    dice.shuffle(lines)
    return Night(NOVEMBER[dice.randrange(30)], "".join(lines))


def save(path: Path, played: Iterable[tuple[Night, Answer]]) -> None:
    path.write_text(
        "".join(
            f"== {night.today}\n{night.rides}"
            f"-- bank.txt\n{answer.bank}-- debts.txt\n{answer.debts}"
            for night, answer in played
        )
    )


def load(path: Path) -> Iterator[tuple[Night, Answer]]:
    for part in path.read_text().split("== ")[1:]:
        today, rest = part.split("\n", 1)
        rides, rest = rest.split("-- bank.txt\n")
        bank, debts = rest.split("-- debts.txt\n")
        yield Night(datetime.date.fromisoformat(today), rides), Answer(bank, debts)
