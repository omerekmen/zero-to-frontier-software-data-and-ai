"""Builds the history of the old program once more, and asks Git about a strange line."""

import os
import subprocess
import tempfile
from pathlib import Path

from nights import HERE

NOW = (HERE / "cellar" / "night.py").read_text()
RUI = """                if x[0] == "17":
                    b = 0
                else:
                    b = int(int(x[2]) * 0.2)
"""
CASH = """            elif x[1] == "cash":
                if x[0] == "17":
                    b = 0
                else:
                    b = int(int(x[2]) * 0.2)
                d[x[0]][1] = d[x[0]][1] + b
                d[x[0]][2] = d[x[0]][2] + 1
"""
SUNDAYS = """        if datetime.date.today().weekday() == 6:  # more on Sundays
            m = m + int(m * 0.1)
"""
PROMISE = """17 is Rui

He has lent us his car for the whole first week.
Maya has promised that he never pays a fee."""

# From the newest change to the oldest one: the day, the message, and what was there before.
CHANGES = [
    ("2017-12-11", "It works. Nobody touches it!", {" DO NOT TOUCH! (T.)": ""}),
    (
        "2017-09-17",
        "10 percent more on Sundays",
        {SUNDAYS: "", "import datetime\n": ""},
    ),
    (
        "2017-06-19",
        "5 euros from ten rides on",
        {"        if d[k][2] > 9:\n            m = m + 500\n": ""},
    ),
    ("2017-04-02", "Cash", {CASH: ""}),
    ("2017-03-10", PROMISE, {RUI: "                b = int(int(x[2]) * 0.2)\n"}),
    ("2017-03-06", "Pay the drivers", {}),
]


def git(folder: Path, *words: str, day: str = "2027-01-01") -> str:
    """Runs Git without the settings of this computer, so that everybody gets the same."""
    settings = {
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Tomás",
        "GIT_AUTHOR_EMAIL": "tomas@rides.example",
        "GIT_COMMITTER_NAME": "Tomás",
        "GIT_COMMITTER_EMAIL": "tomas@rides.example",
        "GIT_AUTHOR_DATE": f"{day}T18:00:00+0000",
        "GIT_COMMITTER_DATE": f"{day}T18:00:00+0000",
    }
    done = subprocess.run(
        ["git", "-c", "init.defaultBranch=main", *words],
        cwd=folder,
        env={**os.environ, **settings},
        check=True,
        capture_output=True,
        text=True,
    )
    return done.stdout


def build(folder: Path) -> None:
    """Goes back to the oldest version first, and then commits one after the other."""
    versions = [NOW]
    for _, _, before in CHANGES[:-1]:
        text = versions[-1]
        for new, old in before.items():
            text = text.replace(new, old)
        versions.append(text)
    git(folder, "init")
    for (day, message, _), text in reversed(list(zip(CHANGES, versions, strict=True))):
        compile(text, day, "exec")  # every version is a program
        (folder / "night.py").write_text(text)
        git(folder, "add", "night.py")
        git(folder, "commit", "-m", message, day=day)


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder)
        build(home)
        for command in (
            ["log", "--reverse", "--format=%as  %s"],
            ["log", "--reverse", "-S", '"17"', "--format=%as  %an%n%n%B"],
        ):
            shown = " ".join(f"'{w}'" if set(w) & set(' "%') else w for w in command)
            print(f"$ git {shown}")
            print(git(home, *command).rstrip() + "\n")


if __name__ == "__main__":
    main()
