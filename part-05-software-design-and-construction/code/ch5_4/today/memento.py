"""Memento. Free to change: how one gets back to an earlier moment."""


def show() -> list[str]:
    board: tuple[str, ...] = ("e4", "e5")
    photo = board
    lines = [f"before lunch: {' '.join(board)}"]
    board = (*board, "cat")
    lines.append(f"after the cat: {' '.join(board)}")
    board = photo
    lines.append(f"from the photo: {' '.join(board)}")
    return lines
