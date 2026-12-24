"""Three plugs that do not fit. mypy refuses all of them."""

from collections.abc import Sequence


class Post:
    def send(self, to: str, text: str) -> bool:
        return True


class OnlyNumbers(Post):
    """Asks for more: this one takes only telephone numbers."""

    def send(self, to: int, text: str) -> bool:
        return True


class SaysMaybe(Post):
    """Gives less: sometimes, there is no answer."""

    def send(self, to: str, text: str) -> bool | None:
        return None


class Vehicle: ...


class Bike(Vehicle): ...


class Car(Vehicle): ...


def park_a_car(garage: list[Vehicle]) -> None:
    garage.append(Car())


def count(garage: Sequence[Vehicle]) -> int:
    return len(garage)


bikes: list[Bike] = [Bike()]
count(bikes)
park_a_car(bikes)
