"""Two examples: 10 cents for two people, and 9 cents for three."""


def split(cents: int, people: int) -> list[int]:
    return [cents // people] * people
