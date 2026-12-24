"""Somebody changes the program, and forgets one place. Who notices it? This needs mypy."""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent


def say(*command: str) -> str:
    """The last line that a program prints, without the names of files."""
    run = subprocess.run(
        [sys.executable, *command], capture_output=True, text=True, check=False
    )
    lines = (run.stdout + run.stderr).strip().splitlines()
    errors = [line for line in lines if "error: " in line] or lines[-1:]
    return errors[0].split("error: ")[-1] if errors else "(nothing)"


def forget(file: str, forgotten: str, then: str) -> None:
    """Takes a piece out of a program, adds a line at its end, and asks both of them."""
    text = (HERE / file).read_text()
    assert text.count(forgotten) == 1
    with tempfile.TemporaryDirectory() as folder:
        program = Path(folder) / file
        program.write_text(text.replace(forgotten, "") + then)
        print(f"{file}\n  {then.strip()}")
        print("    Python:", say(str(program)))
        checker = say("-m", "mypy", "--strict", "--cache-dir", folder, str(program))
        print("    mypy:  ", checker)


if __name__ == "__main__":
    forget(
        "classes_question.py",
        "\n    def co2(self) -> int:\n        return 120 * self.km\n",
        "\n\nprint(Airport(12).price())\n",
    )
    forget(
        "functions_kind.py",
        "        case Hourly(hours):\n            return 60 * hours\n",
        "\n\nprint(minutes(Hourly(3)))\n",
    )
