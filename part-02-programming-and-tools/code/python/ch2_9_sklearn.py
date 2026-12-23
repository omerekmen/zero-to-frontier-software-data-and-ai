"""Chapter 2.9, layer 2: the scikit-learn side of src/bin/linfa.rs, on the same rides."""

import time
from collections.abc import Callable
from typing import Any

import numpy as np
import polars as pl
from sklearn.cluster import KMeans  # type: ignore[import-untyped]
from sklearn.linear_model import (  # type: ignore[import-untyped]
    LinearRegression,
    LogisticRegression,
)
from sklearn.tree import DecisionTreeClassifier  # type: ignore[import-untyped]


def timed(f: Callable[[], Any]) -> tuple[float, Any]:
    t = time.perf_counter()
    out = f()
    return (time.perf_counter() - t) * 1e3, out


rides = pl.read_csv(
    "data/rides.csv", columns=["city", "distance_km", "duration_min", "fare_eur"]
)
# The cities in the order they first appear, as in the Rust program.
cities = rides["city"].unique(maintain_order=True).to_list()
city = rides["city"].to_numpy()
d = rides["distance_km"].to_numpy()
t_min = rides["duration_min"].to_numpy()
fare = rides["fare_eur"].to_numpy()
n_train = 800_000

# 1. Linear regression: an indicator and indicator x distance per city, no intercept.
onehot = np.stack([(city == c).astype(float) for c in cities], axis=1)
x_lin = np.hstack([onehot, onehot * d[:, None]])
ms, lin = timed(
    lambda: LinearRegression(fit_intercept=False).fit(x_lin[:n_train], fare[:n_train])
)
r2 = lin.score(x_lin[n_train:], fare[n_train:])
print(f"1. linear regression: {ms:.0f} ms, test R^2 {r2:.4f}")
for i, c in enumerate(cities):
    print(f"   {c:<9} base {lin.coef_[i]:.3f}, per km {lin.coef_[len(cities) + i]:.4f}")

# 2. Logistic regression: is the ride in Madrid, from standardized distance and fare?
x2 = np.column_stack([d, fare])
x2 = (x2 - x2[:n_train].mean(0)) / x2[:n_train].std(0)
y2 = city == "Madrid"
ms, logit = timed(
    lambda: LogisticRegression(max_iter=200).fit(x2[:n_train], y2[:n_train])
)
acc = logit.score(x2[n_train:], y2[n_train:])
print(
    f"2. logistic regression: {ms:.0f} ms, test accuracy {acc:.4f}, base rate {y2[n_train:].mean():.4f}"
)

# 3. k-means, k = 6, on standardized distance and duration.
x3 = np.column_stack([d, t_min])
x3 = (x3 - x3.mean(0)) / x3.std(0)
ms, km = timed(lambda: KMeans(n_clusters=6, n_init=1, random_state=0).fit(x3))
print(f"3. k-means: {ms:.0f} ms, {km.n_iter_} iterations, inertia {km.inertia_:.1f}")

# 4. Decision tree: which city, from distance and fare?
ms, tree = timed(
    lambda: DecisionTreeClassifier(max_depth=8, random_state=0).fit(
        x2[:n_train], city[:n_train]
    )
)
print(
    f"4. decision tree, depth 8: {ms:.0f} ms, test accuracy {tree.score(x2[n_train:], city[n_train:]):.4f}"
)
