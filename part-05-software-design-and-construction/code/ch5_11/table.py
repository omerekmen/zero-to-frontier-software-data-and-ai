"""A table with points decides for us. Or do we decide what the table says?

How shall Rides tell a guest that the car is there?
"""

from collections import Counter
from collections.abc import Iterator

WISHES = ("comes at once", "costs little", "reaches everybody")
POINTS = {"SMS": (4, 1, 5), "note in the app": (5, 5, 2), "e-mail": (2, 4, 4)}

type Weights = tuple[int, int, int]


def total(option: str, weights: Weights) -> int:
    return sum(
        weight * points for weight, points in zip(weights, POINTS[option], strict=True)
    )


def winners(weights: Weights) -> list[str]:
    most = max(total(option, weights) for option in POINTS)
    return [option for option in POINTS if total(option, weights) == most]


def every_way(points: int = 10) -> Iterator[Weights]:
    """All ways to give ten points to three wishes."""
    for one in range(points + 1):
        for two in range(points + 1 - one):
            yield one, two, points - one - two


def nearest_other(weights: Weights) -> tuple[Weights, str]:
    """Move as few points as possible until somebody else wins alone."""
    before = winners(weights)

    def moved(other: Weights) -> int:
        return sum(abs(a - b) for a, b in zip(weights, other, strict=True))

    others = [
        w for w in every_way() if len(winners(w)) == 1 and winners(w)[0] not in before
    ]
    nearest = min(others, key=moved)
    return nearest, winners(nearest)[0]


def show(weights: Weights) -> None:
    heads = (f"{wish} x{w}" for wish, w in zip(WISHES, weights, strict=True))
    print(" " * 16 + "".join(head.rjust(22) for head in heads))
    for option, points in POINTS.items():
        row = "".join(f"{one:22}" for one in points)
        print(f"{option:16}{row}{total(option, weights):6}")


def main() -> None:
    ours: Weights = (3, 3, 4)
    show(ours)
    (one, two, three), other = nearest_other(ours)
    print(f"\n{winners(ours)[0]} wins. With {one}, {two} and {three}, {other} wins")
    ways = [winners(weights) for weights in every_way()]
    alone = Counter(who[0] if len(who) == 1 else "nobody alone" for who in ways)
    print(f"{len(ways)} ways to give ten points, and who wins:")
    print(*(f"  {name:16}{n:3}" for name, n in alone.most_common()), sep="\n")


if __name__ == "__main__":
    main()
