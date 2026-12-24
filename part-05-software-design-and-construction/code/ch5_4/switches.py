"""A ride with five switches. Every button checks something, and every check looks right."""


class Ride:
    def __init__(self) -> None:
        self.accepted = False
        self.driving = False
        self.finished = False
        self.cancelled = False
        self.paid = False

    def accept(self) -> None:
        if not self.cancelled:
            self.accepted = True

    def start(self) -> None:
        if self.accepted:
            self.driving = True

    def finish(self) -> None:
        if self.driving:
            self.driving = False
            self.finished = True

    def cancel(self) -> None:
        if not self.finished:
            self.cancelled = True

    def pay(self) -> None:
        if self.finished:
            self.paid = True
