"""A fair scheduler in a few lines. Does it come to the same result as Linux?"""

TICK = 4  # milliseconds


def shares(nices: list[int]) -> list[float]:
    """The share of the core that each program gets, in percent."""
    weights = [1024 / 1.25**nice for nice in nices]
    clocks = [0.0 for _ in nices]  # each program has a clock of its own
    ran = [0 for _ in nices]
    for _ in range(100_000):
        lucky = clocks.index(min(clocks))  # whoever has had the least comes next
        ran[lucky] += TICK
        # The clock of a program with a small weight runs fast.
        clocks[lucky] += TICK * 1024 / weights[lucky]
    return [100 * time / sum(ran) for time in ran]


if __name__ == "__main__":
    for nices in ([0, 0, 0], [0, 5], [0, 10], [0, 19]):
        result = "  ".join(f"{share:4.1f} %" for share in shares(nices))
        print(f"nice {nices!s:10} {result}")
