"""Build it now, or wait until somebody needs it?"""

import random


def worth_it(later: float, carry: float = 0.0) -> float:
    """How likely must it be that somebody needs it, so that building now is right?

    later: what it costs later, if building it now costs 1.
    carry: what it costs until then, because it stands in everybody's way.
    """
    return (1 + carry) / later


def average_cost(chance: float, later: float, dice: random.Random) -> float:
    """What waiting costs on average, tried out with ten thousand ideas."""
    ideas = 10_000
    return sum(later for _ in range(ideas) if dice.random() < chance) / ideas


if __name__ == "__main__":
    print("later it costs   build now if it is needed with at least")
    print("                 nothing in the way   5% a month for a year")
    for later in (1.5, 2, 3, 10, 100):
        light, heavy = worth_it(later), worth_it(later, carry=12 * 0.05)
        words = f"{heavy:.0%}" if heavy <= 1 else "never"
        print(f"{later:6g} times{light:21.0%}{words:>21}")
    dice = random.Random(3)
    print("One idea in three is good. Waiting costs, if building now costs 1:")
    for later in (1.5, 3, 10):
        print(f"  {later:4g} times: {average_cost(1 / 3, later, dice):.2f}")
