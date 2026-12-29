"""The answers that need a broken copy of the server: change one place, and ask the tests."""

import os
import re
import shutil
import signal
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from house import HERE, OLD, ask, office, server

OFFICE = "crates/rides/src/office.rs"
SERVER = "crates/rides/src/server.rs"
ARCHIVE = "crates/archive/src/lib.rs"
STOPS = "crates/rides/examples/stops.rs"
FREE = """            if let Some(lying) = self.shelf().get_mut(&thing) {
                lying.wish = None;
            }
"""
KEEP = """    money.keep();
    courier.keep();
"""
WAIT = "    world.receipt().await;\n"
LIMIT = "match timeout(LETTER, whole_letter(&mut phone)).await {"
NO_LIMIT = "match Ok::<_, ()>(whole_letter(&mut phone).await) {"
BELL = "        self.shared.bell.notify_one();\n        Ticket(yard.put)"
STORED = "self.archive.wait(ticket).await.map_err(No::from);\n"
FALLS = '                assert!(receipt.is_err(), "a mistake of ours");\n'
PATIENCE = 60


def cargo(house: Path, *words: str) -> list[str]:
    """The call of cargo, with a folder of its own for the broken copies."""
    target = Path(os.environ.get("CARGO_TARGET_DIR", house / "target")) / "broken"
    return ["cargo", *words, "--target-dir", str(target)]


def tests(house: Path) -> str:
    """Which tests are red? If they say nothing for a minute, this is an answer, too."""
    call = cargo(house, "test", "-q", "--workspace")
    subprocess.run([*call, "--no-run"], cwd=house, check=True)
    pipe, no = subprocess.PIPE, subprocess.DEVNULL
    with subprocess.Popen(
        call, cwd=house, stdout=pipe, stderr=no, text=True, process_group=0
    ) as run:
        try:
            said, _ = run.communicate(timeout=PATIENCE)
        except subprocess.TimeoutExpired:
            os.killpg(run.pid, signal.SIGKILL)  # cargo, and the tests that it has begun
            return f"   after {PATIENCE} seconds, the tests are still waiting"
    red = sorted(set(re.findall(r"^    (\w[\w:]+)$", said, re.MULTILINE)))
    return "   red: " + (", ".join(red) or "none")


def stops(house: Path) -> str:
    """What does the guard say now, at every stop?"""
    call = cargo(house, "run", "-q", "-p", "rides", "--example", "stops")
    said = subprocess.run(
        call, cwd=house, stdout=subprocess.PIPE, text=True, check=True
    )
    guard = said.stdout.partition("with a guard")[2].partition("a task of its own")[0]
    return "\n".join("   " + line.strip() for line in guard.strip().splitlines())


def taps(house: Path) -> str:
    """Ana taps three times. What does she hear, and what stands on the disk?"""
    call = cargo(house, "build", "-q")
    subprocess.run(call, cwd=house, check=True)
    with (
        office() as folder,
        server(Path(call[-1]) / "debug" / "rides", folder) as rides,
    ):
        heard = [ask(rides.port, "POST /things/3/bring", "ana-17") for _ in range(3)]
        last = (folder / "day.log").read_text().splitlines()[-1]
    says = "\n".join(f"   Ana taps: {status} {body}" for status, body, _ in heard)
    return f"{says}\n   the last line on the disk: {last}"


@dataclass
class Change:
    """Somebody means it well, and changes one file."""

    says: str
    file: str
    swaps: list[tuple[str, str]]
    look: Callable[[Path], str]


CHANGES = [
    Change(
        "8. The guard lets go only after the receipt",
        STOPS,
        [(KEEP + WAIT, WAIT + KEEP)],
        stops,
    ),
    Change(
        "11. She may try again before the money is back",
        OFFICE,
        [
            (FREE, ""),
            ("        if failed {\n", "        if failed {\n" + FREE),
        ],
        tests,
    ),
    Change(
        "12a. A letter may take as long as it likes",
        SERVER,
        [(LIMIT, NO_LIMIT)],
        tests,
    ),
    Change(
        "12b. Nobody rings the bell in the yard",
        ARCHIVE,
        [(BELL, "        Ticket(yard.put)")],
        tests,
    ),
    Change(
        "14. The work falls over as soon as it is stored",
        OFFICE,
        [(STORED, STORED + FALLS)],
        taps,
    ),
]


def swap(file: Path, swaps: list[tuple[str, str]]) -> None:
    """Exchange pieces of a file, each of them exactly once."""
    text = file.read_text()
    for old, new in swaps:
        if text.count(old) != 1:
            raise ValueError(f"{file.name} has changed: {old}")
        text = text.replace(old, new)
    file.write_text(text)


def main() -> None:
    """One copy of both chapters for every change."""
    for change in CHANGES:
        with TemporaryDirectory(prefix="broken-") as name:
            house = Path(name) / HERE.name / "rides"
            # shutil.copy gives every file a new date, so cargo builds it again
            no = shutil.ignore_patterns("target")
            shutil.copytree(HERE / "rides", house, ignore=no, copy_function=shutil.copy)
            (Path(name) / "ch6_1").symlink_to(OLD.parent)
            swap(house / change.file, change.swaps)
            print(change.says)
            print(change.look(house), flush=True)


if __name__ == "__main__":
    main()
