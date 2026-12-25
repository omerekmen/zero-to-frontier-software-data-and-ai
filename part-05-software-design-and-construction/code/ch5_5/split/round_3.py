"""Three examples: 10 cents for three people are 4, 3 and 3."""


def split(cents: int, people: int) -> list[int]:
    share, rest = divmod(cents, people)
    return [share + rest] + [share] * (people - 1)
