"""How often is a run red, although nothing is broken?"""

import csv

RATES = {"1 in 1,000": 1e-3, "1 in 10,000": 1e-4, "1 in 100,000": 1e-5}


def false_alarm(tests: int, rate: float) -> float:
    """At least one of the tests lies."""
    return float(1 - (1 - rate) ** tests)


def main() -> None:
    sizes = (100, 1000, 10_000)
    print(f"{'a test lies':14}" + "".join(f"{size:>8,} tests" for size in sizes))
    for name, rate in RATES.items():
        print(
            f"{name:14}" + "".join(f"{false_alarm(size, rate):14.1%}" for size in sizes)
        )

    print("\nif a red test may try again twice:")
    print(
        f"  1,000 tests that lie 1 time in 1,000: {false_alarm(1000, 1e-3**3):.7%} false alarms"
    )
    print("  a real mistake that shows in 1 of 10 runs:")
    print(f"    noticed without a second try: {0.1:.1%} of the runs")
    print(f"    noticed after three tries:    {0.1**3:.1%} of the runs")

    with open("flaky.csv", "w", newline="") as file:
        rows = [
            (round(10 ** (n / 10)), rate) for rate in RATES.values() for n in range(41)
        ]
        writer = csv.writer(file)
        writer.writerow(["tests", "rate", "false_alarm"])
        writer.writerows(
            (tests, rate, f"{false_alarm(tests, rate):.4f}") for tests, rate in rows
        )


if __name__ == "__main__":
    main()
