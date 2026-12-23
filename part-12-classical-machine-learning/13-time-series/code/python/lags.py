"""Forecasting as regression: every row holds what was known at some hour, and the target is
the value h hours later. One model learns from all series at once."""

import numpy as np
from xgboost import XGBRegressor

from data import Series

type Array = np.ndarray


def features(y: Array, now: Array, ahead: Array) -> Array:
    """What is known at the times `now` about the value `ahead` steps later, in units of
    the level of the last week. The lags count back from the same hour of the last day."""
    # the hour of the target, on the last day on which it is known
    base = now + ahead - 24 * ((ahead + 23) // 24)
    known = np.stack([y[np.maximum(base - 24 * d, 0)] for d in range(7)], axis=1)
    recent = np.stack([y[now - lag] for lag in (0, 1, 2, 24, 25, 168)], axis=1)
    total = np.concatenate([[0], np.cumsum(y)])
    day, week = ((total[now + 1] - total[now + 1 - w]) / w for w in (24, 168))
    level = np.maximum(week, 1e-9)
    x = np.column_stack([known, recent, known.mean(1), day]) / level[:, None]
    return np.column_stack([x, ahead, level])


def table(
    series: list[Series], horizon: int, step: int, seed: int
) -> tuple[Array, Array]:
    """Rows from every series: a random horizon for every `step`-th time."""
    rng = np.random.default_rng(seed)
    rows, targets = [], []
    for s in series:
        now = np.arange(24 * 8, len(s.past) - horizon, step)
        ahead = rng.integers(1, horizon + 1, len(now))
        x = features(s.past, now, ahead)
        rows.append(x[:, :-1])
        targets.append(s.past[now + ahead] / x[:, -1])
    return np.concatenate(rows), np.concatenate(targets)


def forecast(model: XGBRegressor, s: Series, horizon: int) -> Array:
    now, ahead = np.full(horizon, len(s.past) - 1), np.arange(1, horizon + 1)
    x = features(s.past, now, ahead)
    return model.predict(x[:, :-1]) * x[:, -1]


def boost(depth: int) -> XGBRegressor:
    return XGBRegressor(
        n_estimators=600,
        learning_rate=0.05,
        max_depth=depth,
        subsample=0.8,
        colsample_bytree=0.8,
        objective="reg:absoluteerror",
        n_jobs=2,
    )


if __name__ == "__main__":
    from data import hourly
    from scores import mase, smape

    series, horizon = hourly(), 48

    def score(group: list[Series], forecasts: list[Array]) -> tuple[float, float]:
        pairs = list(zip(group, forecasts, strict=True))
        scaled = [mase(s.future, f, s.past, 24) for s, f in pairs]
        return float(np.mean(scaled)), float(
            np.mean([smape(s.future, f) for s, f in pairs])
        )

    print(
        f"{len(series)} hourly series. The depth of the trees, chosen on the last two days of the past:"
    )
    short = [Series(s.name, s.past[:-horizon], s.past[-horizon:], 24) for s in series]
    x, y = table(short, horizon, 1, 0)
    tried = {}
    for depth in (8, 12, 16):
        model = boost(depth).fit(x, y)
        tried[depth], _ = score(short, [forecast(model, s, horizon) for s in short])
        print(f"  {depth:2d}: MASE {tried[depth]:.3f}")
    x, y = table(series, horizon, 1, 0)
    model = boost(min(tried, key=lambda d: tried[d])).fit(x, y)
    print(f"The next two days, learned from {len(x):,} rows with {x.shape[1]} features")
    ways = {
        "same hour, last day": [np.tile(s.past[-24:], 2) for s in series],
        "same hour, last week": [s.past[-168:][:horizon] for s in series],
        "one model for all": [forecast(model, s, horizon) for s in series],
    }
    for name, forecasts in ways.items():
        scaled, percent = score(series, forecasts)
        print(f"  {name:21s} MASE {scaled:.3f}   sMAPE {percent:.2f}")
