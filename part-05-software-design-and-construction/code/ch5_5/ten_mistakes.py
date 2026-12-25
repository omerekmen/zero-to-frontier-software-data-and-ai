"""Ten mistakes, four kinds of tests: who notices what?"""

import csv
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
KINDS = ["small", "medium", "large", "contract"]
PYTEST = f"{sys.executable} -B -m pytest -q --tb=no -p no:cacheprovider tests".split()
MISTAKES = [
    ("95 cents have become 59", "price.py", "95 * km", "59 * km"),
    ("the night begins too late", "price.py", "hour >= 22", "hour > 22"),
    ("the wrong thing is the card", "desk.py", "ride.card", "ride.guest"),
    (
        "every ride gets this price",
        "shelf.py",
        ' WHERE number = ?", (cents, number)',
        '", (cents,)',
    ),
    ("nothing is saved for good", "shelf.py", "with self.db:", "if True:"),
    ("the price has another name", "web.py", '"cents": desk', '"price": desk'),
    ("an unknown ride is a crash", "web.py", "except LookupError", "except KeyError"),
    (
        "the bank hears 990, not 9.90",
        "bank.py",
        'f"{cents // 100}.{cents % 100:02}"',
        "str(cents)",
    ),
    ("two arguments are swapped", "main.py", "database, bank = ", "bank, database = "),
    ("we wait for the bank for ever", "bank.py", "timeout=5", "timeout=None"),
]


def who_notices(file: str, old: str, new: str) -> list[bool]:
    with tempfile.TemporaryDirectory() as folder:
        for part in ("service", "tests", "contract"):
            shutil.copytree(HERE / part, Path(folder, part))
        broken = Path(folder, "service", file)
        text = broken.read_text()
        assert old in text
        broken.write_text(text.replace(old, new))
        said = subprocess.run(
            PYTEST, check=False, cwd=folder, capture_output=True, text=True
        ).stdout
        return [f"FAILED tests/test_{kind}.py" in said for kind in KINDS]


def main() -> None:
    rows = [(what, *who_notices(*where)) for what, *where in MISTAKES]
    print(f"{'':30}" + "".join(f"{kind:9}" for kind in KINDS).rstrip())
    for what, *red in rows:
        print(f"{what:30}" + "".join(f"{'red' if r else '-':9}" for r in red).rstrip())
    with open(HERE / "ten_mistakes.csv", "w", newline="") as file:
        csv.writer(file).writerows([("mistake", *KINDS), *rows])


if __name__ == "__main__":
    main()
