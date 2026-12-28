"""How many changes say that an assistant has helped? This program reads only the messages of the commits.

    python3.15 measure.py FOLDER      (a folder with clones of the ten programs, named as below)

A clone without files is enough:
    git clone --bare --single-branch --filter=tree:0 --shallow-since=2025-01-01 ADDRESS pandas

It writes who.csv (month by month) and programs.csv (which state we have read).
"""

import csv
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
PROGRAMS = (
    "pandas",
    "scikit-learn",
    "cpython",
    "pytorch",
    "linux",
    "ruff",
    "numpy",
    "rust",
    "django",
    "cargo",
)
FIRST = "2025-01"

# A line such as `Co-authored-by: Claude Opus 5.5 <...>`, `Assisted-by: LLM` or `Generated with [Claude Code]`.
LINE = re.compile(
    r"^\W*(?:co-?authored-by|assisted-by|generated-by|generated with|ai-assisted)\b(.*)$",
    re.IGNORECASE | re.MULTILINE,
)
# People are called Claude, Devin and Jules, too. So the first name alone is not enough.
ASSISTANT = re.compile(
    r"claude (?:code|opus|sonnet|haiku|fable|mythos|\d)|claude:|:claude|claude\W*<noreply@anthropic|\(claude\)|\[claude"
    r"|copilot|chatgpt|codex|cursor\b|gemini[ :-]|antigravity|devin[ -]ai|google-labs-jules|\bopencode|\baider\b"
    r"|^\W*(?:an )?(?:llm|ai)\b",
    re.IGNORECASE,
)


def named(message: str) -> list[str]:
    return [line for line in LINE.findall(message) if ASSISTANT.search(line)]


def main(clones: Path) -> None:
    months, programs, forms = [], [], Counter[str]()
    for name in PROGRAMS:

        def git(*words: str, folder: Path = clones / name) -> str:
            done = subprocess.run(
                ["git", "-C", folder, *words], capture_output=True, check=True
            )
            return done.stdout.decode(errors="replace").strip()

        every, those, people = Counter[str](), Counter[str](), Counter[str]()
        log = git(
            "log", "--no-merges", f"--since={FIRST}-01", "--format=%x1e%cs%x1f%an%x1f%B"
        )
        for entry in log.split("\x1e")[1:]:
            day, person, message = entry.split("\x1f", 2)
            month = day[:7]
            if month < FIRST:
                continue
            every[month] += 1
            if lines := named(message):
                those[month] += 1
                people[person] += 1
                forms.update(
                    {
                        re.sub(r"<.*|\d.*", "", line).strip(" :[]*").lower()[:40]
                        for line in lines
                    }
                )
        months += [(name, month, every[month], those[month]) for month in sorted(every)]
        largest = max(people.values(), default=0)
        programs.append((name, git("rev-parse", "HEAD")[:12], git("log", "-1", "--format=%cs"),
                         every.total(), those.total(), len(people), largest))  # fmt: skip
    for file, head, rows in (
        ("who.csv", ("program", "month", "changes", "named"), months),
        (
            "programs.csv",
            ("program", "commit", "day", "changes", "named", "people", "largest"),
            programs,
        ),
    ):
        with (HERE / file).open("w", newline="") as out:
            csv.writer(out, lineterminator="\n").writerows([head, *rows])
    print("the forms that we have found most often:", forms.most_common(12))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
