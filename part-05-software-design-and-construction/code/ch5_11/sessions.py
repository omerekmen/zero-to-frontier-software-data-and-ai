"""The two short conversations with Python that stand in the text."""

import sys
from code import InteractiveConsole

SESSIONS = (
    ("3.10 + 3.10 + 4.10", "4.10 + 3.10 + 3.10"),
    (
        "price = frozendict(start=250, per_kilometre=110)",
        'price["start"] = 1',
    ),
)


class Console(InteractiveConsole):
    """Like the real one, but it shows only the last line of a mistake."""

    def showtraceback(self) -> None:
        kind, mistake, _ = sys.exc_info()
        if kind:
            print(f"{kind.__name__}: {mistake}")


def main() -> None:
    for session in SESSIONS:
        console = Console()
        for line in session:
            print(f">>> {line}")
            console.push(line)
        print()


if __name__ == "__main__":
    main()
