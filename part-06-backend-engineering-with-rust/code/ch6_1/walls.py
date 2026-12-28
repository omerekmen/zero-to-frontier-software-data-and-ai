"""What do the walls between the crates give us? Three mistakes that the compiler refuses, and
the crates that have to be built again after a change."""

import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple

from house import RIDES


class Mistake(NamedTuple):
    """Somebody replaces a piece of a file with something that looks harmless."""

    title: str
    file: str
    old: str
    new: str


MISTAKES = [
    Mistake(
        "The words want to know the things",
        "crates/words/Cargo.toml",
        "[lints]",
        "[dependencies]\nthings.workspace = true\n\n[lints]",
    ),
    Mistake(
        "The things want to know who is asking, and nobody has allowed it",
        "crates/things/src/lib.rs",
        "\nuse words::{Cents, Day, Ride};",
        "\nuse accounts::Accounts;\nuse words::{Cents, Day, Ride};",
    ),
    Mistake(
        "The office writes a receipt of its own, because the disk is slow",
        "crates/rides/src/office.rs",
        'let receipt = watch.station("store", || self.kept.wait(ticket))?;',
        "let receipt = Receipt(());",
    ),
]


def cargo(folder: Path, *words: str) -> subprocess.CompletedProcess[str]:
    """Run cargo in a copy, with a target folder of its own."""
    target = f"--target-dir={folder / 'target'}"
    line = ["cargo", words[0], "--quiet", "--offline", target, *words[1:]]
    return subprocess.run(line, check=False, cwd=folder, capture_output=True, text=True)


def refused(folder: Path, mistake: Mistake) -> str:
    """Make the mistake, ask cargo, and put everything back."""
    path = folder / mistake.file
    good = path.read_text()
    assert good.count(mistake.old) == 1
    path.write_text(good.replace(mistake.old, mistake.new))
    answer = cargo(folder, "check")
    path.write_text(good)
    assert answer.returncode != 0
    lines = answer.stderr.replace(str(folder), "...").splitlines()
    return "\n".join(line for line in lines[:12] if line.strip())


def built_again(folder: Path, crate: str) -> list[str]:
    """Which crates does cargo build again after a change in this one?"""
    cargo(folder, "build")
    source = folder / "crates" / crate / "src" / "lib.rs"
    source.write_text(source.read_text() + "\n// one more line\n")
    out = cargo(folder, "build", "--message-format=json").stdout
    messages = [json.loads(line) for line in out.splitlines()]
    return sorted(
        {
            m["target"]["name"]
            for m in messages
            if m["reason"] == "compiler-artifact" and not m["fresh"]
        }
    )


def main() -> None:
    """Make the three mistakes, and then one change in every crate."""
    with TemporaryDirectory(prefix="walls-") as name:
        folder = Path(name) / "rides"
        shutil.copytree(RIDES, folder, ignore=shutil.ignore_patterns("target"))
        for number, mistake in enumerate(MISTAKES, start=1):
            print(f"{number}. {mistake.title}\n\n{refused(folder, mistake)}\n")

        crates = sorted(path.name for path in (folder / "crates").iterdir())
        print("a change in   is a reason to build again")
        for crate in crates:
            again = built_again(folder, crate)
            print(f"{crate:14}{len(again)} of {len(crates)}: {', '.join(again)}")


if __name__ == "__main__":
    main()
