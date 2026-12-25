"""Here, and only here, everything is plugged together. This is the only file that knows all."""

import sys
from collections.abc import Callable
from contextlib import closing
from datetime import datetime
from pathlib import Path

from .doors import guests, machines
from .doors.web import Answer, Door, Question, server
from .needs import Bank, Clock
from .office import Office
from .tools.card_bank import CardBank
from .tools.sqlite_shelf import SqliteShelf


def doors(path: Path, bank: Bank, now: Clock) -> dict[str, Door]:
    def at(answer: Callable[[Office, Question], Answer]) -> Door:
        def door(question: Question) -> Answer:
            with closing(SqliteShelf(path)) as shelf:  # a new one for every question
                return answer(Office(shelf, bank, now), question)

        return door

    return {"/api/": at(machines.answer), "/": at(guests.answer)}


def main(path: str, bank: str, port: str = "8000") -> None:
    plugged = doors(Path(path), CardBank(bank), datetime.now)
    server(plugged, int(port)).serve_forever()


if __name__ == "__main__":
    main(*sys.argv[1:])
