"""A thousand guests ask how far it is. What does every box see?"""

import random

from week.maps import Counting, Limited, Map, MilesAhead, MilesMap, Remembering

CENTS_PER_REQUEST = 2


def questions(number: int, seed: int) -> list[tuple[str, str]]:
    """Some places are asked for much more often than others."""
    places = MilesAhead.STOPS.split()
    popular = [2 ** (len(places) - place) for place in range(len(places))]
    dice = random.Random(seed)
    asked: list[tuple[str, str]] = []
    while len(asked) < number:
        start, end = dice.choices(places, popular, k=2)
        if start != end:
            asked.append((start, end))
    return asked


def answered(map_: Map, asked: list[tuple[str, str]]) -> int:
    answers = 0
    for start, end in asked:
        try:
            map_.km(start, end)
        except PermissionError:
            continue
        answers += 1
    return answers


if __name__ == "__main__":
    asked = questions(1_000, seed=54)

    service = MilesAhead()
    answered(MilesMap(service), asked)
    print(f"no box:    {service.requests} requests", end=", ")
    print(f"{service.requests * CENTS_PER_REQUEST / 100:.2f} euros")

    service = MilesAhead()
    inside = Counting(MilesMap(service))
    outside = Counting(Remembering(inside))
    answered(outside, asked)
    print(f"two boxes: {service.requests} requests", end=", ")
    print(f"{service.requests * CENTS_PER_REQUEST / 100:.2f} euros")
    print(f"  the counter outside says {outside.questions}")
    print(f"  the counter inside says  {inside.questions}")

    print("And now with a limit of 100 questions a day:")
    first = Limited(Remembering(MilesMap(MilesAhead())), limit=100)
    print(
        f"  Limited(Remembering(map)): {answered(first, asked)} guests hear an answer"
    )
    second = Remembering(Limited(MilesMap(MilesAhead()), limit=100))
    print(f"  Remembering(Limited(map)): {answered(second, asked)} guests hear one")
