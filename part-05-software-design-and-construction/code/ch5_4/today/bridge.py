"""Bridge. Free to change: two things that have nothing to do with each other."""


def on_the_board(text: str) -> str:
    return f"on the board: {text.upper()}"


def out_loud(text: str) -> str:
    return f"out loud: {text}!"


def offer() -> str:
    return "today fish"


def closing() -> str:
    return "closed at 8"


def show() -> list[str]:
    return [
        say(news()) for say in [on_the_board, out_loud] for news in [offer, closing]
    ]
