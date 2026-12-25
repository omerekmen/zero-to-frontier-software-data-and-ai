"""A small container: it builds an object together with everything that this object needs."""

import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, get_type_hints

from rides.needs import Bank, Clock, Shelf
from rides.office import Office
from rides.tools.card_bank import CardBank
from rides.tools.sqlite_shelf import SqliteShelf


class CannotBuild(Exception):
    pass


class Plugs:
    """It reads the type hints, and looks up who offers such a thing."""

    def __init__(self) -> None:
        self.makers: dict[Any, Callable[..., Any]] = {}
        self.log: list[str] = []

    def offer(self, need: Any, maker: Callable[..., Any]) -> None:
        self.makers[need] = maker

    def build(self, need: Any, path: tuple[Any, ...] = ()) -> Any:
        if need in path:
            circle = " needs ".join(one.__name__ for one in (*path, need))
            raise CannotBuild(f"a circle: {circle}")
        if need not in self.makers:
            who = path[-1].__name__ if path else "somebody"
            raise CannotBuild(f"{who} needs {need.__name__}, and nobody offers it")
        maker = self.makers[need]
        self.log.append(f"{'  ' * len(path)}{need.__name__}: {maker.__name__}")
        start = vars(maker)["__init__"] if isinstance(maker, type) else maker
        hints = get_type_hints(start)
        hints.pop("return", None)
        parts = {name: self.build(one, (*path, need)) for name, one in hints.items()}
        return maker(**parts)


@dataclass(frozen=True)
class Settings:
    path: Path
    bank: str


def open_shelf(settings: Settings) -> SqliteShelf:
    return SqliteShelf(settings.path)


def call_the_bank(settings: Settings) -> CardBank:
    return CardBank(settings.bank)


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:

        def settings() -> Settings:
            return Settings(Path(folder) / "rides.db", "http://bank.example")

        def clock() -> Clock:
            return datetime.now

        plugs = Plugs()
        plugs.offer(Office, Office)
        plugs.offer(Shelf, open_shelf)
        plugs.offer(Settings, settings)
        plugs.offer(Clock, clock)
        try:
            plugs.build(Office)
        except CannotBuild as error:
            print(f"at the first guest: {error}\n")

        plugs.offer(Bank, call_the_bank)
        plugs.log.clear()
        office = plugs.build(Office)
        print(*plugs.log, sep="\n")
        number, price = office.ask("ana", 4.2, shared=True)
        print(f"\nit works: request {number} costs {price}")
        office.shelf.close()


if __name__ == "__main__":
    main()
