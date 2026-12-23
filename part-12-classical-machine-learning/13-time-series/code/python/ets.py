"""Exponential smoothing with a level, a trend and a season that add up. The state
(level, trend, last season) moves by a share of every one-step error."""

from dataclasses import dataclass
from itertools import product

import numpy as np
from scipy.optimize import minimize

type Array = np.ndarray


@dataclass
class Shape:
    """Which parts the model has; a damped trend fades out with the horizon."""

    trend: bool
    damped: bool
    season: int  # 1: none

    @property
    def size(self) -> int:
        return 1 + self.trend + (self.season if self.season > 1 else 0)

    def matrices(self, x: Array) -> tuple[Array, Array, Array]:
        """forecast = see @ state; next state = move @ state + gain * error."""
        alpha, beta, gamma, phi = x
        see, gain = np.zeros(self.size), np.zeros(self.size)
        move = np.eye(self.size)
        see[0], gain[0] = 1, alpha
        if self.trend:
            see[1] = move[0, 1] = move[1, 1] = phi if self.damped else 1
            gain[1] = beta
        if self.season > 1:  # the oldest value of the season is used, then goes last
            first = 1 + self.trend
            see[first], gain[-1] = 1, gamma
            move[first:, first:] = np.roll(np.eye(self.season), 1, axis=1)
        return see, move, gain


@dataclass
class Smoothing:
    shape: Shape
    weights: Array  # alpha, beta, gamma, phi
    state: Array  # after the last value
    sigma2: float
    aicc: float

    def forecast(self, horizon: int) -> tuple[Array, Array]:
        """Mean and standard deviation of the next values."""
        see, move, gain = self.shape.matrices(self.weights)
        mean, psi, state, effect = np.empty(horizon), np.ones(horizon), self.state, gain
        for h in range(horizon):
            mean[h], state = see @ state, move @ state
            if h + 1 < horizon:
                psi[h + 1], effect = see @ effect, move @ effect
        return mean, np.sqrt(self.sigma2 * np.cumsum(psi**2))


def best_start(shape: Shape, x: Array, y: Array) -> tuple[Array, Array]:
    """The errors are linear in the first state, so the best one is a least-squares
    problem. Returns the errors and the first state."""
    see, move, gain = shape.matrices(x)
    zero, seen = np.empty(len(y)), np.empty((len(y), shape.size))
    state, row = np.zeros(shape.size), see
    for t, value in enumerate(y):  # start at 0, and note what a first state would add
        zero[t], seen[t] = value - see @ state, row
        state = move @ state + gain * zero[t]
        row = row @ move - (row @ gain) * see
    first = np.linalg.lstsq(seen, zero, rcond=None)[0]
    return zero - seen @ first, first


def fit(y: Array, shape: Shape) -> Smoothing:
    used = [True, shape.trend, shape.season > 1, shape.damped]

    def whole(x: Array) -> Array:
        """beta <= alpha and gamma <= 1 - alpha, as usual for exponential smoothing."""
        out = np.array([0.0, 0.0, 0.0, 1.0])
        out[used] = x
        return out * [1, out[0], 1 - out[0], 1]

    def loss(x: Array) -> float:
        return np.log(np.mean(best_start(shape, whole(x), y)[0] ** 2))

    limits = [(1e-4, 0.9999)] * 3 + [(0.8, 0.98)]
    limits = [pair for pair, u in zip(limits, used, strict=True) if u]
    starts = [[max(low, first) for low, _ in limits] for first in (0.1, 0.5)]
    runs = [minimize(loss, s, method="L-BFGS-B", bounds=limits) for s in starts]
    x = whole(min(runs, key=lambda r: r.fun).x)
    error, state = best_start(shape, x, y)
    _, move, gain = shape.matrices(x)
    for e in error:
        state = move @ state + gain * e
    n, sigma2 = len(y), float(np.mean(error**2))
    k = sum(used) + shape.size - (shape.season > 1) + 1  # a season adds up to anything
    aicc = n * (np.log(2 * np.pi * sigma2) + 1) + 2 * k * n / max(n - k - 1, 0.1)
    return Smoothing(shape, x, state, sigma2 * n / max(n - k + 1, 1), aicc)


def choose(y: Array, season: int = 1) -> Smoothing:
    """The shape with the smallest AICc."""
    trends = [(False, False), (True, False), (True, True)]
    fits = [fit(y, Shape(*trend, m)) for trend, m in product(trends, {1, season})]
    return min(fits, key=lambda f: f.aicc)


if __name__ == "__main__":
    import warnings

    from statsmodels.tsa.exponential_smoothing.ets import ETSModel

    from data import air, nile
    from scores import mase

    warnings.simplefilter("ignore")
    y = nile()[1]
    level = fit(y, Shape(False, False, 1))
    print(f"The Nile, a level only: alpha {level.weights[0]:.3f}")
    print("  the gain of the Kalman filter for the same data settles at 0.267")

    y = np.log(air())
    model = choose(y[:-24], 12)
    print(f"Airline passengers, logarithm, 120 months: {model.shape}")
    print(f"  alpha, beta, gamma, phi {model.weights.round(3)}, AICc {model.aicc:.1f}")
    mean, sd = model.forecast(24)
    miss = abs(np.exp(mean) / np.exp(y[-24:]) - 1).mean()
    inside = (abs(y[-24:] - mean) < 1.96 * sd).sum()
    print(
        f"  the last two years: off by {miss:.1%}, {inside} of 24 inside the 95% interval"
    )
    print(f"  MASE {mase(y[-24:], mean, y[:-24], 12):.2f}")
    s = model.shape
    other = ETSModel(
        y[:-24], "add", "add" if s.trend else None, s.damped, "add", 12
    ).fit(disp=False, maxiter=2_000)
    ours = np.sum(best_start(s, model.weights, y[:-24])[0] ** 2)
    print("  statsmodels: alpha, beta, gamma", other.params[:3].round(3), end="")
    print(f", squared errors {other.sse:.5f} against {ours:.5f} here")
    gap = abs(other.forecast(24) - mean).max()
    print(f"    the forecasts of the logarithm differ by at most {gap:.4f}")
