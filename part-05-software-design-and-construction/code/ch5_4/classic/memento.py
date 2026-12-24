"""Memento. Free to change: how one gets back to an earlier moment."""


class Photo:
    """Only the board may look at what is in the photo."""

    def __init__(self, moves: list[str]) -> None:
        self._moves = list(moves)


class Board:
    def __init__(self) -> None:
        self.moves: list[str] = []

    def play(self, move: str) -> None:
        self.moves.append(move)

    def photo(self) -> Photo:
        return Photo(self.moves)

    def restore(self, photo: Photo) -> None:
        self.moves = list(photo._moves)

    def text(self) -> str:
        return " ".join(self.moves)


class Waiter:
    """Keeps the photo, and does not look at it."""

    def __init__(self, photo: Photo) -> None:
        self.photo = photo


def show() -> list[str]:
    board = Board()
    board.play("e4")
    board.play("e5")
    waiter = Waiter(board.photo())
    lines = [f"before lunch: {board.text()}"]
    board.play("cat")
    lines.append(f"after the cat: {board.text()}")
    board.restore(waiter.photo)
    lines.append(f"from the photo: {board.text()}")
    return lines
