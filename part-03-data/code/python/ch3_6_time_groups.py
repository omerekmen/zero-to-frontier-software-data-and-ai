"""Chapter 3.6, layer 3: splits that respect time and groups."""

import numpy as np
import polars as pl
from sklearn.ensemble import RandomForestRegressor  # type: ignore[import-untyped]
from sklearn.linear_model import LinearRegression  # type: ignore[import-untyped]
from sklearn.model_selection import (  # type: ignore[import-untyped]
    GroupKFold,
    KFold,
    TimeSeriesSplit,
    cross_val_score,
)

# 1. Time: the flights model of chapter 3.5 (log passengers, trend + one-hot month)
flights = pl.read_csv("data/flights.csv")
y = flights["passengers"].to_numpy().astype(float)
t = np.arange(len(y), dtype=float)
month = np.arange(len(y)) % 12 + 1
X = np.column_stack([t, (month[:, None] == np.arange(2, 13)).astype(float)])
fit = t < 120  # 1949 to 1958; 1959 and 1960 stay unseen until the end


def mape(splitter: KFold | TimeSeriesSplit) -> list[tuple[str, float]]:
    """Mean absolute percentage error of each test fold within 1949 to 1958, with its years."""
    out = []
    Xf, yf = X[fit], y[fit]
    for a, b in splitter.split(Xf):
        pred = np.exp(LinearRegression().fit(Xf[a], np.log(yf[a])).predict(Xf[b]))
        first, last = 1949 + b.min() // 12, 1949 + b.max() // 12
        span = str(first) if first == last else f"{first}-{last}"
        years = "mixed" if isinstance(splitter, KFold) else span
        out.append((years, float(np.mean(np.abs(pred - yf[b]) / yf[b]))))
    return out


print(
    "1. flights, estimated forecast error (MAPE) by how the validation folds are cut:"
)
for name, splitter in [
    ("random 5-fold", KFold(5, shuffle=True, random_state=0)),
    ("time order, 1 year ahead", TimeSeriesSplit(5, test_size=12)),
    ("time order, 2 years ahead", TimeSeriesSplit(4, test_size=24)),
]:
    folds = mape(splitter)
    mean = np.mean([f for _, f in folds])
    detail = ", ".join(
        f"{f:.1%}" if yr == "mixed" else f"{yr} {f:.1%}" for yr, f in folds
    )
    print(f"   {name:<26} {mean:5.1%}  ({detail})")
model = LinearRegression().fit(X[fit], np.log(y[fit]))
real = np.mean(np.abs(np.exp(model.predict(X[~fit])) - y[~fit]) / y[~fit])
print(f"   the real forecast of 1959-1960:  {real:5.1%}")

# 2. Groups: 400 riders with 25 rides each; each rider tips by a personal habit
rng = np.random.default_rng(4)
RIDERS, RIDES = 400, 25
home = rng.uniform(0, 10, (RIDERS, 2))  # where each rider lives, in km on a map
habit = rng.normal(0, 1, RIDERS)  # euros each rider adds to every tip
rider = np.repeat(np.arange(RIDERS), RIDES)
km = rng.lognormal(1.0, 0.6, RIDERS * RIDES)
tip = 0.3 * km + habit[rider] + rng.normal(0, 0.5, RIDERS * RIDES)
features = {
    "distance only, linear": (km[:, None], LinearRegression()),
    "distance + home, forest": (
        np.column_stack([km, home[rider]]),
        RandomForestRegressor(100, min_samples_leaf=5, random_state=0, n_jobs=-1),
    ),
}
print(
    f"2. tips of {RIDERS} riders x {RIDES} rides; R-squared by how the folds are cut:"
)
for name, (Xg, est) in features.items():
    random_cv = cross_val_score(
        est, Xg, tip, cv=KFold(5, shuffle=True, random_state=0), scoring="r2"
    )
    group_cv = cross_val_score(
        est, Xg, tip, cv=GroupKFold(5), groups=rider, scoring="r2"
    )
    print(
        f"   {name:<24} random folds {random_cv.mean():.3f}   folds by rider {group_cv.mean():.3f}"
    )
