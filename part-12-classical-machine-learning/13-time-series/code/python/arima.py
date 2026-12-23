"""Seasonal ARIMA models, fitted by exact maximum likelihood. An order is written
((p, d, q), (P, D, Q)), as in the airline model ((0, 1, 1), (0, 1, 1))."""

from dataclasses import dataclass

import numpy as np
from scipy.linalg import solve_discrete_lyapunov
from scipy.optimize import minimize

from series import difference, levinson

type Array = np.ndarray
type Order = tuple[tuple[int, int, int], tuple[int, int, int]]


def stable(x: Array) -> Array:
    """Any numbers to the weights of a stationary autoregression: they become partial
    autocorrelations, which only have to lie between -1 and 1 (Monahan, 1984)."""
    phi = np.zeros(0)
    for r in x / np.sqrt(1 + x**2):
        phi = np.append(phi - r * phi[::-1], r)
    return phi


def spread(weights: Array, season: int) -> Array:
    """1 - w1 B^s - w2 B^2s - ... as a polynomial in B, the step back by one."""
    out = np.zeros(len(weights) * season + 1)
    out[0], out[season::season] = 1, -weights
    return out


def errors(y: Array, ar: Array, ma: Array) -> tuple[Array, Array]:
    """The one-step errors of an ARMA process and their variances in units of the shock's:
    a Kalman filter whose state holds the next forecasts (Harvey). `ar` and `ma` are
    polynomials with a leading 1."""
    r = max(len(ar) - 1, len(ma))
    move = np.zeros((r, r))
    move[: len(ar) - 1, 0] = -ar[1:]
    move[: r - 1, 1:] = np.eye(r - 1)
    load = np.append(ma, np.zeros(r - len(ma)))
    shock = np.outer(load, load)
    a, p = np.zeros(r), solve_discrete_lyapunov(move, shock)
    gap, variance = np.empty(len(y)), np.empty(len(y))
    for t, value in enumerate(y):
        gap[t], variance[t] = value - a[0], p[0, 0]
        gain = p[:, 0] / p[0, 0]
        a, p = a + gain * gap[t], p - np.outer(gain, p[0])
        a, p = move @ a, move @ p @ move.T + shock
    return gap, variance


@dataclass
class Arima:
    order: Order
    season: int
    ar: Array  # polynomials without the differences
    ma: Array
    mean: float
    sigma2: float
    log_likelihood: float
    y: Array
    shocks: Array  # the one-step errors at the end of the series

    @property
    def aicc(self) -> float:
        (p, d, q), (sp, sd, sq) = self.order
        n = len(self.y) - d - sd * self.season
        k = p + q + sp + sq + 1 + (d + sd == 0)
        return -2 * self.log_likelihood + 2 * k * n / (n - k - 1)

    def forecast(self, horizon: int) -> tuple[Array, Array]:
        """Mean and standard deviation of the next values."""
        (_, d, _), (_, sd, _) = self.order
        whole = self.ar
        for lag in [1] * d + [self.season] * sd:
            whole = np.convolve(whole, spread(np.ones(1), lag))
        y, e = list(self.y - self.mean), list(self.shocks)
        for _ in range(horizon):
            past = sum(w * y[-i] for i, w in enumerate(whole[1:], 1))
            y.append(sum(w * e[-i] for i, w in enumerate(self.ma[1:], 1)) - past)
            e.append(0.0)
        # what a shock does to the values after it
        psi = np.append(self.ma, np.zeros(horizon))[:horizon]
        for j in range(1, horizon):
            back = min(j, len(whole) - 1)
            psi[j] -= whole[1 : back + 1] @ psi[j - back : j][::-1]
        sd_ahead = np.sqrt(self.sigma2 * np.cumsum(psi**2))
        return np.array(y[-horizon:]) + self.mean, sd_ahead


def fit(y: Array, order: Order, season: int = 1) -> Arima:
    (p, d, q), (sp, sd, sq) = order
    w = y
    for lag in [1] * d + [season] * sd:
        w = difference(w, lag)
    free = d + sd == 0  # the mean is a parameter only without differences

    def polynomials(x: Array) -> tuple[Array, Array]:
        a, b, c, e = np.split(x, np.cumsum([p, sp, q]))
        ar = np.convolve(spread(stable(a), 1), spread(stable(b), season))
        ma = np.convolve(spread(stable(c), 1), spread(stable(e), season))
        return ar, ma

    def loss(x: Array) -> float:
        shift = x[-1] * w.std() if free else 0.0
        gap, v = errors(w - shift, *polynomials(x[: p + sp + q + sq]))
        return 0.5 * float(np.sum(np.log(v)) + len(w) * np.log(np.mean(gap**2 / v)))

    start = np.zeros(p + sp + q + sq + free)
    if p:  # the weights that the autocorrelations suggest
        r = np.array([w[k:] @ w[: len(w) - k] for k in range(p + 1)])
        partial = levinson(r / r[0])[1][1:]
        start[:p] = partial / np.sqrt(1 - partial**2)
    if free:
        start[-1] = w.mean() / w.std()
    x = minimize(loss, start, method="BFGS").x if len(start) else start
    ar, ma = polynomials(x[: p + sp + q + sq])
    mean = float(x[-1] * w.std()) if free else 0.0
    gap, v = errors(w - mean, ar, ma)
    sigma2 = float(np.mean(gap**2 / v))
    total = -loss(x) - 0.5 * len(w) * (np.log(2 * np.pi) + 1)
    return Arima(order, season, ar, ma, mean, sigma2, total, y, gap)


if __name__ == "__main__":
    import warnings

    from statsmodels.tsa.statespace.sarimax import SARIMAX

    from data import air
    from series import ljung_box

    warnings.simplefilter("ignore")
    y = np.log(air())
    model = fit(y, ((0, 1, 1), (0, 1, 1)), 12)
    print("Airline model for the logarithm of the passengers")
    print(
        f"  weights of the last shock {model.ma[1]:.4f}, of the one a year ago {model.ma[12]:.4f}"
    )
    print(
        f"  variance {model.sigma2:.6f}, log-likelihood {model.log_likelihood:.2f}, ",
        end="",
    )
    print(f"AICc {model.aicc:.1f}")
    q, p = ljung_box(model.shocks, 24, 2)
    print(f"  what is left over: Ljung-Box p {p:.2f}")
    other = SARIMAX(
        y, order=(0, 1, 1), seasonal_order=(0, 1, 1, 12), simple_differencing=True
    ).fit(disp=False)
    print("  statsmodels:", *(f"{v:.4f}" for v in other.params[:2]), end="")
    print(f", variance {other.params[2]:.6f}, log-likelihood {other.llf:.2f}")

    short = fit(y[:-24], ((0, 1, 1), (0, 1, 1)), 12)
    mean, sd = short.forecast(24)
    miss = abs(np.exp(mean) / np.exp(y[-24:]) - 1)
    inside = abs(y[-24:] - mean) < 1.96 * sd
    print("  the last two years, forecast from the years before:")
    print(
        f"    off by {miss.mean():.1%} on average, {inside.sum()} of 24 inside the 95% interval"
    )
    naive = abs(np.exp(np.tile(y[-36:-24], 2)) / np.exp(y[-24:]) - 1)
    print(f"    the same month of the last known year: off by {naive.mean():.1%}")
    ahead = (
        SARIMAX(
            y[:-24],
            order=(0, 1, 1),
            seasonal_order=(0, 1, 1, 12),
            simple_differencing=False,
        )
        .fit(disp=False)
        .get_forecast(24)
    )
    print(
        f"    statsmodels: forecasts differ by at most {abs(ahead.predicted_mean - mean).max():.4f}"
    )

    print("Orders by AICc, all with both differences")
    table = []
    for p in range(3):
        for q in range(3):
            for sp in range(2):
                for sq in range(2):
                    m = fit(y, ((p, 1, q), (sp, 1, sq)), 12)
                    table.append((m.aicc, p, q, sp, sq))
    for value, p, q, sp, sq in sorted(table)[:4]:
        print(f"  ({p}, 1, {q}) ({sp}, 1, {sq}): {value:.1f}")
