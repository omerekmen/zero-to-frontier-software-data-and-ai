"""We leave one line out. Which test notices it?

    uv run --frozen ../ch6_8/board.py python missing.py

A door can be open without anybody noticing it: everybody who has a key still comes in. So for every
line that protects something, there has to be a test that says no if this line is gone."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PORTER, GATE, RIGHTS = (
    f"rides/crates/{name}/src" for name in ("porter", "gate", "rights")
)
SLIPS, DIGITS, BADGE = (f"{PORTER}/{name}.rs" for name in ("slips", "digits", "badge"))
KEYS, LETTER, PEOPLE = (f"{PORTER}/{name}.rs" for name in ("keys", "letter", "people"))
WISHES, BROWSER = f"{RIGHTS}/wishes.rs", f"{GATE}/browser.rs"

MISSING: dict[str, tuple[str, str, str]] = {
    "nothing": (SLIPS, "", ""),
    "digits: five tries": (
        SLIPS,
        "    if redis.call('HINCRBY', KEYS[1], 'wrong', 1) >= 5 then redis.call('DEL', KEYS[1]) end\n",
        "",
    ),
    "digits: only once": (SLIPS, "return redis.call('DEL', KEYS[1])", "return 1"),
    "digits: ten messages a day": (DIGITS, "> MESSAGES", "> MESSAGES * 1_000"),
    "a question: only once": (SLIPS, '"GETDEL"', '"GET"'),
    "a new key: the question of this person": (
        KEYS,
        '"door:new-key:{person}:{name}"',
        '"door:new-key:{name}"',
    ),
    "a second key: only with a key": (
        WISHES,
        "_ if self.keys == 0 || self.waited",
        "_ if self.keys < 99 || self.waited",
    ),
    "a proof: at most five minutes old": (
        f"{RIGHTS}/lib.rs",
        " || !fresh",
        " || (!fresh && false)",
    ),
    "a letter: for our house": (
        LETTER,
        "        looks.set_audience(&[&self.site.origin]);\n",
        "        looks.validate_aud = false;\n",
    ),
    "a letter: of the right kind": (
        LETTER,
        "head.typ.as_deref() != Some(KIND) || ",
        "",
    ),
    "a letter: only once": (
        LETTER,
        "if !self.slips.put(",
        "if false && !self.slips.put(",
    ),
    "a badge: the old one goes": (
        f"{GATE}/lib.rs",
        "        porter.leave(&old).await.map_err(|_| Sorry::NotNow)?;\n",
        "        let _ = old;\n",
    ),
    "a badge: too old if nobody uses it": (BADGE, " AND seen + idle > now()", ""),
    "the bell at the door": (
        f"{PORTER}/lib.rs",
        "            porter.has_rung(ring.payload());\n",
        "            let _ = ring;\n",
    ),
    "a browser: only from our own pages": (BROWSER, "ours == Some(false) || ", ""),
    "a browser: never two badges": (
        BROWSER,
        "ours.next().is_none().then_some(badge)",
        "Some(badge)",
    ),
    "a visit: only his own ones": (
        WISHES,
        "if me == courier => ",
        "if !me.is_empty() && !courier.is_empty() => ",
    ),
    "two managers: one after the other": (
        PEOPLE,
        "guest = $1 FOR UPDATE",
        "guest = $1",
    ),
}


def look(here: Path) -> list[str]:
    """Which tests say no?"""
    words = [
        "cargo",
        "build",
        "--release",
        "-q",
        "--locked",
    ]  # the tests have no patience for this
    words += ["--workspace", "--bins", "--examples"]
    subprocess.run(words, cwd=here / "rides", check=True)
    words = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=no"]
    done = subprocess.run(
        [*words, "test_porter.py"],
        cwd=here,
        check=False,
        capture_output=True,
        text=True,
    )
    if " passed" not in done.stdout:
        raise SystemExit(done.stdout)
    return re.findall(r"^(?:FAILED|ERROR) \S+?::(\S+)", done.stdout, re.MULTILINE)


def main() -> None:
    os.environ["CARGO_TARGET_DIR"] = (
        os.environ.get("CARGO_TARGET_DIR", "target") + "-missing"
    )
    built = shutil.ignore_patterns(
        "target", "out", "stacks", "orms", "*.out", "__pycache__"
    )
    print(f"{'without this line':42}{'tests that say no'}")
    with TemporaryDirectory(prefix="missing-") as name:
        root, ours = HERE.parents[2], HERE.parent.relative_to(HERE.parents[2])
        curve = Path("part-04-how-software-works/code/ch4_9")
        for folder in (
            curve,
            *(ours / f"ch6_{chapter}" for chapter in (1, 2, 3, 4, 5, 6, 8, 9)),
        ):
            # Every file gets a new time, because Cargo looks at the time, and not at the content.
            copy = Path(name) / folder
            shutil.copytree(
                root / folder, copy, ignore=built, copy_function=shutil.copyfile
            )
        here = Path(name) / ours / HERE.name
        for about, (file, old, new) in MISSING.items():
            place, text = here / file, (here / file).read_text()
            assert not old or text.count(old) in (1, 2), about
            place.write_text(text.replace(old, new) if old else text)
            names = look(here)
            place.write_text(text)
            more = f", and {len(names) - 1} more" if len(names) > 1 else ""
            shown = (
                names[0].removeprefix("test_").replace("_", " ") + more
                if names
                else "-"
            )
            print(f"{about:42}{shown}", flush=True)


if __name__ == "__main__":
    main()
