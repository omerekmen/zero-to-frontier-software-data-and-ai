"""Builds typical mistakes into `lost`, one at a time, and looks which sieve holds them back.

    python3.15 break_it.py FOLDER      (a folder for the broken programs; it needs mypy and rustc, too)

The same small program stands here three times: in Python with plain numbers, in Python with types of its
own, and in Rust. The mistakes are the same everywhere, as far as the languages allow it.
"""

import csv
import re
import subprocess
import sys
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
TOKEN = re.compile(r'"[^"]*"|\w+|==|!=|<=|->|//|\s+|.')
TOKEN_RUST = re.compile(r'"[^"]*"|\w+|==|!=|<=|&&|->|//[^\n]*|\s+|.')
VARIABLES = {
    "on_the_shelf": ["thing", "today"],
    "is_mine": ["trips", "ride", "guest", "trip"],
    "answer": ["trips", "things", "ride", "guest", "today", "thing"],
    "days_left": ["thing", "today"],
    "bring_home": ["pieces", "metres"],
}
OTHER_WAY = {"<": "<=", "==": "!=", "+": "-", "-": "+", "and": "or", "&&": "||"}
SWAPS = [
    ("(thing, today)", "(today, thing)"),
    ("(trips, ride", "(ride, trips"),
    ("ride, guest)", "guest, ride)"),
]
FORGOTTEN = [  # in Python, and in Rust
    (r"    if not is_mine\(.*\n.*\n", "", "nobody asks whose ride it is"),
    (r"    if !is_mine\(.*\n.*\n    }\n", "", "nobody asks whose ride it is"),
    (r"(thing|trip)\.ride == ride (and|&&) ", "", "nobody looks at the ride"),
    (r" (and|&&) trip\.guest == guest", "", "nobody looks at the guest"),
    (
        r" (and|&&) on_the_shelf\(thing, today\)",
        "",
        "nobody asks whether it is still there",
    ),
    (
        r"not thing\.fetched and |!thing\.fetched && ",
        "",
        "it may have been fetched already",
    ),
    (
        r" and today - thing\.found < KEEP| && today\.0 - thing\.found\.0 < KEEP",
        "",
        "it lies there for ever",
    ),
    (r"max\(0, (KEEP.*)\)", r"\1", "days left may be below zero"),
    (r"0\.max\((KEEP.*)\)", r"\1", "days left may be below zero"),
    (r"max\(0, pieces - 3\)", "(pieces - 3)", "one piece becomes cheaper"),
    (r"0\.max\(pieces - 3\)", "(pieces - 3)", "one piece becomes cheaper"),
]


def bodies(text: str) -> Iterator[tuple[str, int, int]]:
    """Name, beginning and end of every body of a function."""
    for head in re.finditer(
        r"(?:def|pub fn) (\w+)[^:]*?\(.*?(?:\]|\w)?\s*(?::|\{)\n", text, re.DOTALL
    ):
        name = head[1]
        begin = re.compile(
            r"(?:\) -> [^\n]*|^\) -> .*)(?::|\{)\n", re.MULTILINE
        ).search(text, head.start())
        assert begin
        end = re.compile(r"\n\n|\n}\n|\Z").search(text, begin.end())
        assert end
        yield name, begin.end(), end.start()


def mistakes(text: str) -> Iterator[tuple[str, str, str]]:
    """Kind, a few words, and the broken program."""

    tokens = TOKEN_RUST if "pub fn" in text else TOKEN

    def change(at: int, old: str, new: str) -> str:
        return text[:at] + new + text[at + len(old) :]

    for name, begin, end in bodies(text):
        before = ""
        for token in tokens.finditer(text, begin, end):
            word, at = token[0], token.start()
            if word.isspace() or word.startswith(('"', "//")):
                continue
            field = before == "."
            if (
                word in VARIABLES[name]
                and not field
                and before != "|"
                and before != "for"
            ):
                for other in VARIABLES[name]:
                    if other != word:
                        yield (
                            "mixed up",
                            f"{name}: {other} for {word}",
                            change(at, word, other),
                        )
            elif re.fullmatch(r"[a-z]\w*", word) and (
                field or text[token.end()] == "("
            ):
                yield "invented", f"{name}: {word}_of", change(at, word, word + "_of")
            elif word in OTHER_WAY:
                yield (
                    "the other way round",
                    f"{name}: {OTHER_WAY[word]} for {word}",
                    change(at, word, OTHER_WAY[word]),
                )
            elif word.isdigit() and not field:
                yield (
                    "wrong number",
                    f"{name}: {int(word) + 1} for {word}",
                    change(at, word, str(int(word) + 1)),
                )
            before = word
        for old, new in SWAPS:
            for call in re.finditer(re.escape(old), text[begin:end]):
                yield (
                    "swapped",
                    f"{name}: {new}",
                    change(begin + call.start(), old, new),
                )
    for pattern, instead, words in FORGOTTEN:
        for found in re.finditer(pattern, text):
            yield (
                "forgotten",
                words,
                text[: found.start()] + found.expand(instead) + text[found.end() :],
            )


def run(*command: str | Path, folder: Path) -> bool:
    done = subprocess.run(command, cwd=folder, capture_output=True, check=False)
    return done.returncode == 0


def python(folder: Path) -> str:
    if not run(
        sys.executable,
        "-m",
        "mypy",
        "--strict",
        "--cache-dir",
        ".cache",
        "lost.py",
        folder=folder,
    ):
        return "types"
    for tests in ("happy", "strict"):
        if not run(sys.executable, "-B", f"{tests}.py", folder=folder):
            return tests
    return "nobody"


def rust(folder: Path) -> str:
    if not run(
        "rustc", "--edition=2024", "--crate-type=rlib", "lost.rs", folder=folder
    ):
        return "types"
    for tests in ("happy", "strict"):
        build = run(
            "rustc",
            "--edition=2024",
            f"{tests}.rs",
            "--extern=lost=liblost.rlib",
            folder=folder,
        )
        if not build or not run(folder / tests, folder=folder):
            return tests
    return "nobody"


def main(place: Path) -> None:
    own = (HERE / "lost.py").read_text()
    plain = re.sub(r'(?m)^(Ride|Guest|Day) = NewType\("\w+", int\)', r"\1 = int", own)
    plain = plain.replace("from typing import NewType\n", "")
    texts = {"plain": plain, "own types": own, "rust": (HERE / "lost.rs").read_text()}
    work = []
    for version, text in texts.items():
        ending, look = ("rs", rust) if version == "rust" else ("py", python)
        for number, (kind, words, broken) in enumerate(
            [("none", "as it is", text), *mistakes(text)]
        ):
            folder = place / version.replace(" ", "_") / f"{number:03}"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f"lost.{ending}").write_text(broken)
            for tests in ("happy", "strict"):
                (folder / f"{tests}.{ending}").write_text(
                    (HERE / f"{tests}.{ending}").read_text()
                )
            work.append((version, kind, words, look, folder))
    with ThreadPoolExecutor(2) as pool:
        results = pool.map(lambda job: job[3](job[4]), work)
        rows = [
            (version, kind, words, result)
            for (version, kind, words, _, _), result in zip(work, results, strict=True)
        ]
    with (HERE / "mistakes.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["version", "kind", "what", "held back by"])
        writer.writerows(rows)
    print(len(rows) - len(texts), "mistakes in", len(texts), "programs")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
