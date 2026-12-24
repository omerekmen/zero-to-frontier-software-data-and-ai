"""The numbers behind some answers. Arguments are not necessary."""

import math
from itertools import permutations


def pair(prices: list[int], total: int) -> tuple[int, int] | None:
    """Exercise 5: two prices that make this total together."""
    seen: set[int] = set()
    for price in prices:
        if total - price in seen:
            return total - price, price
        seen.add(price)
    return None


class Cards:
    """Five cards face down. We may only ask which one of two is smaller."""

    def __init__(self, values: tuple[int, ...]) -> None:
        self.values, self.asked = values, 0

    def less(self, a: int, b: int) -> bool:
        self.asked += 1
        return self.values[a] < self.values[b]


def sort_five(cards: Cards) -> list[int]:
    """Exercise 14: always at most seven questions."""
    a, b, c, d, e = range(5)
    if cards.less(b, a):
        a, b = b, a
    if cards.less(d, c):
        c, d = d, c
    if cards.less(d, b):
        a, b, c, d = c, d, a, b
    row = [a, b, d]  # after three questions, a < b < d, and c < d
    for card, end in ((e, 3), (c, None)):
        low, high = 0, end if end is not None else row.index(d)
        while low < high:
            middle = (low + high) // 2
            if cards.less(row[middle], card):
                low = middle + 1
            else:
                high = middle
        row.insert(low, card)
    return row


if __name__ == "__main__":
    print("1.  books:", math.ceil(math.log2(5e6)), "and", math.ceil(math.log2(10e6)))
    print("3.  hours for a million rides:", round(2 * 100**2 / 3600, 1))
    print("5.  two prices for 20 euros:", pair([933, 480, 1250, 1067, 750], 2_000))
    height = 1 + math.floor(math.log((2_000_000 + 1) / 2, 6))
    print("11. the highest B-tree with 11 keys in a node:", height)
    print(f"12. a full group, and a key that is not there: {7 / 128:.1%}")
    bits = math.log2(1000) / math.log(2)
    print(f"13. one error in 1000: {bits:.1f} bits, {bits * math.log(2):.0f} marks")
    most = 0
    for values in permutations(range(5)):
        cards = Cards(values)
        assert [values[card] for card in sort_five(cards)] == [0, 1, 2, 3, 4]
        most = max(most, cards.asked)
    print(
        f"14. log2(120) = {math.log2(120):.2f}, and we never ask more than {most} times"
    )
    print(f"15. the usual error with 2,048 cups: {1.04 / math.sqrt(2048):.1%}")
