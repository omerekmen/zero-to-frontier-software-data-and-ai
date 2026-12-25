"""The programs and numbers behind some of the answers."""

import math
from bisect import bisect_left
from collections.abc import Callable, Iterator
from pathlib import Path
from tempfile import TemporaryDirectory

# 3. Do these pairs say the same?
PAIRS: dict[str, tuple[Callable[[int], object], Callable[[int], object]]] = {
    "round(m * 1.1) and m + round(m * 0.1)": (
        lambda m: round(m * 1.1),
        lambda m: m + round(m * 0.1),
    ),
    "m * 2 // 2 and m // 2 * 2": (lambda m: m * 2 // 2, lambda m: m // 2 * 2),
    "not (m > 5 and m < 9) and m <= 5 or m >= 9": (
        lambda m: not (m > 5 and m < 9),
        lambda m: m <= 5 or m >= 9,
    ),
}


def first_difference(name: str) -> int | None:
    old, new = PAIRS[name]
    return next((m for m in range(100_000) if old(m) != new(m)), None)


# 9. A file that is read in two ways.


def two_ways(text: str) -> tuple[list[str], list[str]]:
    with TemporaryDirectory() as folder:
        file = Path(folder, "rides.txt")
        file.write_text(text, encoding="utf-8")
        with file.open(encoding="utf-8") as lines:
            one = [line.removesuffix("\n") for line in lines]
        return one, file.read_text(encoding="utf-8").splitlines()


def signs() -> Iterator[str]:
    """The signs at which only `splitlines` begins a new line."""
    for number in range(0x2100):
        one, other = two_ways(f"a{chr(number)}b")
        if one != other:
            yield f"U+{number:04X}"


# 15. These two agree for every price up to 10,000 euros. And after that?


def differ(cents: int) -> bool:
    return int(cents * 0.2) != cents // 5


def first_price() -> int:
    """The first price for which the two lines do not agree.

    A computer stores 0.2 a little too large, and so the product is too large, too. The mistake
    grows with the price. Decimal numbers stand at equal distances until the next power of 2.
    So we go from one power to the next. If the last five prices before it agree, all do.
    """
    power = next(n for n in range(52) if any(differ(5 * 2**n - k) for k in range(1, 6)))
    start, many = 5 * 2 ** (power - 1), 2 ** (power - 1)
    found = []
    for rest in range(5):
        prices = range(start + rest, start + 5 * many, 5)
        place = bisect_left(prices, True, key=differ)
        found += [prices[place]] if place < many else []
    return min(found)


def main() -> None:
    for name in PAIRS:
        print(f"3. {name}: {first_difference(name)}")
    print("9.", *signs())
    print(f"11. {math.ceil(math.log2(1500))} questions for 1,500 changes")
    print(f"13. {math.sqrt(2 * 5 / (0.02 * 2)):.1f} lines")
    print(f"14. {16 / 0.5:.0f} changes, {16 / 0.5 / 3:.1f} months")
    price = first_price()
    new, old = price // 5, int(price * 0.2)
    print(f"15. {price // 100:,}.{price % 100:02} euros: {old:,} and {new:,} cents")


if __name__ == "__main__":
    main()
