"""Is it worth it to give this away?

It takes me `alone` minutes. For an assistant, I need `letter` minutes to say what I want, and `look` minutes
to find out whether the result is right. If it is not, I do it myself after all.
"""


def border(alone: float, letter: float, look: float) -> float:
    """It is worth it if the result is right more often than this."""
    return (letter + look) / alone


TASKS = [  # invented. Put in your own numbers
    ("the same new name in 40 files", 90, 3, 10),
    ("a page like three others that we have", 240, 20, 40),
    ("find out why one bill is wrong", 120, 5, 60),
    ("a rule about which nobody has decided yet", 60, 45, 25),
    ("a line that I have already found", 2, 3, 1),
]


def main() -> None:
    print(
        "                                            alone  letter  look   worth it if right"
    )
    for name, alone, letter, look in TASKS:
        needed = border(alone, letter, look)
        words = f"in {100 * needed:.0f} of 100 cases" if needed < 1 else "never"
        print(f"{name:43}{alone:6}{letter:8}{look:6}   {words}")


if __name__ == "__main__":
    main()
