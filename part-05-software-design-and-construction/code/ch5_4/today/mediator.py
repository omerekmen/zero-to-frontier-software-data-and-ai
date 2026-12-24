"""Mediator. Free to change: the rules between people who do not talk to each other."""


class HeadWaiter:
    """There is one table at the window. The first guest in the row sits there."""

    def __init__(self) -> None:
        self.row: list[str] = []
        self.news: list[str] = []

    def comes(self, guest: str) -> None:
        self.row.append(guest)
        first = self.row[0] == guest
        self.news.append(f"{guest} {'sits at the window' if first else 'has to wait'}")

    def leaves(self, guest: str) -> None:
        was_first = self.row[0] == guest
        self.row.remove(guest)
        if was_first and self.row:
            self.news.append(f"{self.row[0]} sits at the window")


def show() -> list[str]:
    waiter = HeadWaiter()
    waiter.comes("ana")
    waiter.comes("ben")
    waiter.leaves("ana")
    return waiter.news
