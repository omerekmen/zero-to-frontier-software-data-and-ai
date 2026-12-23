"""What a series remembers: autocorrelation, partial autocorrelation, and a test for what a
model has left over."""

import numpy as np
from scipy.stats import chi2

type Array = np.ndarray


def difference(x: Array, lag: int = 1) -> Array:
    return x[lag:] - x[:-lag]


def acf(x: Array, lags: int) -> Array:
    """The correlation of the series with itself, 0 to `lags` steps earlier."""
    x = x - x.mean()
    return np.array([x[k:] @ x[: len(x) - k] for k in range(lags + 1)]) / (x @ x)


def levinson(r: Array) -> tuple[Array, Array]:
    """The best linear forecast from the last values, for one value more in every round
    (Durbin and Levinson). Returns the weights of the last round, and the newest weight of
    every round, which is the partial autocorrelation."""
    phi, partial, left = np.zeros(0), np.ones(len(r)), 1.0
    for k in range(1, len(r)):
        partial[k] = (r[k] - phi @ r[k - 1 : 0 : -1]) / left
        phi = np.append(phi - partial[k] * phi[::-1], partial[k])
        left *= 1 - partial[k] ** 2
    return phi, partial


def pacf(x: Array, lags: int) -> Array:
    return levinson(acf(x, lags))[1]


def ljung_box(x: Array, lags: int, fitted: int = 0) -> tuple[float, float]:
    """Is anything left to remember? The statistic and its p-value."""
    n, r = len(x), acf(x, lags)[1:]
    q = n * (n + 2) * np.sum(r**2 / (n - np.arange(1, lags + 1)))
    return float(q), float(chi2.sf(q, lags - fitted))


if __name__ == "__main__":
    from statsmodels.stats.diagnostic import acorr_ljungbox
    from statsmodels.tsa.stattools import acf as sm_acf
    from statsmodels.tsa.stattools import pacf as sm_pacf

    from data import air

    x = np.log(air())
    steps = {
        "logarithm": x,
        "yearly difference": difference(x, 12),
        "both differences": difference(difference(x, 12)),
    }
    print("Airline passengers: autocorrelation at the lags 1, 2, 3, 12, 13")
    for name, s in steps.items():
        r, q = acf(s, 24), ljung_box(s, 24)
        print(f"  {name:18s} {r[[1, 2, 3, 12, 13]].round(3)}   Ljung-Box p {q[1]:.0e}")
        gap = max(
            abs(r - sm_acf(s, nlags=24)).max(),
            abs(pacf(s, 24) - sm_pacf(s, nlags=24, method="ldb")).max(),
        )
        p = acorr_ljungbox(s, [24])["lb_pvalue"].iloc[0]
        print(f"    against statsmodels: {gap:.0e}, p-value {abs(p - q[1]):.0e}")

    rng = np.random.default_rng(0)
    e = rng.normal(size=10_000)
    ar, ma = np.zeros(10_000), e.copy()
    ma[1:] += 0.8 * e[:-1]
    for t in range(1, 10_000):
        ar[t] = 0.8 * ar[t - 1] + e[t]
    print("\n10,000 simulated values: lags 1 to 5")
    for name, s in (("AR(1), 0.8", ar), ("MA(1), 0.8", ma)):
        print(f"  {name}: autocorrelation {acf(s, 5)[1:].round(2)}, ", end="")
        print(f"partial {pacf(s, 5)[1:].round(2)}")
