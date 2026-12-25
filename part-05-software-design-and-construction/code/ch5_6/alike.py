"""The same answers, and what else is the same? Counts what our nights do not look at."""

import datetime
import io
import tempfile
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

import finished
import paper
from cellar import night as old
from nights import HERE, load


def count(program: ModuleType, rides: str) -> tuple[int, int]:
    """How often does it look at the calendar, and how often does it open a file?"""
    looks = 0
    opened: list[str] = []
    really_open = io.open

    class Calendar(datetime.date):
        @classmethod
        def today(cls) -> datetime.date:  # type: ignore[override]
            nonlocal looks
            looks += 1
            return datetime.date(2026, 11, 18)

    def notes(file: str, *args: object, **kwargs: object) -> object:
        opened.append(str(file))
        return really_open(file, *args, **kwargs)  # type: ignore[call-overload]

    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "rides.txt").write_text(rides)
        with (
            patch.object(datetime, "date", Calendar),
            patch("builtins.open", notes),
            patch("io.open", notes),
        ):
            program.go(folder)
    return looks, len(opened)


def two_nights(program: ModuleType, rides: str) -> int:
    """The same folder for two nights: how many debts are in the file?"""
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "rides.txt").write_text(rides)
        for _ in range(2):
            program.go(folder)
        return len(Path(folder, "debts.txt").read_text().splitlines())


def main() -> None:
    night, _ = next(one for one in load(HERE / "november.txt") if one[1].debts)
    print(f"night of {night.today}, one debt")
    for name, program in (("old", old), ("finished", finished), ("paper", paper)):
        looks, files = count(program, night.rides)
        debts = two_nights(program, night.rides)
        print(
            f"{name:9} looks at the calendar {looks} times, opens {files} files, "
            f"{debts} debts after two nights"
        )


if __name__ == "__main__":
    main()
