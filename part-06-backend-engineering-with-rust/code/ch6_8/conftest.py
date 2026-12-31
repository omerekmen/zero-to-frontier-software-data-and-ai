"""Nobody waits for ever, and a test does not either."""

import os
import signal
from collections.abc import Iterator

import pytest


def too_long(*_: object) -> None:
    """Interrupts whatever the test is waiting for."""
    raise TimeoutError("this will never come")


@pytest.fixture(autouse=True)
def patience() -> Iterator[None]:
    """If something is still missing after half a minute, the test says no."""
    before = signal.signal(signal.SIGALRM, too_long)
    signal.alarm(int(os.environ.get("PATIENCE", "30")))
    yield
    signal.alarm(0)
    signal.signal(signal.SIGALRM, before)
