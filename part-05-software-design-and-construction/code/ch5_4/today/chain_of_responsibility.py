"""Chain of responsibility. Free to change: who takes care of something."""


def waiter(cents: int) -> str | None:
    return "waiter" if cents <= 500 else None


def chef(cents: int) -> str | None:
    return "chef" if cents <= 2000 else None


def owner(_: int) -> str | None:
    return "owner"


COLLEAGUES = [waiter, chef, owner]


def refund(cents: int) -> str:
    name = next(answer for ask in COLLEAGUES if (answer := ask(cents)))
    return f"{cents / 100:.2f} euros: the {name} gives them back"


def show() -> list[str]:
    return [refund(cents) for cents in [300, 1500, 9000]]
