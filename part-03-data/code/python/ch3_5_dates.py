"""Chapter 3.5, layer 2: features from dates: trend, month as a number, as categories, and as a circle."""

import numpy as np
import polars as pl
from sklearn.linear_model import LinearRegression  # type: ignore[import-untyped]

flights = pl.read_csv("data/flights.csv").with_columns(
    t=pl.int_range(pl.len()), m=pl.int_range(pl.len()) % 12 + 1
)
t, m = flights["t"].to_numpy().astype(float), flights["m"].to_numpy()
y = flights["passengers"].to_numpy().astype(float)
# 1949 to 1958 to fit; 1959 and 1960 to test, the way a forecast would be used
train = t < 120
# 11 columns, February to December; January is the reference
onehot = (m[:, None] == np.arange(2, 13)).astype(float)
angle = 2 * np.pi * (m - 1) / 12
circle = np.column_stack(
    [np.sin(angle), np.cos(angle), np.sin(2 * angle), np.cos(2 * angle)]
)

designs = {
    "trend only": t[:, None],
    "trend + month as 1..12": np.column_stack([t, m]),
    "trend + sine and cosine (2 waves)": np.column_stack([t, circle]),
    "trend + one-hot month": np.column_stack([t, onehot]),
}
print("1. log(passengers) from date features; fit 1949-1958, test 1959-1960:")
predictions = {}
for name, X in designs.items():
    model = LinearRegression().fit(X[train], np.log(y[train]))
    pred = np.exp(model.predict(X[~train]))
    predictions[name] = pred
    err = pred - y[~train]
    mape = np.mean(np.abs(err) / y[~train])
    print(
        f"   {name:<34} {X.shape[1]:>2} columns  RMSE {np.sqrt(np.mean(err**2)):5.1f}"
        f"  MAPE {mape:5.1%}  bias {err.mean():+5.1f}  spread {err.std():4.1f}"
    )

# 2. The same best features on the raw counts instead of their logarithm
X = designs["trend + one-hot month"]
raw = LinearRegression().fit(X[train], y[train]).predict(X[~train])
err = raw - y[~train]
print(
    f"2. trend + one-hot month on raw passengers:  RMSE {np.sqrt(np.mean(err**2)):5.1f}"
    f"  MAPE {np.mean(np.abs(err) / y[~train]):5.1%}  bias {err.mean():+5.1f}  spread {err.std():4.1f}"
)

swing = {
    "actual": y[~train],
    "log model": predictions["trend + one-hot month"],
    "raw model": raw,
}
print(
    "   highest minus lowest month, 1959 and 1960: "
    + ", ".join(
        f"{k} {v[:12].max() - v[:12].min():.0f} and {v[12:].max() - v[12:].min():.0f}"
        for k, v in swing.items()
    )
)

# 3. Month numbers put December far from January; the circle puts them next to each other
dec, jan, jun = circle[11, :2], circle[12, :2], circle[5, :2]
print(
    f"3. distance December-January: as numbers {abs(12 - 1)}, on the circle {np.linalg.norm(dec - jan):.3f}"
)
print(
    f"   distance December-June:    as numbers {abs(12 - 6)}, on the circle {np.linalg.norm(dec - jun):.3f}"
)

# 4. Test months for the chart: actual, and two of the forecasts
best, naive = (
    predictions["trend + one-hot month"],
    predictions["trend + month as 1..12"],
)
print(
    "4. test months (actual/one-hot forecast/month-number forecast), January to December:"
)
triples = [
    f"{a:.0f}/{b:.0f}/{c:.0f}" for a, b, c in zip(y[~train], best, naive, strict=True)
]
print("   1959: " + " ".join(triples[:12]))
print("   1960: " + " ".join(triples[12:]))
