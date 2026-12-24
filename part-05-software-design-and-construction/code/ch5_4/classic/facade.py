"""Facade. Free to change: everything behind one door."""


class Kitchen:
    def cook(self, dish: str) -> str:
        return f"kitchen: {dish}"


class Bar:
    def pour(self, drink: str) -> str:
        return f"bar: {drink}"


class Till:
    def charge(self, cents: int) -> str:
        return f"till: {cents / 100:.2f} euros"


class Waiter:
    def __init__(self) -> None:
        self.kitchen = Kitchen()
        self.bar = Bar()
        self.till = Till()

    def lunch(self) -> list[str]:
        return [
            self.kitchen.cook("soup"),
            self.bar.pour("water"),
            self.till.charge(750),
        ]


def show() -> list[str]:
    return Waiter().lunch()
