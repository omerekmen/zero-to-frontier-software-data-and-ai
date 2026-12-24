"""What does a change cost? Compares the files before and after it, as `git diff` does."""

from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).parent
CHANGES = {"kind": "a new kind of ride", "question": "a new question"}


def cost(before: str, after: str) -> tuple[int, int, int]:
    """In how many places, how many new lines, and how many old lines had to go?"""
    old, new = (
        [line for line in text.splitlines() if line.strip()] for text in (before, after)
    )
    changes = [
        change
        for change in SequenceMatcher(None, old, new, autojunk=False).get_opcodes()
        if change[0] != "equal"
    ]
    added = sum(end - start for _, _, _, start, end in changes)
    gone = sum(end - start for _, start, end, _, _ in changes)
    return len(changes), added, gone


if __name__ == "__main__":
    print(f"{'':<32}places   new lines   old lines gone")
    for change, name in CHANGES.items():
        for style in ("classes", "functions"):
            before = (HERE / f"{style}.py").read_text()
            after = (HERE / f"{style}_{change}.py").read_text()
            places, added, gone = cost(before, after)
            print(f"{name:<20}{style:<12}{places:>6}{added:>12}{gone:>17}")
