"""A stand-in that says yes to everything, and one that knows its part."""

from collections.abc import Callable
from typing import Any
from unittest.mock import Mock, create_autospec

from service.bank import Bank

STAND_INS: dict[str, Callable[[], Any]] = {
    "Mock()": Mock,
    "create_autospec(Bank)": lambda: create_autospec(Bank, instance=True),
}
CALLS: dict[str, Callable[[Any], object]] = {
    "bank.charge('card of ana', 990)": lambda bank: bank.charge("card of ana", 990),
    "bank.chrage('card of ana', 990)": lambda bank: bank.chrage("card of ana", 990),
    "bank.charge('card of ana')": lambda bank: bank.charge("card of ana"),
    "bank.charge(990, 'card of ana')": lambda bank: bank.charge(990, "card of ana"),
}


def says(bank: Any, call: Callable[[Any], object]) -> str:
    try:
        call(bank)
    except (AttributeError, TypeError) as problem:
        return type(problem).__name__
    return "yes"


def main() -> None:
    print(f"{'':33}" + "".join(f"{name:23}" for name in STAND_INS).rstrip())
    for text, call in CALLS.items():
        answers = (f"{says(make(), call):23}" for make in STAND_INS.values())
        print(f"{text:33}" + "".join(answers).rstrip())


if __name__ == "__main__":
    main()
