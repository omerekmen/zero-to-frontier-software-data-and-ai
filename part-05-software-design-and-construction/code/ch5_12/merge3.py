"""A merge of three versions in twenty lines. It does the same as Git."""

from collections.abc import Sequence
from difflib import SequenceMatcher

from one_line import BEFORE, LENA, SELIM, changed


def found_again(old: Sequence[str], new: Sequence[str]) -> dict[int, int]:
    """Which line of the old version stands where in the new one?"""
    blocks = SequenceMatcher(None, old, new, autojunk=False).get_matching_blocks()
    return {b.a + i: b.b + i for b in blocks for i in range(b.size)}


def merge(
    base: Sequence[str], ours: Sequence[str], theirs: Sequence[str]
) -> tuple[list[str], int]:
    """All lines, and the number of places where somebody has to decide."""
    here, there = found_again(base, ours), found_again(base, theirs)
    quiet = [n for n in range(len(base)) if n in here and n in there]
    result: list[str] = []
    questions = o = a = b = 0
    for n in [*quiet, len(base)]:
        a_end, b_end = here.get(n, len(ours)), there.get(n, len(theirs))
        before, one, two = base[o:n], ours[a:a_end], theirs[b:b_end]
        if one == before:
            result += two  # only the others have changed something here, or nobody
        elif two in (before, one):
            result += one  # only we have, or both have done the same
        else:
            questions += 1
            result += ["<<<<<<<", *one, "=======", *two, ">>>>>>>"]
        result += base[n : n + 1]
        o, a, b = n + 1, a_end + 1, b_end + 1
    return result, questions


def main() -> None:
    versions = [BEFORE, changed(LENA), changed(SELIM)]
    lines, questions = merge(*(text.splitlines() for text in versions))
    print("\n".join(lines))
    print(f"\n{questions} place where somebody has to decide")


if __name__ == "__main__":
    main()
