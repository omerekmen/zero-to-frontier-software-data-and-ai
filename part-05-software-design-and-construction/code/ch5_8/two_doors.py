"""Two guests do the same at the same moment, at two doors. Do they pay the same?"""

import json
import os
import re
import sqlite3
import tempfile
from collections.abc import Callable
from contextlib import closing
from datetime import datetime, timedelta
from unittest.mock import patch

from page import hotel, page
from rides.doors import guests, machines
from rides.doors.web import Question
from rides.office import Office
from rides.tools.memory_shelf import MemoryShelf
from rides.tools.paper_bank import PaperBank

TAP = datetime(2026, 12, 18, 22, 4)
NINE = timedelta(minutes=9)  # this is how long the driver needs, he says
SCENES = {
    "after 3 minutes": TAP + timedelta(minutes=3),
    "after 8 minutes": TAP + timedelta(minutes=8),
    "the driver is 11 minutes late": TAP + NINE + timedelta(minutes=11),
}
TABLE = """CREATE TABLE requests (number INTEGER PRIMARY KEY, guest TEXT, asked TEXT,
    driver INTEGER, promised TEXT, cancelled INTEGER)"""


def cents(answer: str) -> int:
    """Finds the amount in a page or in JSON."""
    if answer.startswith("{"):
        return int(json.loads(answer)["cents"])
    amount = re.search(r"([\d.]+) €", answer)
    return round(100 * float(amount[1])) if amount else 0


def before(cancel: Callable[[str], str], body: str, now: datetime) -> int:
    """To test one rule, we need a folder, a database, a false clock and a false network."""
    old = os.getcwd()
    with tempfile.TemporaryDirectory() as folder:
        os.chdir(folder)
        with closing(sqlite3.connect("rides.db", autocommit=True)) as db:
            db.execute(TABLE)
            row = (1, "ana", TAP.isoformat(), 8, (TAP + NINE).isoformat(), 0)
            db.execute("INSERT INTO requests VALUES (?, ?, ?, ?, ?, ?)", row)
        module = cancel.__module__
        with (
            patch(f"{module}.datetime", wraps=datetime) as clock,
            patch(f"{module}.urlopen"),
        ):
            clock.now.return_value = now
            answer = cancel(body)
        os.chdir(old)
    return cents(answer)


def after(question: Question, now: datetime) -> int:
    """Now the clock is an argument, and there is only one place that knows the rule."""
    times = iter([TAP, TAP, now])
    office = Office(MemoryShelf(), PaperBank(), lambda: next(times))
    office.ask("ana", 4.2)
    office.accept(1, driver=8, minutes=9)
    door = machines if question.path.startswith("/api") else guests
    return cents(door.answer(office, question).body)


def main() -> None:
    form, message = "number=1", '{"number": 1}'
    web = Question("POST", "/cancel", form)
    api = Question("POST", "/api/requests/1/cancel")
    print(f"{'':32}{'one page, one copy':^22}{'two doors, one office':^24}")
    print(
        f"{'she changes her mind':32}{'page':>9}{'hotel':>9}{'guests':>13}{'hotels':>9}"
    )
    for scene, now in SCENES.items():
        old = before(page.cancel, form, now), before(hotel.cancel, message, now)
        new = after(web, now), after(api, now)
        numbers = "".join(
            f"{cents / 100:{width}.2f}"
            for cents, width in zip(old + new, (9, 9, 13, 9), strict=True)
        )
        print(f"{scene:32}{numbers}")


if __name__ == "__main__":
    main()
