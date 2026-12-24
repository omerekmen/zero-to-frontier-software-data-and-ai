"""Five wishes, two designs: how many files does each wish touch?"""

import csv
import difflib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).parent
DESIGNS = ("pages", "parts")
WISHES = {
    "tax": "The tax falls from 6 to 5 percent",
    "sms": "Phone numbers get an SMS",
    "database": "The rides move into a database",
    "bikes": "There are bikes, too",
    "tips": "Guests can give a tip",
}


class Touched(NamedTuple):
    file: str
    new: bool
    places: int
    lines: int


def build(design: str, wish: str | None, folder: Path) -> None:
    """Copy a design into a folder, and grant it a wish."""
    skip = shutil.ignore_patterns("__pycache__")
    shutil.copytree(HERE / design, folder / design, ignore=skip)
    if wish:
        patch = HERE / "wishes" / f"{wish}_{design}.patch"
        subprocess.run(["git", "apply", patch], cwd=folder, check=True)


def letters(design: str, folder: Path, orders: list[str]) -> dict[str, str]:
    """Run some orders, and return all letters and messages."""
    office = folder / "office"
    office.mkdir()
    (office / "rides.txt").write_text("4710,+351911111111,ben@rides.test,420\n")
    for order in orders:
        command = [sys.executable, "-m", f"{design}.main", "office", *order.split()]
        subprocess.run(command, cwd=folder, check=True)
    texts = {file.name: file.read_text() for file in sorted(office.glob("*.txt"))}
    del texts["rides.txt"]
    return texts


def touched(design: str, folder: Path) -> list[Touched]:
    """Which files are different now, in how many places, with how many new lines?"""
    result = []
    for file in sorted((folder / design).glob("*.py")):
        old = HERE / design / file.name
        before = old.read_text().splitlines() if old.exists() else []
        after = file.read_text().splitlines()
        steps = difflib.SequenceMatcher(None, before, after).get_opcodes()
        changes = [step for step in steps if step[0] != "equal"]
        if changes:
            lines = sum(end - start for _, _, _, start, end in changes)
            result.append(Touched(file.name, not old.exists(), len(changes), lines))
    return result


def orders_for(wish: str | None) -> list[str]:
    return (HERE / "wishes" / f"{wish or 'none'}.txt").read_text().splitlines()


def try_out(design: str, wish: str | None) -> tuple[dict[str, str], list[Touched]]:
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        build(design, wish, folder)
        return letters(design, folder, orders_for(wish)), touched(design, folder)


if __name__ == "__main__":
    rows = []
    print(f"{'':34}{'--- pages ---':^24}{'--- parts ---':^24}")
    print(f"{'':34}" + 2 * f"{'old files':>10}{'places':>7}{'lines':>6} ")
    for wish, words in WISHES.items():
        line = f"{words:34}"
        for design in DESIGNS:
            _, files = try_out(design, wish)
            old = sum(not file.new for file in files)
            places = sum(file.places for file in files)
            line += f"{old:10}{places:7}{sum(file.lines for file in files):6} "
            rows += [(wish, design, *file) for file in files]
        print(line.rstrip())
    with (HERE / "lab.csv").open("w", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(("wish", "design", *Touched._fields))
        writer.writerows(rows)
