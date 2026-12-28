"""The calculations behind the answer sketches."""

import subprocess
import sys
import tempfile
from fnmatch import fnmatch
from pathlib import Path

from desk import read
from drafts import worth
from gate import SPELLINGS
from helper import MINUTES, passing, right
from hidden import needed
from loop import helper, work, workshop
from steps import after
from worth import border

HERE = Path(__file__).parent


def one_more_test() -> list[int]:
    """Which single minute, added to 0, 3 and 10, leads the helper to the right program?"""
    return [
        minutes
        for minutes in MINUTES
        if passing({m: right(m) for m in (0, 3, 10, minutes)})[0][0]
        == tuple(right(m) for m in MINUTES)
    ]


def without_a_test() -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as folder:
        tools = workshop(Path(folder))
        del tools["test"]
        talk = work(helper, tools, "Three minutes of waiting are free ...")
    return len(talk[1::2]), talk[-1]["content"][0]["content"]


def nobody_notices() -> list[str]:
    """Only whole kilometres count now. Which of our tests see it?"""
    old, new = "PER_KILOMETRE * metres // 1000", "PER_KILOMETRE * (metres // 1000)"
    results = []
    with tempfile.TemporaryDirectory() as folder:
        text = (HERE / "sieves" / "lost.py").read_text()
        assert text.count(old) == 1
        (Path(folder) / "lost.py").write_text(text.replace(old, new))
        for tests in ("happy", "strict"):
            (Path(folder) / f"{tests}.py").write_text(
                (HERE / "sieves" / f"{tests}.py").read_text()
            )
            done = subprocess.run(
                [sys.executable, "-B", f"{tests}.py"],
                cwd=folder,
                capture_output=True,
                check=False,
            )
            results.append(f"{tests}: {'red' if done.returncode else 'green'}")
    return results


def main() -> None:
    values, text = passing({m: right(m) for m in (0, 3, 10)})[0]
    print(
        f"2. {text}: one minute costs {values[1]} cents. One of these minutes would help: {one_more_test()}"
    )
    rounds, last = without_a_test()
    print(
        f"4. After {rounds} answers, the loop stops it. The last thing that it has heard: {last}"
    )
    print(f"6. In one talk {read(90):,} tokens, in three talks {3 * read(30):,}")
    good = after(0.9, 0.2)
    print(f"7. One step {100 * good:.1f} %, twenty steps {100 * good**20:.0f} %")
    alone = [line for line in SPELLINGS if fnmatch(line, "python *")]
    print(f"8. Without a question: {alone}")
    print(f"9. {nobody_notices()}")
    print(
        f"12. {100 * border(180, 15, 30):.0f} %, and {100 * border(180, 15, 100):.0f} %"
    )
    print(
        f"15. at most {100 * (1 - 0.05 ** (1 / 720)):.2f} % (three divided by 720 is {300 / 720:.2f} %)"
    )
    print(
        f"16. {100 * worth(4, 0.1):.0f} % if we know nothing, {100 * worth(4, 0.1, 0.20, 0.14):.0f} % for the long real tasks.",
        end=" ",
    )
    print(
        f"One program needs {needed(0.02)} new tests, the best of 50 needs {needed(0.02, 50)}"
    )


if __name__ == "__main__":
    main()
