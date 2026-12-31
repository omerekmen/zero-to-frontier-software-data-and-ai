"""There is a real door now, and whoever has a good badge may not notice it.

These are the tests of the chapters 6.4 and 6.6. We only open another house for them.
"""

from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest

import homes
import test_two_houses
from homes import Shelves, opened
from test_two_houses import *

# The file of chapter 6.6 has the same name as this one, and it brings along the tests of 6.4.
older = homes.older("older_promises", "ch6_6/test_old_promises.py")
globals().update({name: one for name, one in vars(older).items() if "test_" in name})
house, new = older.house, older.new


@pytest.fixture(autouse=True)
def our_own_program(monkeypatch: pytest.MonkeyPatch) -> None:
    """One of the tests opens the program by hand."""
    monkeypatch.setattr(test_two_houses, "HERE", homes.HERE)


def test_four_houses_open_at_once(new: Shelves) -> None:  # type: ignore[no-redef]
    """The old test knows how many changes there are. Now there is one more."""
    shelf = new()

    def look(_: int) -> int:
        with opened(shelf) as house:
            return int(house.ask("GET /v1/things/5").status)

    with ThreadPoolExecutor(4) as people:
        assert list(people.map(look, range(4))) == [200] * 4
    with psycopg.connect(shelf) as line:
        done = line.execute("SELECT version, description FROM _sqlx_migrations")
        assert sorted(done) == [(1, "shelf"), (2, "numbers"), (3, "bells"), (4, "door")]
