"""Three ways to send a long text by SMS. An SMS has room for 160 characters."""

from parts.month import statement
from parts.needs import Post
from parts.ride import Ride

ROOM = 160


class Phone:
    """What a guest sees on his screen."""

    def __init__(self) -> None:
        self.screen: list[str] = []


class CuttingSms(Phone):
    """Gives less than a Post has promised."""

    def send(self, to: str, text: str) -> None:
        self.screen.append(text[:ROOM])


class RefusingSms(Phone):
    """Asks for more than a Post may ask."""

    def send(self, to: str, text: str) -> None:
        if len(text) > ROOM:
            raise ValueError(f"an SMS has only room for {ROOM} characters")
        self.screen.append(text)


class PatientSms(Phone):
    """Keeps the promise: everything arrives, in as many pieces as it needs."""

    def send(self, to: str, text: str) -> None:
        for start in range(0, len(text), ROOM):
            self.screen.append(text[start : start + ROOM])


class RideShelf:
    """Twelve rides of a guest. This is all that a statement needs."""

    def rides(self) -> list[Ride]:
        return [Ride(4700 + i, "+351911111111", "ben", 895) for i in range(12)]

    def add(self, ride: Ride) -> None:
        raise NotImplementedError


if __name__ == "__main__":
    for phone in (CuttingSms(), RefusingSms(), PatientSms()):
        post: Post = phone
        print(f"--- {type(phone).__name__}")
        try:
            statement("+351911111111", RideShelf(), post)
        except ValueError as error:
            print(f"ValueError: {error}")
        for text in phone.screen:
            print("..." + text[-40:].replace("\n", " / "))
