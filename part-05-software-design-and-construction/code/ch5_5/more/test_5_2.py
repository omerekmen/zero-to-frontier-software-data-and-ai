"""What nobody had asked the invoice of chapter 5.2."""

import subprocess
import sys
from datetime import datetime
from pathlib import Path

from invoice import is_night


def test_the_night_ends_at_six() -> None:
    assert is_night(datetime(2026, 11, 7, 5, 59))
    assert not is_night(datetime(2026, 11, 7, 6, 0))


def test_a_broken_file_is_named_on_the_screen(tmp_path: Path) -> None:
    month = tmp_path / "month.csv"
    month.write_text(
        "ordered_at,kind,km,end,seconds\n2026-11-07 12:00,city,seven,done,\n"
    )
    command = [sys.executable, "invoice.py", str(month)]
    run = subprocess.run(command, check=False, capture_output=True, text=True)
    assert run.returncode == 1
    assert "month.csv" in run.stderr
    assert "line 2: the kilometres must be a whole number" in run.stderr
