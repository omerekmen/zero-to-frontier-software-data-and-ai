"""Large numbers: every digit with every digit, or something better?"""

import random
import time

small = 0  # how often two small numbers were multiplied


def four_parts(a: int, b: int, digits: int) -> int:
    """Cuts both numbers in two, and multiplies every part with every other one."""
    global small
    if digits == 1:
        small += 1
        return a * b
    half = digits // 2
    cut: int = 10**half
    (a1, a0), (b1, b0) = divmod(a, cut), divmod(b, cut)
    high, low = four_parts(a1, b1, half), four_parts(a0, b0, half)
    middle = four_parts(a1, b0, half) + four_parts(a0, b1, half)
    return high * cut * cut + middle * cut + low


def karatsuba(a: int, b: int, digits: int) -> int:
    """The same with three multiplications instead of four."""
    global small
    if digits == 1:
        small += 1
        return a * b
    half = digits // 2
    cut: int = 10**half
    (a1, a0), (b1, b0) = divmod(a, cut), divmod(b, cut)
    high, low = karatsuba(a1, b1, half), karatsuba(a0, b0, half)
    middle = karatsuba(a1 + a0, b1 + b0, half) - high - low
    return high * cut * cut + middle * cut + low


if __name__ == "__main__":
    dice = random.Random(1)
    print("  digits      at school     four parts    three parts")
    for power in (1, 2, 4, 6, 8, 10):
        digits = 2**power
        a, b = (dice.randrange(10 ** (digits - 1), 10**digits) for _ in range(2))
        counts = []
        for multiply in (four_parts, karatsuba):
            small = 0
            assert multiply(a, b, digits) == a * b
            counts.append(small)
        print(f"{digits:8,}{digits**2:15,}{counts[0]:15,}{counts[1]:15,}")

    print("\nThe numbers of Python itself:")
    before = 0.0
    for power in range(14, 20):
        a, b = dice.getrandbits(2**power), dice.getrandbits(2**power)
        times = []
        for _ in range(2**20 // 2**power):  # 64 attempts, then 32, ...
            begin = time.perf_counter()
            a * b
            times.append((time.perf_counter() - begin) * 1e3)
        factor = f"{min(times) / before:.1f} times as long" if before else ""
        before = min(times)
        print(f"{round(2**power * 0.30103):10,} digits {before:8.2f} ms  {factor}")

    print("\nA stranger sends us a number with 100,000 digits:")
    try:
        int("7" * 100_000)
    except ValueError as error:
        print("ValueError:", str(error).split(":")[0])
