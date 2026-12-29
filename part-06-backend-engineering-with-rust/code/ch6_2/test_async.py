"""The tests of the Python programs. The street and the server have their own tests, in Rust."""

import asyncio
import socket
from collections.abc import Callable, Coroutine
from pathlib import Path

import pytest

from exercises import swap
from house import letter, office
from others import World, in_her_hands, tidy
from strangers import still_there

HERE = Path(__file__).parent


type Work = Callable[[World], Coroutine[None, None, None]]


async def stop(work: Work, after: float) -> str:
    """Start a wish, stop it after a while, and look at the books a little later."""
    world = World()
    task = asyncio.create_task(work(world))
    await asyncio.wait([task], timeout=after)
    task.cancel()
    await asyncio.wait([task])
    await asyncio.sleep(0.2)
    return world.verdict()


@pytest.mark.parametrize("after", [0.01, 0.07])
def test_whoever_may_tidy_up_leaves_nothing_behind(after: float) -> None:
    assert asyncio.run(stop(tidy, after)) == "right, and nothing has happened"
    assert asyncio.run(stop(in_her_hands, after)).startswith("WRONG")


def test_if_nobody_stops_him_he_comes() -> None:
    assert asyncio.run(stop(tidy, 1)) == "right, and he comes"


def test_a_letter_ends_with_an_empty_line() -> None:
    assert letter("GET /things", "ana-17").endswith(b"Bearer ana-17\r\n\r\n")


def test_an_evening_has_three_files() -> None:
    with office() as folder:
        assert sorted(file.name for file in folder.iterdir()) == [
            "accounts.txt",
            "day.log",
            "trips.txt",
        ]


def test_a_line_that_is_dead() -> None:
    ours, theirs = socket.socketpair()
    assert still_there(ours)
    theirs.close()
    assert not still_there(ours)


def test_nobody_exchanges_what_is_not_there(tmp_path: Path) -> None:
    file = tmp_path / "office.rs"
    file.write_text("one two one")
    swap(file, [("two", "three")])
    assert file.read_text() == "one three one"
    with pytest.raises(ValueError, match="has changed"):
        swap(file, [("one", "four")])


@pytest.mark.parametrize("name", ["stops", "half_letter", "locked_out", "exercises"])
def test_programs_with_a_jumping_clock_need_no_time(name: str) -> None:
    """Their outputs are the same everywhere, so they stand in the chapter as they are."""
    text = (HERE / "rides" / f"{name}.out").read_text()
    assert text
    assert "panicked" not in text
