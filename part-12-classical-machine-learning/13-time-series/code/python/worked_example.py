"""The worked example of the chapter: every number can be checked by hand."""

import numpy as np

from kalman import Model, run
from scores import mase
from series import acf, pacf

if __name__ == "__main__":
    print("1. What a series remembers")
    x = np.array([4.0, 6, 5, 3, 2, 4])
    print(
        "  gaps to the mean",
        x - x.mean(),
        " squares add up to",
        ((x - x.mean()) ** 2).sum(),
    )
    print("  autocorrelation at the lags 1, 2, 3:", acf(x, 3)[1:].round(3))
    print("  partial, at the lags 1 and 2:       ", pacf(x, 2)[1:].round(3))

    print(
        "2. A series that returns: mean 10, phi 0.8, shocks of variance 1, last value 15"
    )
    h = np.array([1, 2, 3, 5, 10])
    print("  steps ahead ", *(f"{k:6d}" for k in h), "   far away")
    print("  forecast    ", *(f"{10 + 0.8**k * 5:6.2f}" for k in h), "    10")
    variance = (1 - 0.64**h) / (1 - 0.64)
    print("  variance    ", *(f"{v:6.2f}" for v in variance), f"    {1 / 0.36:.2f}")
    print(
        "  95% within  ",
        *(f"{1.96 * v**0.5:6.2f}" for v in variance),
        f"    {1.96 / 0.6:.2f}",
    )

    print("3. Exponential smoothing by one half: 10, 12, 11, 15")
    y = np.array([10.0, 12, 11, 15])
    level = [y[0]]
    for value in y[1:]:
        level.append(level[-1] + 0.5 * (value - level[-1]))
    print(
        "  level",
        *level,
        "  weights of the four values: 1/8, 1/8, 1/4, 1/2 ->",
        y @ [1 / 8, 1 / 8, 1 / 4, 1 / 2],
    )

    print("4. The same values, a level that wanders (shocks 1) under noise (2)")
    one = np.eye(1)
    f = run(
        Model(one[0], one, one, 2.0, np.zeros(1), 1e12 * one),
        np.append(y, [np.nan] * 4),
    )
    gain = f.before_cov[:, 0, 0] / f.variance
    for t in range(4):
        print(
            f"  value {y[t]:4.0f}: variance before {min(f.before_cov[t, 0, 0], 9e9):6.3g}, gain {gain[t]:.3f}, "
            f"level {f.after[t, 0]:.3f}, variance after {f.after_cov[t, 0, 0]:.3f}"
        )
    p = 1.0
    for _ in range(50):
        p = p * 2 / (p + 2) + 1
    print(f"  in the long run: variance before {p:.3f}, gain {p / (p + 2):.3f}")

    print("5. Which number is the best forecast? Demand 0, 0, 0, 0, 5")
    d = np.array([0.0, 0, 0, 0, 5])
    for name, g in (("the median", 0), ("the mean", 1), ("the 90% quantile", 5)):
        cost = np.where(d > g, 9 * (d - g), g - d).mean()
        print(
            f"  {name:17s} {g}: absolute error {abs(d - g).mean():.1f}, "
            f"squared error {((d - g) ** 2).mean():.1f}, cost {cost:.1f}"
        )

    print("6. An error without a unit")
    past, future, guess = (
        np.array([10.0, 14, 11, 13]),
        np.array([15.0, 12]),
        np.array([13.0, 13]),
    )
    print(
        f"  steps of the past {abs(np.diff(past))}, errors {abs(future - guess)}: ",
        end="",
    )
    print(f"MASE {mase(future, guess, past):.2f}")
