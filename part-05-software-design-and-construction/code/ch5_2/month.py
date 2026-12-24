"""Invents a month of rides for the Little Museum. The same beginning always gives the same month."""

import random
from pathlib import Path

HEADER = "ordered_at,kind,km,end,seconds"


def invent_month(rides: int, seed: int, new_app_from_day: int = 99) -> list[str]:
    """Some drivers have a new app, and it writes 7 kilometres as 7.0."""
    dice = random.Random(seed)
    lines = []
    for _ in range(rides):
        day = dice.randint(1, 30)
        # Most guests come and go during the day, and some leave after a concert.
        hour = dice.choice([*range(8, 22)] * 4 + [22, 23, 23, 0, 1, 5])
        when = f"2026-11-{day:02} {hour:02}:{dice.randrange(60):02}"
        kind = "airport" if dice.random() < 0.15 else "city"
        km = dice.randint(12, 16) if kind == "airport" else dice.randint(1, 14)
        distance = (
            f"{km}.0" if day >= new_app_from_day and dice.random() < 0.3 else f"{km}"
        )
        if dice.random() < 0.12:
            lines.append(f"{when},{kind},{distance},cancelled,{dice.randint(5, 900)}")
        else:
            lines.append(f"{when},{kind},{distance},done,")
    return [HEADER, *sorted(lines)]


if __name__ == "__main__":
    text = "\n".join(invent_month(412, seed=52, new_app_from_day=16)) + "\n"
    Path(__file__).with_name("november.csv").write_text(text)
    print(text[:300])
