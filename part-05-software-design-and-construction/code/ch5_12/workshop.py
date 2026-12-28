"""A repository in a temporary folder, for our experiments. Nothing outside is touched."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import TracebackType
from typing import Self


class Workshop:
    """Real Git, but always with the same names and times. So the output is the same."""

    def __init__(self) -> None:
        self.room = TemporaryDirectory()
        self.folder = Path(self.room.name)
        self.clock = 0
        self.git("init", "-q", "-b", "main")

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        self.room.cleanup()

    def run(
        self, *command: str, who: str = "Oscar"
    ) -> subprocess.CompletedProcess[str]:
        """Run a command in the folder, whether it goes well or not."""
        time = f"2027-01-{4 + self.clock // 24:02}T{self.clock % 24:02}:00:00+00:00"
        house = {name: os.environ[name] for name in ("PATH",) if name in os.environ}
        rules = {
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": who,
            "GIT_AUTHOR_EMAIL": f"{who.lower()}@rides.example",
            "GIT_AUTHOR_DATE": time,
            "GIT_COMMITTER_NAME": who,
            "GIT_COMMITTER_EMAIL": f"{who.lower()}@rides.example",
            "GIT_COMMITTER_DATE": time,
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        return subprocess.run(
            command,
            cwd=self.folder,
            env=house | rules,
            capture_output=True,
            text=True,
            check=False,
        )

    def git(self, *args: str, who: str = "Oscar") -> str:
        done = self.run("git", *args, who=who)
        if done.returncode:
            raise RuntimeError(done.stdout + done.stderr)
        return done.stdout

    def write(self, files: dict[str, str]) -> None:
        for name, text in files.items():
            (self.folder / name).write_text(text)

    def save(self, message: str, files: dict[str, str], who: str = "Oscar") -> None:
        """Write files, and make a commit of them, an hour after the last one."""
        self.write(files)
        self.clock += 1
        self.git("add", "-A", who=who)
        self.git("commit", "-q", "-m", message, who=who)

    def tests(self) -> tuple[bool, str]:
        """Do all the files test_*.py run through? And if not, what do they say?"""
        for file in sorted(self.folder.glob("test_*.py")):
            done = self.run(sys.executable, file.name)
            if done.returncode:
                return False, done.stderr.splitlines()[-1]
        return True, "all is well"
