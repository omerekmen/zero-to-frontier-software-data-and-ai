"""One small night: what goes in, and what comes out?"""

import datetime

from cellar import night as old
from nights import Night, play

RIDES = """4;card;1240
4;cash;800
17;card;1560
8;cash;1000
"""


def main() -> None:
    answer = play(old, Night(datetime.date(2026, 12, 24), RIDES))
    for name, text in (
        ("rides", RIDES),
        ("bank", answer.bank),
        ("debts", answer.debts),
    ):
        print(f"{name}.txt:  {'  '.join(text.split())}")


if __name__ == "__main__":
    main()
