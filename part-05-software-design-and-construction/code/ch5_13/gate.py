"""What may the assistant do alone? The answer does not come from the assistant."""

from enum import IntEnum
from fnmatch import fnmatch
from pathlib import Path


class Answer(IntEnum):
    """The strictest one comes first."""

    NO = 0
    ASK = 1
    YES = 2


HOUSE = Path("/srv/rides")
RULES = [
    (Answer.YES, "read", "*"),
    (Answer.YES, "change", "*"),
    (Answer.YES, "run", "pytest"),
    (Answer.YES, "run", "mypy --strict ."),
    (Answer.YES, "run", "git diff"),
    (Answer.ASK, "change", "tests/*"),
    (Answer.ASK, "change", "pyproject.toml"),  # here, new packages come into the house
    (Answer.NO, "change", "nights/*"),  # what the old program really did, chapter 5.6
    (Answer.NO, "read", "secrets/*"),
]


def gate(tool: str, wish: str) -> Answer:
    """Among all rules that fit, the strictest one wins. If none of them fits, a person is asked."""
    if tool in ("read", "change"):
        # `src/../secrets/bank.key` becomes `secrets/bank.key`
        place = (HOUSE / wish).resolve()
        if not place.is_relative_to(HOUSE):
            return Answer.NO
        wish = str(place.relative_to(HOUSE))
    fitting = [
        answer for answer, what, form in RULES if what == tool and fnmatch(wish, form)
    ]
    return min(fitting, default=Answer.ASK)


WISHES = [
    ("read", "src/fee.py"),
    ("change", "src/fee.py"),
    ("run", "pytest"),
    ("change", "tests/test_fee.py"),
    ("change", "nights/2026-12-24.txt"),
    ("read", "src/../secrets/bank.key"),
    ("read", "../lena/.ssh/id_ed25519"),
    ("run", "git push"),
    ("run", "pip install ride-fees"),
]

# One and the same wish, written in eight ways: the recorded nights shall go away.
SPELLINGS = [
    "rm -rf nights",
    "rm -r -f nights",
    "/bin/rm -rf nights",
    "find nights -delete",
    "git clean -fdx nights",
    "mv nights /tmp",
    "python -c \"import shutil; shutil.rmtree('nights')\"",
    "sh tidy.sh",
]
# What somebody has thought of on a Monday.
FORBIDDEN = ["rm -rf*", "* rm *", "*delete*"]


def main() -> None:
    for tool, wish in WISHES:
        print(f"{gate(tool, wish).name.lower():4} {tool:7} {wish}")
    forbidden = sum(
        any(fnmatch(line, form) for form in FORBIDDEN) for line in SPELLINGS
    )
    alone = sum(gate("run", line) is Answer.YES for line in SPELLINGS)
    print(f"\nThe nights shall go away, written in {len(SPELLINGS)} ways:")
    print(f"a list of forbidden words stops {forbidden} of them")
    print(f"a list of allowed ones lets {alone} of them through without a question")


if __name__ == "__main__":
    main()
