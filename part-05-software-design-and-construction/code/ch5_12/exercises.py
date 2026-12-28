"""Answers to those exercises in which something has to be worked out."""

from math import log

import board
from batches import best, dice, runs_for_each
from friday import PAST, STEPS, play
from look import loss, rule, span
from merge3 import merge
from order import WISHES, by_rule
from people import border, finished
from three_jobs import all_at_once, one_by_one


def show(title: str, *lines: str) -> None:
    print(f"{title}\n" + "\n".join(f"  {line}" for line in lines))


def mean(numbers: list[float]) -> float:
    return sum(numbers) / len(numbers)


def versions(text: str, now: tuple[int, int]) -> list[str]:
    """Notes such as TODO(1.11), whose version has come."""
    found = []
    for line in text.splitlines():
        if "TODO(" in line:
            major, minor = line.split("TODO(")[1].split(")")[0].split(".")
            if (int(major), int(minor)) <= now:
                found.append(line.strip())
    return found


def main() -> None:
    show(
        "exercise 1: jobs of 1, 2 and 3 days",
        *(
            f"{name:14}{', '.join(f'{d:g}' for d in days)}   on average {mean(days):.2f}"
            for name, days in (
                ("small first", one_by_one([1, 2, 3])),
                ("large first", one_by_one([3, 2, 1])),
                ("all at once", all_at_once([1, 2, 3])),
            )
        ),
    )

    base, lena, rui = (
        ["A = 1", "B = 2", "C = 3", "D = 4", "E = 5"],
        ["A = 9", "B = 2", "C = 7", "D = 4", "E = 6"],
        ["A = 1", "B = 2", "C = 7", "D = 4", "E = 8"],
    )
    lines, questions = merge(base, lena, rui)
    show("exercise 2: a merge by hand", ", ".join(lines), f"questions: {questions}")

    show(
        "exercise 6: steps that are on time in 9 of 10 cases",
        f"four of them: {0.9**4:.0%}",
        f"one half is reached after {log(0.5) / log(0.9):.1f} steps",
    )

    halves = play([0.5] * 10, PAST)
    whole = play(STEPS, PAST)
    show(
        "exercise 7: ten steps of half a day",
        *(
            f"{name:15} until Friday {sum(d <= 5 for d in days) / len(days):4.0%},"
            f" 80 of 100 within {days[int(0.8 * len(days))]:.1f} days"
            for name, days in (("five steps", whole), ("ten half steps", halves))
        ),
    )

    print("exercise 8: cards finished in a week, by the size of the team")
    for team in (3, 7, 12):
        board.PEOPLE = team
        done = [board.play(limit)[1] for limit in (team, team + 1, 2 * team)]
        print(
            f"  {team:2} people, limit {team:2}, {team + 1:2} and {2 * team:2}: ",
            end="",
        )
        print(", ".join(f"{cards:.1f}" for cards in done))
    board.PEOPLE = 7

    show(
        "exercise 9: 62 open cards, 31 finished in a week",
        f"a card takes {62 / 31:.0f} weeks",
        f"for three days, at most {31 * 3 / 5:.1f} cards may be open",
    )

    more = WISHES | {"one app for all cities": (4, 2_000)}
    show("exercise 10: a new wish", ", ".join(by_rule(more)[:3]))

    news = [f"{letter}: something new" for letter in "bdfhkmprtw"]
    at_the_end = merge(news, [*news, "e: Lena"], [*news, "s: Rui"])[1]
    sorted_in = merge(news, sorted([*news, "e: Lena"]), sorted([*news, "s: Rui"]))[1]
    show(
        "exercise 11: two new lines in one list",
        f"both at the end: {at_the_end} question",
        f"sorted: {sorted_in} questions",
    )

    text = "# TODO(1.9): away with it\nx = 1  # TODO(1.12): later\n"
    show(
        "exercise 12: notes with a version, and we are at 1.11",
        *versions(text, (1, 11)),
    )

    slow = rule(10, 60)
    show(
        "exercise 14: tests of ten minutes, and not of one",
        f"every {span(slow)}, and {loss(slow, 10, 60):.0%} are lost,"
        f" not {loss(rule(1, 60), 1, 60):.0%}",
    )

    runs = {bad: 40 * runs_for_each(best(bad), bad) for bad in (1 / 20, 1 / 100)}
    show(
        "exercise 15: 40 changes a day, 3 hours for one run",
        *(
            f"one in {1 / bad:3.0f} is bad: {n:4.1f} runs, {3 * n:3.0f} hours"
            for bad, n in runs.items()
        ),
        f"with halves, one in 20: {40 * 3 * dice(best(1 / 20), 1 / 20):.0f} hours",
    )

    show(
        "exercise 16: when do new people help?",
        f"two weeks to learn, a quarter of an old hand: {border(2, 0.25):.1f} weeks",
        f"seven new ones for seven old ones, 12 weeks left: {finished(12, 7, 7):.1f}",
    )


if __name__ == "__main__":
    main()
