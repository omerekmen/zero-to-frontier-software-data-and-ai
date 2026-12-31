"""We leave something out. Which test notices it?

    uv run --frozen ../ch6_6/shelf.py python board.py python missing.py

We copy everything into an empty folder, take a few lines away there, and let all tests look at it: those
of the chapters 6.4 and 6.6, the new ones at the door, and those inside of the crates.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
NOTES = "rides/crates/notes/src/lib.rs"
OFFICE = "rides/crates/office/src/lib.rs"
SHELF = "rides/crates/shelf/src/lib.rs"

type Lines = list[tuple[str, str, str]]
WIPE = "        desk.room.wipe(key);\n    }\n\n    /// Something has changed, and we have to look"
NOTE_FIRST = """                    shelf.has_changed(number);
                    let _ = found.send(number);"""
NOTE_LAST = """                    let _ = found.send(number);
                    shelf.has_changed(number);"""
MOMENT = "                    sleep(Duration::from_millis(1)).await;\n"
MISSING: dict[str, Lines] = {
    "nothing": [],
    "nobody wipes a note, it only gets too old": [
        (
            NOTES,
            WIPE,
            WIPE.replace("        desk.room.wipe(key);\n", "        let _ = key;\n"),
        ),
        (
            NOTES,
            "        desk.room.wipe_where(|key, note| which(key, &note.answer));\n",
            "",
        ),
        (NOTES, "mut which: impl", "which: impl"),
        (
            NOTES,
            "        desk.heard += 1;\n    }",
            "        desk.heard += 1;\n        let _ = which;\n    }",
        ),
    ],
    "the bell: only the house that changes something wipes": [
        (OFFICE, "                    shelf.has_changed(number);\n", ""),
        (
            OFFICE,
            "                _ => shelf.has_changed(number),\n",
            "                _ => {}\n",
        ),
    ],
    "the order: first whoever waits, and then the note": [
        (OFFICE, NOTE_FIRST, NOTE_LAST)
    ],
    "the same, and a millisecond in between": [
        (OFFICE, NOTE_FIRST, NOTE_LAST.replace(";\n", ";\n" + MOMENT, 1)),
    ],
    "our own wipe: also here, only the bell says it": [
        (
            SHELF,
            "            self.notes.lists.wipe(&guest.cast_unsigned());\n",
            "            let _ = guest;\n",
        ),
        (
            SHELF,
            "        self.notes.lists.wipe(&guest.0);\n        asked\n",
            "        asked\n",
        ),
    ],
    "the sleep: the line is cut, and we go on": [
        (OFFICE, "        shelf.sleep();\n", ""),
    ],
    "the count of the rings": [
        (
            NOTES,
            "desk.awake && desk.heard == since.0",
            "desk.awake && desk.heard >= since.0",
        ),
    ],
    "the guest: one note for everybody": [
        (SHELF, "notes.get(&guest.0)", "notes.get(&0)"),
        (SHELF, "notes.keep(heard, guest.0,", "notes.keep(heard, 0,"),
    ],
}


def copy(folder: Path) -> None:
    """Everything that our tests need, and nothing that somebody has built.

    Every file gets a new time. Cargo looks at the time, and not at the content. With the old times,
    it took the broken crate of the last run for the untouched one of this run. For the same reason,
    `main` lets it build in a folder of its own, so that nobody else ever finds a broken crate.
    """
    built = shutil.ignore_patterns(
        "target", "out", "stacks", "orms", "*.out", "__pycache__"
    )
    for chapter in range(1, 9):
        name = f"ch6_{chapter}"
        if chapter != 7:
            shutil.copytree(
                HERE.parent / name,
                folder / name,
                ignore=built,
                copy_function=shutil.copyfile,
            )


def look(here: Path) -> dict[str, int]:
    """How many tests say no, and where do they come from?"""
    rides = here / "rides"
    words = [
        "cargo",
        "build",
        "--release",
        "-q",
        "--locked",
        "--workspace",
        "--bins",
        "--examples",
    ]
    subprocess.run(words, cwd=rides, check=True)  # the tests have no patience for this
    said = ""
    for which in (
        ["notes"],
        ["shelf@0.8.0", "--test", "own_writes", "--", "--include-ignored"],
    ):
        words = ["cargo", "test", "-q", "--locked", "--release", "-p", *which]
        crate = subprocess.run(
            words, cwd=rides, check=False, capture_output=True, text=True
        )
        assert "error: could not compile" not in crate.stderr, crate.stderr
        said += crate.stdout
    words = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=no"]
    door = subprocess.run(
        [*words, "test_old_promises.py", "test_notes.py"],
        cwd=here,
        check=False,
        capture_output=True,
        text=True,
        env=os.environ | {"PATIENCE": "8"},
    )
    names = {
        name
        for name in re.findall(r"^(?:FAILED|ERROR) (\S+)", door.stdout, re.MULTILINE)
    }
    if "error" in door.stdout and not names:
        raise SystemExit(door.stdout)
    inside = re.findall(r"^    (?:\w+::)*(\w+)$", said, re.MULTILINE)
    old = {name for name in names if "old_promises" in name}
    print(sorted(names), sorted(set(inside)), file=sys.stderr)
    return {
        "6.4 and 6.6": len(old),
        "6.8": len(names - old),
        "crates": len(set(inside)),
    }


def main() -> None:
    """One change after the other, always from the same beginning."""
    print(f"{'so many tests say no':56}{'6.4 and 6.6':>14}{'6.8':>8}{'the crates':>12}")
    os.environ["CARGO_TARGET_DIR"] = (
        os.environ.get("CARGO_TARGET_DIR", "target") + "-missing"
    )
    with TemporaryDirectory(prefix="missing-") as name:
        copy(Path(name))
        here = Path(name) / "ch6_8"
        for about, lines in MISSING.items():
            before = {file: (here / file).read_text() for file, _, _ in lines}
            for file, old, new in lines:
                text = (here / file).read_text()
                assert text.count(old) == 1, (file, old, text.count(old))
                (here / file).write_text(text.replace(old, new))
            found = look(here)
            print(
                f"{about:56}{found['6.4 and 6.6']:>14}{found['6.8']:>8}{found['crates']:>12}",
                flush=True,
            )
            for file, text in before.items():
                (here / file).write_text(text)


if __name__ == "__main__":
    main()
