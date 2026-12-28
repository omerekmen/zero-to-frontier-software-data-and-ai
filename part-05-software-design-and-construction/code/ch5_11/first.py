"""Seven people at a table, and each of them has an estimate. Who speaks first?

Everybody who has heard the others moves a part of the way towards their mean. Nobody
is lying, and nobody notices it. How much does each estimate still count in the end?
"""

PEOPLE = 7


def speak(moves: float, people: int = PEOPLE) -> list[list[float]]:
    """Row by row: from whose estimates does this person's sentence consist?"""
    said: list[list[float]] = []
    for person in range(people):
        own = [float(other == person) for other in range(people)]
        if said:
            heard = [sum(column) / len(said) for column in zip(*said, strict=True)]
            own = [
                (1 - moves) * mine + moves * theirs
                for mine, theirs in zip(own, heard, strict=True)
            ]
        said.append(own)
    return said


def share(said: list[list[float]]) -> list[float]:
    """How much of the mean of all sentences comes from each person?"""
    return [sum(column) / len(said) for column in zip(*said, strict=True)]


def voices(shares: list[float]) -> float:
    """So many independent people would be just as good."""
    return 1 / sum(one**2 for one in shares)


def spread(said: list[list[float]]) -> float:
    """How far apart do they seem to be? 1 means as far as the real estimates."""
    middle = share(said)
    apart = sum((a - b) ** 2 for row in said for a, b in zip(row, middle, strict=True))
    return float((apart / (len(said) - 1)) ** 0.5)


def main() -> None:
    print(
        "they move       the first counts   the last      worth       they seem to be"
    )
    for moves, words in (
        (0, "not at all"),
        (0.5, "half the way"),
        (0.8, "four fifths"),
    ):
        said = speak(moves)
        shares = share(said)
        print(f"{words:14}{shares[0]:18.0%}{shares[-1]:11.0%}", end="")
        print(f"{voices(shares):7.1f} people{spread(said):9.0%} as far apart")


if __name__ == "__main__":
    main()
