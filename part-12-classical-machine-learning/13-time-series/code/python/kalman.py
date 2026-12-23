"""Linear state-space models with one value per time: the Kalman filter, the smoother, and
fitting by maximum likelihood. A missing value (NaN) is a step without an update."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize

type Array = np.ndarray


@dataclass
class Model:
    """value = see @ state + noise; next state = move @ state + shock."""

    see: Array  # one row for all times, or one row per time
    move: Array
    shock: Array  # covariance
    noise: float  # variance
    mean: Array  # of the first state
    cov: Array


@dataclass
class Filtered:
    """Before and after each value: the state, its covariance; and the value's forecast."""

    before: Array
    before_cov: Array
    after: Array
    after_cov: Array
    forecast: Array
    variance: Array


def run(model: Model, y: Array) -> Filtered:
    n, k = len(y), len(model.mean)
    see = np.broadcast_to(model.see, (n, k))
    a, p = model.mean, model.cov
    before, after = np.empty((n, k)), np.empty((n, k))
    before_cov, after_cov = np.empty((n, k, k)), np.empty((n, k, k))
    forecast, variance = np.empty(n), np.empty(n)
    for t in range(n):
        before[t], before_cov[t] = a, p
        seen = p @ see[t]
        forecast[t], variance[t] = see[t] @ a, see[t] @ seen + model.noise
        if not np.isnan(y[t]):
            gain = seen / variance[t]
            a = a + gain * (y[t] - forecast[t])
            p = p - np.outer(gain, seen)
        after[t], after_cov[t] = a, p
        a, p = model.move @ a, model.move @ p @ model.move.T + model.shock
    return Filtered(before, before_cov, after, after_cov, forecast, variance)


def log_likelihood(f: Filtered, y: Array, skip: int = 0) -> float:
    """The sum over the one-step forecasts, without the first `skip` values."""
    use = ~np.isnan(y)
    use[:skip] = False
    gap, v = (y - f.forecast)[use], f.variance[use]
    return float(-0.5 * np.sum(np.log(2 * np.pi * v) + gap**2 / v))


def smooth(model: Model, f: Filtered) -> tuple[Array, Array]:
    """The states and their covariances, given all values (Rauch, Tung and Striebel)."""
    state, cov = f.after.copy(), f.after_cov.copy()
    for t in range(len(state) - 2, -1, -1):
        ahead = f.before_cov[t + 1]
        back = np.linalg.solve(ahead, model.move @ f.after_cov[t]).T
        state[t] += back @ (state[t + 1] - f.before[t + 1])
        cov[t] += back @ (cov[t + 1] - ahead) @ back.T
    return state, cov


def fit(build: Callable[[Array], Model], y: Array, start: Array, skip: int) -> Array:
    """The logarithms of the variances with the largest likelihood."""

    def loss(x: Array) -> float:
        return -log_likelihood(run(build(x), y), y, skip)

    return minimize(loss, start, method="Nelder-Mead", options={"xatol": 1e-5}).x


def local_level(x: Array) -> Model:
    """A level that wanders: x holds the logarithms of the noise and the shock variance."""
    one = np.eye(1)
    return Model(one[0], one, np.exp(x[1]) * one, np.exp(x[0]), np.zeros(1), 1e9 * one)


if __name__ == "__main__":
    import csv

    from statsmodels.tsa.statespace.structural import UnobservedComponents

    from data import nile

    years, y = nile()
    x = fit(local_level, y, np.log([y.var(), y.var() / 10]), 1)
    f = run(local_level(x), y)
    print("The Nile, 100 years: a level that wanders")
    print(
        f"  variance of the noise {np.exp(x[0]):,.0f}, of the shocks {np.exp(x[1]):,.0f}"
    )
    print("  Durbin and Koopman (2012): 15,099 and 1,469")
    print(f"  log-likelihood without the first year {log_likelihood(f, y, 1):.2f}")
    gain = f.before_cov[:, 0, 0] / f.variance
    print(
        f"  gain in the years 1, 2, 3, 5, 10, 100: {gain[[0, 1, 2, 4, 9, 99]].round(3)}"
    )
    state, cov = smooth(local_level(x), f)
    sd = np.sqrt(cov[:, 0, 0])
    for year in (1880, 1898, 1899, 1920):
        t = year - 1871
        print(
            f"  {year}: {y[t]:,.0f} measured, level {f.after[t, 0]:,.0f} by then, "
            f"{state[t, 0]:,.0f} +- {sd[t]:.0f} in hindsight"
        )
    level = f.before[-1, 0] + gain[-1] * (y[-1] - f.forecast[-1])
    ahead = f.after_cov[-1, 0, 0] + np.exp(x[1]) * np.arange(1, 11)
    wide = 1.645 * np.sqrt(ahead + np.exp(x[0]))
    print(
        f"  forecast {level:.0f}, 90% within +-{wide[0]:.0f} in 1 year, +-{wide[9]:.0f} in 10"
    )

    whole = UnobservedComponents(y, "llevel", use_exact_diffuse=True)
    other = whole.fit(disp=False, method="nm", maxiter=2_000)
    print("  statsmodels:", *(f"{v:,.0f}" for v in other.params), end="")
    print(f", log-likelihood {other.llf:.2f}")

    gaps = y.copy()
    gaps[20:40] = gaps[60:80] = np.nan
    g = run(local_level(x), gaps)
    state, cov = smooth(local_level(x), g)
    print("Without the years 1891-1910 and 1931-1950:")
    for t in (19, 29, 39):
        sd_t = np.sqrt(cov[t, 0, 0])
        print(f"  {years[t]:.0f}: level {state[t, 0]:,.0f} +- {sd_t:.0f}")
    with open("nile.csv", "w", newline="") as file:  # for the chart
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["year", "flow", "known", "level", "low", "high"])
        for t, year in enumerate(years):
            mean, wide = state[t, 0], 1.96 * np.sqrt(cov[t, 0, 0])
            row = [year, y[t], 1 - np.isnan(gaps[t]), mean, mean - wide, mean + wide]
            writer.writerow([f"{v:.0f}" for v in row])
