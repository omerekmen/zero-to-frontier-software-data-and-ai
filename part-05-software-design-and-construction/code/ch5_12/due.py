"""Notes that say *later* need a day. On this day, the test turns red.

python3.15 due.py 2027-02-01
"""

import re
import sys
from collections.abc import Iterator
from datetime import date
from pathlib import Path

NOTE = re.compile(r"# (?:TODO|FIXME|XXX|HACK)(?:\((\d{4}-\d\d-\d\d)\))?:? *(.*)")


def notes(folder: Path) -> Iterator[tuple[date | None, str, str]]:
    """The day, the place and the words of every note."""
    for file in sorted(folder.rglob("*.py")):
        for number, line in enumerate(file.read_text().splitlines(), start=1):
            if found := NOTE.search(line):
                day = date.fromisoformat(found[1]) if found[1] else None
                yield day, f"{file.name}:{number}", found[2]


def check(folder: Path, today: date) -> list[str]:
    """What has to be done now: notes whose day has come, and notes without a day."""
    return [
        f"{place}  {f'since {day}' if day else 'no day'}: {words}"
        for day, place, words in notes(folder)
        if day is None or day <= today
    ]


def main() -> None:
    today = date.fromisoformat(sys.argv[1])
    todo = check(Path(__file__).parent / "shortcuts", today)
    print("\n".join(todo) or "nothing is due")
    sys.exit(bool(todo))


if __name__ == "__main__":
    main()
