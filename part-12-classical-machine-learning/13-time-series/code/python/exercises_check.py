"""The numbers in the answer sketches of the exercises."""

from pathlib import Path

import numpy as np
from scipy.stats import binom

from arima import fit
from blind_spot import logistic
from data import Series, air, hourly, m3
from kalman import Model, run
from lags import boost, forecast, table
from scores import mase
from series import acf

type Array = np.ndarray

if __name__ == "__main__":
    print(f"3. four or more of 20 outside, by chance: {binom.sf(3, 20, 0.05):.3f}")
    print("4.", acf(np.array([1.0, 2, 3, 2, 1, 2, 3, 2]), 4).round(3))

    h = np.array([1, 2, 3])
    print(
        "5. forecasts",
        20 + 8 * 0.5**h,
        "+-",
        (1.96 * np.sqrt(4 * (1 - 0.25**h))).round(2),
    )

    one = np.eye(1)
    gap = np.array([10.0, 12, np.nan, 15])
    f = run(Model(one[0], one, one, 2.0, np.zeros(1), 1e12 * one), gap)
    print(
        "6. variance before",
        f.before_cov[1:, 0, 0].round(3),
        " level",
        f.after[:, 0].round(3),
    )

    psi = [1.0, 1.2]
    for _ in range(400):
        psi.append(1.2 * psi[-1] - 0.32 * psi[-2])
    v = np.cumsum(np.square(psi))
    print(
        "7. psi",
        np.round(psi[1:4], 3),
        f"variance after 3 steps {v[2]:.3f}, far away {v[-1]:.3f}",
    )

    rng = np.random.default_rng(0)
    e = rng.normal(size=100_000)
    x = e[1:] + 2 * e[:-1]
    guess, shocks = 0.0, []
    for value in x:
        shocks.append(value - 0.5 * guess)
        guess = shocks[-1]
    print(
        f"8. autocorrelation {acf(x, 1)[1]:.3f}, variance of the errors with 0.5: {np.var(shocks):.3f}"
    )

    y = air()
    mean, sd = fit(y[:120], ((0, 1, 1), (0, 1, 1)), 12).forecast(24)
    inside = np.sum(abs(y[120:] - mean) < 1.96 * sd)
    print(
        f"9. without logarithms: off by {np.mean(abs(mean / y[120:] - 1)):.1%}, {inside} of 24 inside"
    )
    print(
        f"   95% range of the first and the last month: +-{1.96 * sd[0]:.0f}, +-{1.96 * sd[-1]:.0f}"
    )
    summer = np.arange(24) % 12 == 6
    print(f"   July: {mean[summer].round()} instead of {y[120:][summer]}")

    print(
        "10. shock / noise for the gains 0.2, 0.5, 0.8:",
        [round(k**2 / (1 - k), 3) for k in (0.2, 0.5, 0.8)],
    )
    print(f"    equal variances: gain {(np.sqrt(5) - 1) / 2:.3f}")
    limits = [(np.sqrt(r**2 + 3) - r) ** 2 for r in (0, 0.5, 0.9)]
    print("11. the average wins while the variance is below", np.round(limits, 2))
    print("12.", [f"{(0.9 + step) / (365 * step):.3f}" for step in (0.005, 0.02, 0.1)])

    n = 40_000 * 500
    print(
        "13. hours on one core at 20 ms and 0.05 ms:", n * 0.02 / 3600, n * 5e-5 / 3600
    )

    series, horizon = hourly(), 48
    seen = rng.permutation(len(series)) < len(series) // 2
    longer = [
        Series(s.name, np.append(s.past, s.future), s.future, 24) if k else s
        for s, k in zip(series, seen, strict=True)
    ]
    print("16. MASE of the hourly series, by whether the model has seen their future")
    for name, group in (("clean", series), ("half seen", longer)):
        a, b = table(group, horizon, 1, 0)
        model = boost(16).fit(a, b)
        scaled = np.array(
            [mase(s.future, forecast(model, s, horizon), s.past, 24) for s in series]
        )
        print(
            f"    {name:10s} seen half {scaled[seen].mean():.3f}, other half {scaled[~seen].mean():.3f}"
        )

    saved = np.load(Path(__file__).parent / "m3_forecasts.npz")
    plain, weighted = [], []
    for period in ("YEARLY", "QUARTERLY", "MONTHLY", "OTHER"):
        now = saved[period.lower()][:, 1:, 0].astype(float)
        old = saved[period.lower() + "_holdout"][:, 1:, 0].astype(float)
        for s, g, before in zip(m3(period), now, old, strict=True):
            miss = ((before - s.past[-len(s.future) :]) ** 2).mean(1)
            share = 1 / (miss + 1e-9)
            plain.append(mase(s.future, g.mean(0), s.past, s.season))
            weighted.append(mase(s.future, share @ g / share.sum(), s.past, s.season))
    more = np.subtract(weighted, plain)
    error = more.std() / len(more) ** 0.5
    print(
        f"17. plain average {np.mean(plain):.3f}, weights by past errors {np.mean(weighted):.3f}, ",
        end="",
    )
    print(f"difference {more.mean():+.3f} +- {1.96 * error:.3f}")

    steps = []
    for start in rng.uniform(0.1, 0.9, 1_000):
        apart = abs(logistic(100, start) - logistic(100, start + 1e-10))
        steps.append(int(np.argmax(apart > 0.1)))
    print(
        f"18. steps until two starts 1e-10 apart differ by 0.1: {np.mean(steps):.1f}; ",
        end="",
    )
    print(f"log2(1e9) = {np.log2(1e9):.1f}")
