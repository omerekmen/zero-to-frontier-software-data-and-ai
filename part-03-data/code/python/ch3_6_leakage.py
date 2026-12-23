"""Chapter 3.6, layer 3: two leaks that make a model look better than it is."""

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]
from sklearn.model_selection import (  # type: ignore[import-untyped]
    cross_val_score,
    train_test_split,
)
from sklearn.tree import DecisionTreeRegressor  # type: ignore[import-untyped]

# 1. Duplicates across the split: 4,000 rides plus 1,000 copies, as a double submit would make
rides = pl.read_parquet(
    "data/rides.parquet",
    columns=["ride_id", "city", "distance_km", "duration_min", "fare_eur"],
    n_rows=4000,
)
copies = rides.sample(1000, seed=6)
data = pl.concat([rides, copies]).sample(fraction=1.0, shuffle=True, seed=6)
X = np.column_stack(
    [
        data["distance_km"].to_numpy(),
        data["duration_min"].to_numpy(),
        data["city"].to_dummies().to_numpy(),
    ]
)
y, ids = data["fare_eur"].to_numpy(), data["ride_id"].to_numpy()
# A tree grown until every leaf is pure: it memorizes its training rows
tree = DecisionTreeRegressor(min_samples_leaf=1, random_state=0)
a, b = train_test_split(np.arange(len(y)), test_size=0.2, random_state=0)
tree.fit(X[a], y[a])
twin = np.isin(ids[b], ids[a])  # test rows whose copy sits in the training rows
err = tree.predict(X[b]) - y[b]
print(
    f"1. {len(y):,} rows, {data['ride_id'].n_unique():,} distinct rides; test rows: {len(b)}"
)
print(f"   test RMSE, all test rows:            {np.sqrt(np.mean(err**2)):.3f}")
print(
    f"   test rows with a twin in training:   {np.sqrt(np.mean(err[twin] ** 2)):.3f}  ({twin.sum()} rows)"
)
print(
    f"   test rows without:                   {np.sqrt(np.mean(err[~twin] ** 2)):.3f}"
)
dedup = data.unique("ride_id", keep="first", maintain_order=True)
Xd = np.column_stack(
    [
        dedup["distance_km"].to_numpy(),
        dedup["duration_min"].to_numpy(),
        dedup["city"].to_dummies().to_numpy(),
    ]
)
cv_dup = -cross_val_score(
    tree, X, y, cv=5, scoring="neg_root_mean_squared_error"
).mean()
cv_dedup = -cross_val_score(
    tree, Xd, dedup["fare_eur"].to_numpy(), cv=5, scoring="neg_root_mean_squared_error"
).mean()
print(
    f"   5-fold CV RMSE with the copies {cv_dup:.3f}, after removing them {cv_dedup:.3f}"
)

# 2. A feature recorded after the outcome: a complaint ticket opened after a bad rating
rng = np.random.default_rng(6)
n = 20_000
delay = rng.exponential(3.0, n)  # minutes the car was late; known before the rating
p_low = 1 / (1 + np.exp(-(-2.0 + 0.25 * delay)))
low = rng.random(n) < p_low
# The ticket is opened after the rating, by 60% of unhappy riders and 3% of the others
ticket = rng.random(n) < np.where(low, 0.6, 0.03)
print(f"2. {n:,} rides, {low.mean():.1%} rated 1 or 2; tickets on {ticket.mean():.1%}")
tr, te = np.arange(n) < 15_000, np.arange(n) >= 15_000
honest = LogisticRegression().fit(delay[tr, None], low[tr])
leaky = LogisticRegression().fit(np.column_stack([delay, ticket])[tr], low[tr])
at_test = np.column_stack([delay, ticket])[te]
# When the model is used, the ride has just ended and no ticket exists yet
at_prediction = np.column_stack([delay, np.zeros(n)])[te]
rows = [
    ("delay only", honest.predict_proba(delay[te, None])[:, 1]),
    ("delay + ticket, scored on test data", leaky.predict_proba(at_test)[:, 1]),
    ("delay + ticket, at prediction time", leaky.predict_proba(at_prediction)[:, 1]),
]
for name, prob in rows:
    print(
        f"   {name:<36} AUC {roc_auc_score(low[te], prob):.3f}"
        f"  predicted share low {prob.mean():.1%} (actual {low[te].mean():.1%})"
    )
