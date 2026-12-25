"""The same wish in Python. If the functions have types, mypy finds the two places."""


def fee_for(driver: str, cents: int, electric: set[str]) -> int:
    if driver == "17":
        return 0
    return int(cents * (0.15 if driver in electric else 0.2))


def money(driver: str, paid: str, cents: int) -> int:
    if paid == "cash":
        return -fee_for(driver, cents)
    return cents - fee_for(driver, cents)
