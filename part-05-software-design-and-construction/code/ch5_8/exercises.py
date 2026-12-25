"""The programs behind some of the answers."""

import tomllib
from datetime import datetime, timedelta
from pathlib import Path

import rings
from plug import CannotBuild, Plugs
from rides.model.money import Money
from rides.needs import Bank, Clock, Shelf
from rides.office import NO, Office, Unknown
from rides.tools.memory_shelf import MemoryShelf
from rides.tools.paper_bank import PaperBank

HERE = Path(__file__).parent
TAP = datetime(2026, 12, 18, 22, 4)


def sms(office: Office, text: str) -> str:
    """Exercise 4: a door for old telephones. CANCEL 7, and nothing else."""
    match text.upper().split():
        case ["CANCEL", number] if number.isdigit():
            try:
                return f"Request {number} is cancelled. You pay {office.cancel(int(number))}."
            except Unknown:
                return f"We do not know request {number}."
            except NO as no:
                return f"Sorry, {no}."
    return "Please write CANCEL and your number, for example CANCEL 7."


def exercise_4() -> None:
    office = Office(MemoryShelf(), PaperBank(), lambda: TAP)
    office.ask("ana", 4.2)
    for text in ("cancel 1", "cancel 1", "cancel 7", "help"):
        print(f"   {text:9} {sms(office, text)}")
    files = rings.read(HERE / "rides")
    files["doors/sms.py"] = "from ..office import NO, Office\n"
    rules = tomllib.loads((HERE / "rings.toml").read_text())
    print(f"   {len(rings.against(files, rules))} arrows against the rules")


def cancel_after(wait: timedelta) -> Money:
    times = iter([TAP, TAP, TAP + wait])
    office = Office(MemoryShelf(), PaperBank(), lambda: next(times))
    office.ask("ana", 4.2)
    office.accept(1, driver=8, minutes=9)
    return office.cancel(1)


def exercise_5() -> None:
    for wait in (timedelta(minutes=5), timedelta(minutes=5, seconds=1)):
        print(f"   after {wait}: {cancel_after(wait)}")


def exercise_9() -> None:
    files = rings.read(HERE / "rides")

    def reach() -> str:
        noticed = sum(len(rings.who_notices(files, file)) for file in files)
        return f"{noticed / len(files):.1f} of {len(files)} files, {noticed / len(files) ** 2:.0%}"

    print(f"   as it is:                       {reach()}")
    files["office.py"] = (
        "from .tools.sqlite_shelf import SqliteShelf\n" + files["office.py"]
    )
    print(f"   if the office knows its shelf:  {reach()}")
    files["model/billing.py"] = (
        "from ..office import Office\n" + files["model/billing.py"]
    )
    print(f"   and if a bill knows the office: {reach()}")


class LoudBank:
    """Exercise 10: it wants to tell the office when a card is refused."""

    def __init__(self, office: Office) -> None:
        self.office = office

    def charge(self, bill: int, guest: str, amount: Money) -> None:
        print(f"{guest} pays {amount} for {bill}")


def exercise_10() -> None:
    def clock() -> Clock:
        return datetime.now

    plugs = Plugs()
    plugs.offer(Office, Office)
    plugs.offer(Shelf, MemoryShelf)
    plugs.offer(Bank, LoudBank)
    plugs.offer(Clock, clock)
    try:
        plugs.build(Office)
    except CannotBuild as error:
        print(f"   {error}")


def main() -> None:
    for number, exercise in (
        (4, exercise_4),
        (5, exercise_5),
        (9, exercise_9),
        (10, exercise_10),
    ):
        print(f"{number}.")
        exercise()


if __name__ == "__main__":
    main()
