"""Reads wishes, and asks what everybody will ask later. Then, it is more expensive.

Usage: python3.15 wishes.py [wishes.txt]
"""

import re
import sys
from pathlib import Path
from typing import NamedTuple

QUESTIONS = {
    "fast": "how fast, and for how many of a hundred?",
    "soon": "until when?",
    "easy": "for whom, and how do we see it?",
    "often": "how often?",
    "many": "how many?",
    "some": "which ones?",
    "modern": "what would be different?",
    "robust": "against what?",
    "should": "must it, or may it?",
    "if possible": "who decides whether it is possible?",
    "etc.": "what else?",
}


class Wish(NamedTuple):
    number: int
    text: str
    check: str


def read(text: str) -> list[Wish]:
    """A wish begins with its number. The line below may say how we will check it."""
    parts = re.findall(r"^(\d+)\s+(.+)\n?((?:[ \t]+.*\n?)*)", text, re.MULTILINE)
    return [
        Wish(int(n), line, below.partition("check:")[2].strip())
        for n, line, below in parts
    ]


def questions(wish: Wish) -> list[str]:
    said = wish.text.lower()
    open_ = [
        f"{word}: {ask}"
        for word, ask in QUESTIONS.items()
        if re.search(rf"\b{re.escape(word)}", said)
    ]
    if not wish.check:
        if " and " in said:
            open_.append("and: are these two wishes?")
        open_.append("no check: how will we see that it is done?")
    return open_


def main(path: Path) -> None:
    wishes = read(path.read_text())
    for wish in wishes:
        print(f"{wish.number}  {wish.text}")
        for question in questions(wish):
            print(f"     {question}")
    clear = sum(not questions(wish) for wish in wishes)
    print(f"\n{clear} of {len(wishes)} can be built")


if __name__ == "__main__":
    main(
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).with_name("wishes.txt")
    )
