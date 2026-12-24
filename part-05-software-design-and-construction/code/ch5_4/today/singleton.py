"""Singleton. There is only one, and everybody can reach it."""


class Till:
    def __init__(self) -> None:
        self.cents = 0

    def take(self, cents: int) -> None:
        self.cents += cents


till = Till()


def show() -> list[str]:
    before = till.cents
    till.take(300)
    till.take(250)
    return [f"in the till: {(till.cents - before) / 100:.2f} euros"]
