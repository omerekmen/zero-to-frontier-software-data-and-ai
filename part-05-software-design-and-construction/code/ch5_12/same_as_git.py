"""Does our merge decide like Git? We ask both the same 1,500 questions."""

import random
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from merge3 import merge


def change(rng: random.Random, base: list[str], who: str) -> list[str]:
    """Replace some lines, take some away, and add some."""
    result = []
    for n, line in enumerate(base):
        dice = rng.random()
        if dice < 0.08:
            result.append(f"{who} instead of {n}")
        elif 0.13 <= dice < 0.18:
            result += [line, f"{who} after {n}"]
        elif 0.18 <= dice < 0.21:
            result.append(f"the same idea for {n}")
        elif dice >= 0.21:
            result.append(line)
    return result


def ask_git(folder: Path, *versions: list[str]) -> tuple[str, int]:
    names = ("base", "ours", "theirs")
    for name, version in zip(names, versions, strict=True):
        (folder / name).write_text("".join(f"{line}\n" for line in version))
    command = ["git", "merge-file", "-p", "-q", "ours", "base", "theirs"]
    done = subprocess.run(
        command, cwd=folder, capture_output=True, text=True, check=False
    )
    return done.stdout, done.returncode


def compare(cases: int, seed: int = 512) -> dict[str, int]:
    rng = random.Random(seed)
    names = ("no question", "of these, the same text")
    found = dict.fromkeys((*names, "questions", "of these, Git asks, too"), 0)
    with TemporaryDirectory() as folder:
        for _ in range(cases):
            base = [f"line {n}" for n in range(rng.randint(1, 25))]
            ours, theirs = change(rng, base, "Rui"), change(rng, base, "Fatma")
            text, asks = ask_git(Path(folder), base, ours, theirs)
            lines, questions = merge(base, ours, theirs)
            if questions:
                found["questions"] += 1
                found["of these, Git asks, too"] += asks > 0
            else:
                found["no question"] += 1
                same = text == "".join(f"{line}\n" for line in lines)
                found["of these, the same text"] += same and asks == 0
    return found


def main() -> None:
    for name, number in compare(1_500).items():
        print(f"{name:26}{number:5}")


if __name__ == "__main__":
    main()
