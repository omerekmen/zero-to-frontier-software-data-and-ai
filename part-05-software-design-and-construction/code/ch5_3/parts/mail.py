"""Sends letters. In this small world, they land in a file."""

from pathlib import Path


class Mail:
    def __init__(self, path: Path) -> None:
        self.path = path

    def send(self, to: str, text: str) -> None:
        with self.path.open("a") as file:
            print(f"To: {to}\n{text}\n", file=file)
