"""How large are real programs? It counts the letters in all files with code, in the newest state.

python3.15 sizes.py FOLDER      (the clones of measure.py; these five need their files, too)
"""

import csv
import subprocess
import sys
from pathlib import Path

PROGRAMS = ("cargo", "scikit-learn", "django", "numpy", "pandas")
CODE = {".py", ".pyx", ".pxd", ".pyi", ".rs", ".c", ".h", ".cpp", ".hpp", ".js", ".src"}


def main(clones: Path) -> None:
    rows = []
    for name in PROGRAMS:
        tree = ["git", "-C", str(clones / name), "ls-tree", "-r", "-l", "-z", "HEAD"]
        listed = subprocess.run(tree, capture_output=True, check=True).stdout.decode()
        sizes = []
        for entry in listed.split("\0")[:-1]:
            details, path = entry.split("\t", 1)
            if Path(path).suffix in CODE:
                sizes.append(int(details.split()[3]))
        rows.append((name, len(sizes), sum(sizes)))
    with (Path(__file__).parent / "sizes.csv").open("w", newline="") as file:
        csv.writer(file, lineterminator="\n").writerows(
            [("program", "files", "letters"), *rows]
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
