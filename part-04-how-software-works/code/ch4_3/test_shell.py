"""Tests for the smallest shell. Each runs in a process of its own, as a user would start it."""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent


def shell(*lines: str) -> tuple[str, str]:
    done = subprocess.run(
        [sys.executable, "shell.py"],
        check=False,
        input="\n".join(lines),
        capture_output=True,
        text=True,
        cwd=HERE,
        timeout=20,
    )
    return done.stdout, done.stderr


def test_a_program_prints_its_words() -> None:
    assert shell("echo 610 cents") == ("610 cents\n[0]\n", "")


def test_words_in_quotes_stay_together() -> None:
    assert shell("printf '%s!' 'two words'")[0] == "two words![0]\n"


def test_pipes_connect_three_programs() -> None:
    out, _ = shell("cat rides.csv | grep Lisbon | wc -l")
    assert out.split() == ["3", "[0]"]


def test_a_large_flow_does_not_get_stuck() -> None:
    assert shell("seq 1000000 | tail -1")[0] == "1000000\n[0]\n"


def test_the_first_program_ends_when_nobody_reads_any_more() -> None:
    assert shell("yes | head -1")[0] == "y\n[0]\n"


def test_unknown_programs_give_127() -> None:
    assert shell("drive Lisbon") == ("[127]\n", "drive: No such file or directory\n")


def test_the_status_of_a_failure_and_of_a_signal() -> None:
    assert shell("sh -c 'exit 3'", "sh -c 'kill -9 $$'")[0] == "[3]\n[-9]\n"
