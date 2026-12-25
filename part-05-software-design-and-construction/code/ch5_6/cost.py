"""What would three hasty ideas have cost in November?"""

from types import ModuleType

import finished
import paper
from cellar import night as old
from net import module
from nights import HERE, Answer, load, play

FEE = "b = int(int(x[2]) * 0.2)\n"
ELECTRIC_FEE = 'b = int(int(x[2]) * (0.15 if x[0] in ("4", "11", "20") else 0.2))\n'


def money(answer: Answer) -> dict[str, int]:
    """What every driver gets, or owes, from the two files."""
    bank = [line.split(";") for line in answer.bank.splitlines()[:-1]]
    debts = [line.split(";") for line in answer.debts.splitlines()]
    return {k: int(v) for k, v in bank} | {k: -int(v) for k, v in debts}


def differences(one: ModuleType, two: ModuleType) -> list[tuple[str, int]]:
    """For every driver and every night: how much more does the second program pay?"""
    result = []
    for night, _ in load(HERE / "november.txt"):
        a, b = money(play(one, night)), money(play(two, night))
        result += [(who, b.get(who, 0) - a.get(who, 0)) for who in a.keys() | b.keys()]
    return result


def euros(cents: int) -> str:
    return f"{cents / 100:,.2f} euros"


def main() -> None:
    total = sum(
        sum(money(answer).values()) for _, answer in load(HERE / "november.txt")
    )
    print(f"November: {euros(total)} for the drivers")
    new = [cents for _, cents in differences(old, paper)]
    print(f"sheet of paper: {sum(map(bool, new))} of {len(new)} amounts are wrong")
    print(f"  too much:   {euros(sum(c for c in new if c > 0)):>15}")
    print(f"  too little: {euros(-sum(c for c in new if c < 0)):>15}")
    wish = [(who, cents) for who, cents in differences(old, finished) if cents]
    drivers = ", ".join(sorted({who for who, _ in wish}, key=int))
    print(f"the wish: {euros(sum(cents for _, cents in wish))} more for {drivers}")
    text = HERE.joinpath("cellar", "night.py").read_text()
    one_place = module(text.replace(FEE, ELECTRIC_FEE, 1))
    lost = [cents for _, cents in differences(one_place, finished)]
    print(
        f"the wish, but only in one of the two places: {euros(sum(lost))} are missing"
    )


if __name__ == "__main__":
    main()
