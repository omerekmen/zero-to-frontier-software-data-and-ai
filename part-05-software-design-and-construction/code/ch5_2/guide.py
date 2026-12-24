"""Two linters read all Python files of a folder: ours, and ruff.

python3.15 guide.py FOLDER RUFF    the second word is the path of the program ruff
"""

import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from shutil import which

from lint import lint


def ours(files: list[Path]) -> Counter[str]:
    """Names and numbers are taken out of the messages, so that equal remarks can be counted."""
    remarks: Counter[str] = Counter()
    for file in files:
        for _, message in lint(file.read_text()):
            what = re.sub(r"^\S+ has \d+", "a function has too many", message)
            what = re.sub(
                r"the name \S+ (.*) \d+ lines", r"a short name \1 many lines", what
            )
            what = re.sub(r"does \S+ mean", "does this number mean", what)
            remarks[re.sub(r"nobody uses \S+", "nobody uses this argument", what)] += 1
    return remarks


def theirs(folder: str, ruff: str) -> str:
    options = ["--isolated", "--no-cache", "--target-version", "py315", "--statistics"]
    command = [str(Path(which(ruff) or ruff).absolute()), "check", *options, "."]
    return subprocess.run(
        command, cwd=folder, capture_output=True, text=True, check=False
    ).stdout


if __name__ == "__main__":
    folder, ruff = sys.argv[1:]
    files = sorted(Path(folder).rglob("*.py"))
    start = time.perf_counter()
    remarks = ours(files)
    middle = time.perf_counter()
    answer = theirs(folder, ruff)
    end = time.perf_counter()
    print(f"{len(files)} files")
    print(f"our linter: {middle - start:.2f} s")
    for what, number in remarks.most_common():
        print(f"{number:6}  {what}")
    print(f"ruff: {end - middle:.2f} s")
    print(answer)
