"""Scores for forecasts, and test windows that respect the order of time."""

from collections.abc import Iterator

import numpy as np

type Array = np.ndarray


def mase(truth: Array, forecast: Array, past: Array, season: int = 1) -> float:
    """The mean absolute error, in units of the error that "the same as one season ago"
    made on the past."""
    scale = np.abs(past[season:] - past[:-season]).mean()
    return float(np.abs(truth - forecast).mean() / scale)


def smape(truth: Array, forecast: Array) -> float:
    """The error in percent of the mean of truth and forecast, as in the competitions."""
    return float(
        200 * np.mean(abs(truth - forecast) / (abs(truth) + abs(forecast) + 1e-300))
    )


def pinball(truth: Array, quantile: Array, level: float) -> float:
    """Smallest on average for the true quantile of that level."""
    gap = truth - quantile
    return float(np.maximum(level * gap, (level - 1) * gap).mean())


def windows(
    n: int, horizon: int, count: int, step: int = 1
) -> Iterator[tuple[int, int]]:
    """The last `count` test windows: learn from [0, start), test on [start, stop)."""
    for back in range(count - 1, -1, -1):
        stop = n - back * step
        yield stop - horizon, stop


if __name__ == "__main__":
    from data import air

    y = air()
    print("Airline passengers, twelve months ahead: the same month of the last year")
    for start, stop in windows(len(y), 12, 4, 12):
        past, truth = y[:start], y[start:stop]
        guess = past[-12:]
        scaled, percent = mase(truth, guess, past, 12), smape(truth, guess)
        print(f"  learned from {start} months: MASE {scaled:.2f}, sMAPE {percent:.1f}")
    sold = np.random.default_rng(0).poisson(3, 100_000)
    losses = [pinball(sold, np.full(len(sold), stock), 0.9) for stock in range(10)]
    print(
        "Demand with a Poisson distribution of mean 3: the pinball loss at 90% is",
        end="",
    )
    print(
        f" smallest for {np.argmin(losses)}, the 90% quantile is {np.quantile(sold, 0.9):.0f}"
    )
