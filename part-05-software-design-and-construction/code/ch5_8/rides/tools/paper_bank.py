"""A bank for tests. It takes no money, but it writes down who has paid."""

from ..model.money import Money
from ..needs import Refused


class PaperBank:
    def __init__(self, *without_money: str) -> None:
        self.without_money = without_money
        self.paid: dict[int, tuple[str, Money]] = {}

    def charge(self, bill: int, guest: str, amount: Money) -> None:
        if guest in self.without_money:
            raise Refused(guest)
        self.paid.setdefault(bill, (guest, amount))
