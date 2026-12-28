"""The work is late. Do new people help? The law of Brooks in one line."""

# weeks until a new person knows the way, and how much of an old hand this takes
LEARN, HELP = 3.0, 0.5


def paths(people: int) -> int:
    """How many pairs can talk to each other?"""
    return people * (people - 1) // 2


def finished(
    rest: float, people: int, new: int, learn: float = LEARN, help_: float = HELP
) -> float:
    """After how many weeks is it done, if it would be `rest` weeks without the new?"""
    work = rest * people
    while_learning = people - new * help_
    if work <= while_learning * learn:
        return work / while_learning
    return learn + (work - while_learning * learn) / (people + new)


def border(learn: float = LEARN, help_: float = HELP) -> float:
    """New people only help if there is more left than this."""
    return learn * (1 + help_)


def main() -> None:
    for people in (2, 3, 7, 10, 50):
        print(f"{people:3} people, {paths(people):5} paths")
    print("\nweeks left   with 7 people   and 3 new ones")
    for rest in (2, 4, 4.5, 6, 12, 26):
        print(f"{rest:10}{rest:14.1f}{finished(rest, 7, 3):16.1f}")
    print(f"the border: {border():.1f} weeks")


if __name__ == "__main__":
    main()
