"""With enough data every posterior becomes a normal distribution around the truth, if the
model is right. If it is not, the posterior becomes just as narrow, and overconfident."""

import numpy as np
from scipy.stats import beta, gamma, norm

type Array = np.ndarray


def gap(successes: int, n: int) -> float:
    """Total variation between the posterior of a share with a flat prior and the normal
    distribution around the maximum of the likelihood."""
    grid = np.linspace(0, 1, 200_001)
    p = successes / n
    close = norm(p, np.sqrt(p * (1 - p) / n))
    exact = beta.pdf(grid, successes + 1, n - successes + 1)
    outside = close.cdf(0) + close.sf(1)
    return float(0.5 * (np.trapezoid(abs(exact - close.pdf(grid)), grid) + outside))


if __name__ == "__main__":
    print(
        "A share with a flat prior, 10% successes: distance of the posterior from the"
    )
    print("normal distribution")
    for n in (10, 30, 100, 1_000, 10_000, 100_000):
        print(f"  {n:7,d} trials: {gap(n // 10, n):.4f}, times sqrt(n) ", end="")
        print(f"{gap(n // 10, n) * np.sqrt(n):.2f}")

    print(
        "\nThe mean of counts, 20,000 data sets each: how often is the truth inside the"
    )
    print("95% interval, and how wide is it?")
    print("     rows   Poisson model,       Poisson model,       robust interval")
    print("            Poisson data         spread-out data      for the latter")
    rng = np.random.default_rng(0)
    for n in (20, 200, 2_000):
        line = f"  {n:7,d}"
        for spread_out in (False, True):
            sums, squares = np.zeros(20_000), np.zeros(20_000)
            for _ in range(n):
                rate = np.full(20_000, 3.0)
                if spread_out:
                    rate = rng.gamma(2.0, 1.5, 20_000)  # mean 3, variance 4.5
                y = rng.poisson(rate)
                sums += y
                squares += y * y
            low, high = np.asarray(
                gamma.ppf([[0.025], [0.975]], sums + 0.5, scale=1 / n)
            )
            line += (
                f"   {((low < 3) & (3 < high)).mean():6.1%} ({(high - low).mean():.3f})"
            )
        errors = np.sqrt((squares / n - (sums / n) ** 2) / (n - 1))
        inside = abs(sums / n - 3) < 1.96 * errors
        line += f"      {inside.mean():6.1%} ({(2 * 1.96 * errors).mean():.3f})"
        print(line, flush=True)
    share = 2 * norm.cdf(1.96 * np.sqrt(3 / 7.5)) - 1
    print(f"  limit for the wrong model: {share:.1%}")
