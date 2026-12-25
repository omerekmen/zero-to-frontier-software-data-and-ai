"""Three examples and a rule: together everything, and nobody pays a cent too much."""


def split(cents: int, people: int) -> list[int]:
    share, rest = divmod(cents, people)
    return [share + 1] * rest + [share] * (people - rest)
