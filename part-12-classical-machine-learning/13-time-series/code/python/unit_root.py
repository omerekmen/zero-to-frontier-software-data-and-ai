"""Does a series wander or return? The Dickey-Fuller test, its unusual distribution, its power,
and what a wrong answer costs the forecast."""

import numpy as np

type Array = np.ndarray


def paths(phi: float, n: int, count: int, rng: np.random.Generator) -> Array:
    """Autoregressions that have been running for long (random walks from 0 for phi = 1)."""
    e = rng.normal(size=(count, n))
    x = np.empty_like(e)
    x[:, 0] = e[:, 0] / np.sqrt(1 - phi**2) if phi < 1 else e[:, 0]
    for t in range(1, n):
        x[:, t] = phi * x[:, t - 1] + e[:, t]
    return x


def slope(x: Array) -> tuple[Array, Array, Array]:
    """Regression of every value on the one before: level, slope and t-value of slope - 1."""
    a, b = x[:, :-1], x[:, 1:]
    ma, mb = a.mean(1), b.mean(1)
    sxx = ((a - ma[:, None]) ** 2).sum(1)
    phi = ((a - ma[:, None]) * (b - mb[:, None])).sum(1) / sxx
    level = mb - phi * ma
    rest = b - level[:, None] - phi[:, None] * a
    s2 = (rest**2).sum(1) / (a.shape[1] - 2)
    return level, phi, (phi - 1) / np.sqrt(s2 / sxx)


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    print(
        "Random walks: 1%, 5% and 10% points of the t-value (a normal one has -2.33, -1.64, -1.28)"
    )
    points = {}
    for n in (50, 100, 250, 1_000):
        ratio = slope(paths(1.0, n, 40_000, rng))[2]
        points[n] = np.quantile(ratio, 0.05)
        print(f"  n = {n:5,d}: {np.quantile(ratio, [0.01, 0.05, 0.1]).round(2)}")

    print("How often does the test at 5% see that the series returns?")
    for phi in (0.99, 0.95, 0.9, 0.8):
        seen = [
            np.mean(slope(paths(phi, n, 20_000, rng))[2] < points[n])
            for n in (50, 100, 250, 1_000)
        ]
        print(
            f"  phi = {phi}: "
            + "  ".join(f"n = {n} {s:.0%}" for n, s in zip(points, seen, strict=True))
        )

    print(
        "Root mean squared error of forecasts from 100 values: random walk, estimated phi, true phi"
    )
    for phi in (1.0, 0.99, 0.95, 0.9, 0.8):
        x = paths(phi, 130, 20_000, rng)
        level, guess, _ = slope(x[:, :100])
        for h in (1, 10, 30):
            last, truth = x[:, 99], x[:, 99 + h]
            f = last.copy()
            for _step in range(h):
                f = level + guess * f
            errors = [truth - g for g in (last, f, phi**h * last)]
            print(
                f"  phi = {phi:4}, {h:2d} ahead: "
                + "  ".join(f"{np.sqrt(np.mean(e**2)):.2f}" for e in errors)
            )
