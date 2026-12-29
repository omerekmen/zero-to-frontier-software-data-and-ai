"""Somebody changes one line. Who notices, and when?

We copy our workspace into an empty folder, change it there, and look who complains: the compiler,
the test that holds the paper against `promise/`, or the guard.
"""

import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory

from guard import look
from houses import HERE


@dataclass
class Change:
    """One idea, and the lines that belong to it."""

    about: str
    lines: list[tuple[str, str, str]] = field(default_factory=list)
    scribe: bool = False


FIELDS = "rides/crates/counter/src/fields.rs"
COUNTER = "rides/crates/counter/src/lib.rs"
LETTERS = "rides/crates/rest/src/letters.rs"
PROTO = "promise/lost.proto"
CHANGES = [
    Change(
        "The counter has one more reason for a no",
        [
            (
                COUNTER,
                "    Full,\n}",
                "    Full,\n    /// It is Sunday.\n    Closed,\n}",
            ),
            (
                COUNTER,
                "            Self::Courier => Why",
                "            Self::Closed => WRONG,\n            Self::Courier => Why",
            ),
            (COUNTER, "use rules::Why;", "use rules::{WRONG, Why};"),
        ],
    ),
    Change(
        "An order has one more field: a room",
        [
            (
                COUNTER,
                "    pub floor: Option<Floor>,\n",
                "    pub floor: Option<Floor>,\n    /// The room.\n    pub room: Option<Bell>,\n",
            )
        ],
    ),
    Change(
        "In JSON, nobody has to say a name any more",
        [(LETTERS, "must ring: Bell", "may ring: Bell")],
    ),
    Change(
        "A name at the bell has at most 20 signs, not 40",
        [(FIELDS, "longest: 40", "longest: 20")],
    ),
    Change(
        "A name at the bell has at most 60 signs, not 40",
        [(FIELDS, "longest: 40", "longest: 60")],
    ),
    Change(
        "If there is nothing here, we say 410, not 404",
        [(LETTERS, "counter::Nothing => 404", "counter::Nothing => 410")],
    ),
    Change(
        "In gRPC, a thing has one more field: a colour",
        [
            (
                PROTO,
                "  Price price = 5;\n}\n\n// Something that is going",
                "  Price price = 5;\n  string colour = 6;\n}\n\n// Something that is going",
            )
        ],
        scribe=True,
    ),
    Change(
        "In gRPC, a floor is an int32, not a sint32",
        [(PROTO, "  optional sint32 floor = 3;", "  optional int32 floor = 3;")],
        scribe=True,
    ),
    Change(
        "In gRPC, a floor is not optional any more",
        [(PROTO, "  optional sint32 floor = 3;", "  sint32 floor = 3;")],
        scribe=True,
    ),
    Change(
        "In gRPC, `ring` is called `bell`",
        [(PROTO, "  string ring = 2;", "  string bell = 2;")],
        scribe=True,
    ),
]


def cargo(folder: Path, *words: str) -> tuple[str, str]:
    """What do the program and cargo say?"""
    env = {
        **os.environ,
        "CARGO_TARGET_DIR": str(folder / "out"),
        "CARGO_TERM_COLOR": "never",
    }
    call = ["cargo", *words]
    here = folder / "ch6_4/rides"
    done = subprocess.run(
        call, cwd=here, env=env, check=False, capture_output=True, text=True
    )
    return done.stdout, done.stderr


def try_(change: Change, folder: Path) -> list[str]:
    """Change the lines, ask everybody, and change them back."""
    before = {
        name: (folder / "ch6_4" / name).read_text() for name, _, _ in change.lines
    }
    lost = folder / "ch6_4/rides/crates/proto/src/lost.rs"
    written = lost.read_text()
    for name, old, new in change.lines:
        file = folder / "ch6_4" / name
        text = file.read_text()
        assert text.count(old) == 1, (name, old, text.count(old))
        file.write_text(text.replace(old, new))
    if change.scribe:
        cargo(folder, "run", "-q", "--locked", "-p", "scribe")
    _, said = cargo(folder, "check", "-q", "--locked", "--keep-going", "-p", "house")
    broken = sorted(set(re.findall(r"could not compile `(\w+)`", said)))
    if broken:
        found = [f"the compiler: {' and '.join(broken)}"]
    else:
        promise = folder / "ch6_4/promise"
        paper, _ = cargo(folder, "run", "-q", "--locked", "-p", "house", "--", "paper")
        (promise / "openapi.json").write_text(paper)
        found = look(HERE / "promise", promise) or ["nobody, and nobody has to"]
    for name, text in before.items():
        (folder / "ch6_4" / name).write_text(text)
    lost.write_text(written)
    return found


def main() -> None:
    with TemporaryDirectory(prefix="changes-") as name:
        folder = Path(name)
        for part in ("rides", "promise"):
            shutil.copytree(HERE / part, folder / "ch6_4" / part)
        for part in ("ch6_1", "ch6_2", "ch6_3"):
            (folder / part).symlink_to(HERE.parent / part)
        for change in CHANGES:
            print(change.about)
            for line in try_(change, folder):
                print(f"    {line}")


if __name__ == "__main__":
    main()
