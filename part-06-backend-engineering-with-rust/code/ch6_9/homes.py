"""Opens the house with the real door. Its evening is still the one of chapter 6.4.

The tests of chapter 6.6 ask for a module with this name. So they get our house, and cannot notice it.
"""

import os
import re
import socket
import subprocess
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType

HERE = Path(__file__).resolve().parent


def older(name: str, file: str) -> ModuleType:
    """Opens a file of an older chapter that has the same name as one of ours."""
    place = spec_from_file_location(name, HERE.parent / file)
    assert place is not None
    assert place.loader is not None
    module = module_from_spec(place)
    place.loader.exec_module(module)
    return module


old = older("old_homes", "ch6_6/homes.py")  # it also finds the way to chapter 6.4

import houses
import own
from houses import House

type Shelves = Callable[[], str]
TODAY, fill, shelves = old.TODAY, old.fill, old.shelves
PEPPER = "a pepper for the tests, and never for a house"

__all__ = [
    "HERE",
    "House",
    "Shelves",
    "digits_for",
    "empty_board",
    "fill",
    "houses",
    "messages",
    "older",
    "opened",
    "own",
    "shelves",
]


def board() -> str:
    """The Redis that `board.py` has opened. Without it, the house finds nobody at this address."""
    return f"redis+unix://{os.environ.get('BOARD', '/there/is/nothing')}"


@contextmanager
def opened(shelf: str, bank: int = 250, **more: str) -> Iterator[House]:
    """Opens a house in front of this shelf, and closes it at the end, if it is still open."""
    program = houses.build(HERE / "rides") / "house"
    call = [str(program), "server", shelf, board(), "0", TODAY.isoformat(), str(bank)]
    environment = os.environ | {"PEPPER": PEPPER} | more
    with TemporaryDirectory(prefix="house-") as name:
        log = Path(name) / "house.log"
        with (
            log.open("w") as out,
            subprocess.Popen(
                call, stdin=subprocess.PIPE, stdout=out, stderr=out, env=environment
            ) as process,
        ):
            try:
                assert process.stdin is not None
                port = houses.port_of(process, log, "open at")
                yield House("rust", port, port, process, process.stdin, log)
            finally:
                process.kill()


def empty_board() -> None:
    """Wipes the whole board. So a new test begins with a new day."""
    with socket.socket(socket.AF_UNIX) as line:
        line.connect(os.environ["BOARD"])
        line.sendall(b"FLUSHALL\r\n")
        assert line.recv(100) == b"+OK\r\n"


def messages(house: House, phone: str) -> list[str]:
    """What the telephone company would have sent to this phone."""
    start = f"to {phone}: "
    return [
        line.removeprefix(start)
        for line in house.log.read_text().splitlines()
        if line.startswith(start)
    ]


def digits_for(house: House, phone: str, count: int = 1) -> str:
    """The six digits of the last message. It may need a moment to arrive."""
    for _ in range(100):
        if len(come := messages(house, phone)) >= count:
            found = re.match(r"\d{6}", come[-1])
            assert found is not None
            return found.group()
        time.sleep(0.02)
    raise AssertionError(f"nothing has come to {phone}")
