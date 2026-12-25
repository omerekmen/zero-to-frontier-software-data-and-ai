"""Ana gets out, and somewhere on the way, the power fails. What happens to her money?"""

import tempfile
from contextlib import suppress
from datetime import datetime
from pathlib import Path
from types import TracebackType

from rides.model.money import Money
from rides.office import NO, Office
from rides.tools.sqlite_shelf import SqliteShelf


class PowerCut(BaseException):
    pass


class Power:
    """It fails after so many steps that nobody can take back. Or it does not fail at all."""

    def __init__(self, after: int = 0) -> None:
        self.after, self.steps = after, 0

    def step(self) -> None:
        self.steps += 1
        if self.steps == self.after:
            raise PowerCut


class WeakShelf(SqliteShelf):
    def __init__(self, path: Path, power: Power) -> None:
        super().__init__(path)
        self.power = power

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        old = self.db.total_changes
        super().__exit__(kind, error, trace)
        if self.db.total_changes != old and error is None:
            self.power.step()


class RealBank:
    """What it has taken, it has taken. If it gets the number of the bill, it can compare."""

    def __init__(self, *, compares: bool) -> None:
        self.compares, self.power = compares, Power()
        self.taken: list[int] = []

    def charge(self, bill: int, guest: str, amount: Money) -> None:
        if not (self.compares and bill in self.taken):
            self.taken.append(bill)
        self.power.step()


class StepByStep(Office):
    def get_out(self, number: int) -> Money:
        with self.shelf as boxes:
            news = self.trip_with(number, boxes).get_out(number)
        with self.shelf as boxes:
            self.tell(news, boxes)
            guest, amount = boxes.guests[number], boxes.bills[number].amount
        self.bank.charge(number, guest, amount)
        with self.shelf as boxes:
            boxes.bills[number].pay(0)
        return amount


class AllInOne(Office):
    def get_out(self, number: int) -> Money:
        with self.shelf as boxes:
            self.tell(self.trip_with(number, boxes).get_out(number), boxes)
            bill = boxes.bills[number]
            self.bank.charge(number, boxes.guests[number], bill.amount)
            bill.pay(0)
        return bill.amount


WAYS: list[tuple[str, type[Office], list[str]]] = [
    ("step by step", StepByStep, ["the trip", "the bill", "the bank", "the stamp"]),
    ("all in one", AllInOne, ["the bank", "everything else"]),
    ("paper, bank, paper", Office, ["trip and bill", "the bank", "the stamp"]),
]


def play(kind: type[Office], after: int) -> str:
    """The power fails after so many steps. Then the light goes on, and Ben taps again."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "rides.db"
        bank = RealBank(compares=kind is Office)
        now = datetime(2026, 12, 18, 22, 4)
        shelf = WeakShelf(path, Power())
        office = kind(shelf, bank, lambda: now)
        office.ask("ana", 4.2)
        office.accept(1, driver=8, minutes=9)
        office.get_in(1)

        shelf.power = bank.power = Power(after)
        with suppress(PowerCut):
            if after:  # otherwise, it was dark before anybody could do anything
                office.get_out(1)
        shelf.close()

        shelf, bank.power = WeakShelf(path, Power()), Power()
        with suppress(*NO):  # Ben's phone has not heard anything, so it asks again
            kind(shelf, bank, lambda: now).get_out(1)
        with shelf as boxes:
            written, unpaid = 1 in boxes.bills, boxes.unpaid()
        shelf.close()
    if len(bank.taken) == 2:
        return "she pays twice"
    if not written:
        return "nobody writes a bill"
    if not bank.taken:
        return "nobody collects the money"
    return "she has paid, and the bill says no" if unpaid else "right"


def main() -> None:
    for title, kind, steps in WAYS:
        print(title)
        for after, step in enumerate(["nothing", *steps]):
            print(f"  the power fails after {step:16} {play(kind, after)}")


if __name__ == "__main__":
    main()
