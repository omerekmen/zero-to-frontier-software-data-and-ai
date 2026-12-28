"""Clara is new, and Oscar is not here today. She asks the folder of decisions."""

import re
import shutil
import tempfile
from pathlib import Path

from why import Folder

HERE = Path(__file__).parent
QUESTIONS = (
    ("Why is the price in cents?", "cents", "Context"),
    ("Why is there no GraphQL?", "graphql", "Not chosen"),
    ("Why does the map live in a house of its own?", "map house", "Context"),
)


def ask(folder: Folder) -> None:
    for question, words, part in QUESTIONS:
        page = folder.ask(words)[0]
        sentences = re.split(r"(?<=[.])\s+", page.parts[part])
        reason = " ".join(" ".join(sentences[:2]).split())
        print(f"{question}\n   page {page.number}: {reason}")


def change(file: Path, old: str, new: str) -> None:
    text = file.read_text(encoding="utf-8")
    if old not in text:
        raise ValueError(old)
    file.write_text(text.replace(old, new), encoding="utf-8")


def new_page(here: Path) -> None:
    """Later, she adds a page. She works on a copy, and checks it after every step."""
    pages, code = here / "decisions", here / "rides"
    shutil.copytree(HERE / "decisions", pages)
    shutil.copytree(HERE / "rides", code, ignore=shutil.ignore_patterns("__pycache__"))

    shutil.copy(next((HERE / "later").glob("0011-*.md")), pages)
    check(here, "puts page 11 into the folder")
    old = pages / "0002-we-count-money-in-cents.md"
    change(old, "accepted on 2024-05-06", "superseded by 11 on 2026-12-21")
    check(here, "changes one line of page 2, and nothing else in it")
    change(code / "prices.py", "decision 2", "decision 11")
    check(here, "changes the first line of prices.py")


def check(here: Path, step: str) -> None:
    faults = list(Folder(here / "decisions", here).check())
    print(f"\nClara {step}", *faults or ["everything is in order"], sep="\n   ")


def main() -> None:
    ask(Folder(HERE / "decisions", HERE))
    with tempfile.TemporaryDirectory() as folder:
        new_page(Path(folder))


if __name__ == "__main__":
    main()
