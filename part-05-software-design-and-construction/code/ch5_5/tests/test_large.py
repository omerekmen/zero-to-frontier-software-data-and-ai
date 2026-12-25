"""Large tests: the whole program, started as in real life, and asked from outside."""

import json
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
from helpers import toy_bank


@contextmanager
def rides(folder: Path) -> Iterator[str]:
    """Starts the program, waits until it says its address, and stops it at the end."""
    command = [sys.executable, "-B", "-m", "service.main", str(folder / "rides.db")]
    with toy_bank([]) as bank:
        program = subprocess.Popen([*command, bank], stdout=subprocess.PIPE, text=True)
        with program:
            assert program.stdout
            try:
                yield program.stdout.readline().strip()
            finally:
                program.terminate()


def ask(url: str, **body: Any) -> Any:
    with urlopen(Request(url, json.dumps(body).encode()), timeout=5) as answer:
        return json.load(answer)


def test_from_the_order_to_the_price(tmp_path: Path) -> None:
    with rides(tmp_path) as address:
        number = ask(f"{address}/rides", guest="ana", card="card of ana")["ride"]
        answer = ask(f"{address}/rides/{number}/finish", km=7, hour=14)
    assert answer == {"cents": 990}


def test_after_a_restart_the_ride_is_still_there(tmp_path: Path) -> None:
    with rides(tmp_path) as address:
        number = ask(f"{address}/rides", guest="ana", card="card of ana")["ride"]
    with rides(tmp_path) as address:
        assert ask(f"{address}/rides/{number}/finish", km=7, hour=14)


def test_an_unknown_ride_is_not_a_crash(tmp_path: Path) -> None:
    with rides(tmp_path) as address, pytest.raises(HTTPError, match="404"):
        ask(f"{address}/rides/8/finish", km=7, hour=14)
