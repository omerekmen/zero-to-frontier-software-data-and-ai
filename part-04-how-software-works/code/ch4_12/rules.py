"""How good are simple rules? Ten thousand random evenings, and a few old coins."""

import random
from collections.abc import Callable

from evening import RULES, Ride, an_evening, by_rule, income, table

EVENINGS = 10_000
EURO = (200, 100, 50, 20, 10, 5, 2, 1)
OLD_POUND = (30, 24, 12, 6, 3, 1)  # pence: half crown, florin, shilling and so on


def largest_first(coins: tuple[int, ...], amount: int) -> list[int]:
    """What everybody does at the till."""
    paid = []
    for coin in coins:
        paid += [coin] * (amount // coin)
        amount %= coin
    return paid


def fewest(coins: tuple[int, ...], amount: int) -> list[int]:
    """For 1, 2, 3 ... up to the amount: which coin comes last?"""
    count, last = [0], [0]
    for money in range(1, amount + 1):
        number, coin = min((count[money - c] + 1, c) for c in coins if c <= money)
        count.append(number)
        last.append(coin)
    paid = []
    while amount > 0:
        paid.append(last[amount])
        amount -= last[amount]
    return sorted(paid, reverse=True)


def evenings(rules: dict[str, Callable[[Ride], int]], same_price: bool) -> None:
    """How often is a rule perfect, and which part of the best income does it bring?"""
    dice = random.Random(3)
    shares: dict[str, list[float]] = {name: [] for name in rules}
    for _ in range(EVENINGS):
        rides = an_evening(12, dice)
        if same_price:
            rides = [Ride(name, start, end, 10) for name, start, end, _ in rides]
        most = table(rides)[-1]
        for name, rule in rules.items():
            shares[name].append(income(by_rule(rides, rule)) / most)
    for name, share in shares.items():
        perfect, mean = share.count(1) / EVENINGS, sum(share) / EVENINGS
        print(f"  {name:32}{perfect:7.1%}{mean:10.1%}{min(share):10.1%}")


if __name__ == "__main__":
    print(f"{EVENINGS:,} evenings with 12 rides       perfect   average     worst")
    evenings(RULES, same_price=False)
    print("the same evenings, but every ride costs 10 euros")
    del RULES["the most expensive one first"]  # now they all cost the same
    RULES["the one that starts first"] = lambda ride: ride.start
    evenings(RULES, same_price=True)

    print("\n48 pence, the largest coin first:", *largest_first(OLD_POUND, 48))
    print("48 pence with the fewest coins:  ", *fewest(OLD_POUND, 48))
    for name, coins in (("euro coins", EURO), ("old pence", OLD_POUND)):
        wrong = [
            amount
            for amount in range(1, 1_001)
            if len(largest_first(coins, amount)) > len(fewest(coins, amount))
        ]
        print(f"{name}: the rule is wrong for {len(wrong)} of 1,000 amounts", wrong[:5])
