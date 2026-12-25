"""Which of 100 changes has broken the program? Git asks only seven times."""

import re
import sys
import tempfile
from pathlib import Path

from attic import git
from nights import HERE

GOOD = (HERE / "finished.py").read_text()
CHECK = """import datetime, sys
sys.path.insert(0, ".")
import night
ten = [("5", "card", 1000)] * 10
sys.exit(night.settle(ten, datetime.date(2027, 5, 3)) != {"5": 8500})
"""


def build(folder: Path) -> None:
    """A hundred small changes. Nearly all of them only add a line of text."""
    git(folder, "init")
    text = GOOD
    for number in range(101):
        message = "Add a note"
        text += f"# note {number}\n"
        if number == 63:
            message = "Tidy up a little"
            text = text.replace(">= BUSY_DAY", "> BUSY_DAY")
        (folder / "night.py").write_text(text)
        git(folder, "add", "night.py")
        git(folder, "commit", "-m", f"{number} {message}")


def first_bad() -> tuple[list[str], str]:
    """The questions of Git with their answers, and the change that it has found."""
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder, "repository")
        home.mkdir()
        build(home)
        check = Path(folder, "check.py")
        check.write_text(CHECK)
        git(home, "bisect", "start", "HEAD", "HEAD~100")
        git(home, "bisect", "run", sys.executable, "-B", str(check))
        log = git(home, "bisect", "log")
        found = git(home, "show", "--no-patch", "--format=%s", "refs/bisect/bad")
    asked = re.findall(r"# (good|bad): \[\w+\] (\d+)", log)[2:]
    return [f"change {number}: {answer}" for answer, number in asked], found.strip()


def main() -> None:
    questions, found = first_bad()
    print("\n".join(questions))
    print(f"the first bad change: {found}")


if __name__ == "__main__":
    main()
