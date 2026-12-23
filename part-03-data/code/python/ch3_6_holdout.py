"""Chapter 3.6, layer 1: training, validation and test sets, and why each exists."""

import numpy as np
import polars as pl
from sklearn.linear_model import LinearRegression  # type: ignore[import-untyped]
from sklearn.tree import DecisionTreeRegressor  # type: ignore[import-untyped]

rides = pl.read_parquet(
    "data/rides.parquet",
    columns=["city", "distance_km", "duration_min", "fare_eur"],
    n_rows=100_000,
)
city = rides["city"].to_dummies().to_numpy()
km = rides["distance_km"].to_numpy()
X = np.column_stack([km, rides["duration_min"].to_numpy(), city])
y = rides["fare_eur"].to_numpy()

# 1. Shuffle once, then cut: 300 rows to train, 300 to validate, 20,000 to test
rng = np.random.default_rng(1)
order = rng.permutation(rides.height)
train, valid, test = order[:300], order[300:600], order[600:20_600]
print(f"1. {len(train)} rows to train, {len(valid)} to validate, {len(test):,} to test")


def rmse(model: DecisionTreeRegressor | LinearRegression, rows: np.ndarray) -> float:
    return float(np.sqrt(np.mean((model.predict(X[rows]) - y[rows]) ** 2)))


# 2. A decision tree grown to different depths: the depth is a hyperparameter
print("2. fare from distance, duration and city, decision tree; RMSE in euros:")
print("   depth  train  valid   test")
results = []
for depth in [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20]:
    tree = DecisionTreeRegressor(max_depth=depth, random_state=0).fit(
        X[train], y[train]
    )
    row = (depth, rmse(tree, train), rmse(tree, valid), rmse(tree, test))
    results.append(row)
    print(f"   {row[0]:>5}  {row[1]:.3f}  {row[2]:.3f}  {row[3]:.3f}")

# 3. Choosing the depth: by training error, or by validation error
by_train = min(results, key=lambda r: r[1])
by_valid = min(results, key=lambda r: r[2])
print(f"3. lowest training error:   depth {by_train[0]}, test RMSE {by_train[3]:.3f}")
print(f"   lowest validation error: depth {by_valid[0]}, test RMSE {by_valid[3]:.3f}")

# 4. The same 300 rows with the features of chapter 3.5: city, and city x distance
Z = np.column_stack([city[:, 1:], city * km[:, None]])
linear = LinearRegression().fit(Z[train], y[train])
err = linear.predict(Z[test]) - y[test]
print(f"4. linear model with city x distance: test RMSE {np.sqrt(np.mean(err**2)):.3f}")
