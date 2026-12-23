"""Autocorrelation sees only linear memory. A series can be fully determined by its last value
and look like pure noise to it."""

import numpy as np
from xgboost import XGBRegressor

from series import acf, levinson, ljung_box

type Array = np.ndarray


def logistic(n: int, start: float) -> Array:
    x = np.empty(n)
    x[0] = start
    for t in range(1, n):
        x[t] = 4 * x[t - 1] * (1 - x[t - 1])
    return x


if __name__ == "__main__":
    x = logistic(4_000, 0.123)
    print("x(t+1) = 4 x(t) (1 - x(t)), 4,000 values")
    print(f"  autocorrelation at the lags 1 to 5: {acf(x, 5)[1:].round(3)}")
    print(f"  Ljung-Box test with 20 lags: p = {ljung_box(x, 20)[1]:.2f}")
    print("  share of the variance that is forecast (R2)")
    for h in (1, 2, 4, 6, 8, 12):
        past, future = x[:-h], x[h:]
        half = len(past) // 2
        slope, level = np.polyfit(past[:half], future[:half], 1)
        line = level + slope * past[half:]
        tree = XGBRegressor(n_estimators=300, max_depth=6, learning_rate=0.1, n_jobs=2)
        near = tree.fit(past[:half, None], future[:half]).predict(past[half:, None])
        total = np.var(future[half:])
        r2 = [1 - np.mean((future[half:] - f) ** 2) / total for f in (line, near)]
        print(
            f"    {h:2d} steps ahead: straight line {r2[0]:6.3f}, boosting {r2[1]:6.3f}"
        )

    print("\nA moving average, e(t) + 0.8 e(t-1), forecast from its last p values")
    r = np.zeros(65)
    r[:2] = 1, 0.8 / 1.64
    for p in (1, 2, 4, 8, 16, 32):
        phi, _ = levinson(r[: p + 1])
        left = 1.64 * (1 - phi @ r[1 : p + 1])
        print(f"  p = {p:2d}: variance of the error {left:.4f}, the best possible is 1")
