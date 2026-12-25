"""An old function leaves, and nobody has to change everything on the same day."""

import warnings
from linecache import getline


def fee_for(driver: str, cents: int) -> int:
    """The new one. It stands next to the old one for a while."""
    return 0 if driver == "17" else int(cents * 0.2)


@warnings.deprecated("take fee_for(driver, cents)")
def fee(cents: int) -> int:
    """The old one. It only calls the new one, so there is one truth."""
    return fee_for("nobody", cents)


def receipt() -> int:
    return fee_for("4", 1240)  # has moved already


def month() -> int:
    return fee(1240)


def office() -> int:
    return fee(800)


def main() -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        print(receipt() + month() + office(), "cents")
    for one in caught:
        line = getline(one.filename, one.lineno).strip()
        print(f"line {one.lineno}: {line}   <- {one.message}")


if __name__ == "__main__":
    main()
