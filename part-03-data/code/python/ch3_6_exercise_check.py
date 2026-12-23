"""Chapter 3.6: checks for the exercise answer sketches."""

import time
from collections import Counter

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.metrics import roc_auc_score  # type: ignore[import-untyped]
from sklearn.model_selection import (  # type: ignore[import-untyped]
    GridSearchCV,
    KFold,
    cross_val_score,
)
from sklearn.neighbors import KNeighborsClassifier  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import StandardScaler  # type: ignore[import-untyped]
from sklearn.tree import DecisionTreeRegressor  # type: ignore[import-untyped]
from sklearn.utils import murmurhash3_32  # type: ignore[import-untyped]

rides = pl.read_parquet(
    "data/rides.parquet",
    columns=["ride_id", "city", "distance_km", "duration_min", "fare_eur"],
    n_rows=100_000,
)
X = np.column_stack(
    [
        rides["distance_km"].to_numpy(),
        rides["duration_min"].to_numpy(),
        rides["city"].to_dummies().to_numpy(),
    ]
)
y = rides["fare_eur"].to_numpy()

# L2.1: the depth chosen on 300 validation rows, over 20 different random splits
DEPTHS = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20]
chosen, test_rmse = [], []
for seed in range(20):
    order = np.random.default_rng(seed).permutation(len(y))
    tr, va, te = order[:300], order[300:600], order[600:20_600]
    scores = []
    for d in DEPTHS:
        tree = DecisionTreeRegressor(max_depth=d, random_state=0).fit(X[tr], y[tr])
        v = np.sqrt(np.mean((tree.predict(X[va]) - y[va]) ** 2))
        t = np.sqrt(np.mean((tree.predict(X[te]) - y[te]) ** 2))
        scores.append((v, d, t))
    v, d, t = min(scores)
    chosen.append(d)
    test_rmse.append(t)
print(f"L2.1 depth chosen in 20 splits: {dict(sorted(Counter(chosen).items()))}")
print(
    f"     test RMSE of the chosen trees: {min(test_rmse):.3f} to {max(test_rmse):.3f}"
)

# L2.2: 10-fold against 5-fold cross-validation, 200 shuffles each, on penguin sex
penguins = pl.read_csv("data/penguins.csv").drop_nulls()
COLS = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
Xp = np.column_stack(
    [
        penguins.select(COLS).to_numpy(),
        penguins["species"].to_dummies().to_numpy()[:, 1:],
    ]
)
yp = (penguins["sex"] == "MALE").to_numpy()
model = make_pipeline(StandardScaler(), LogisticRegression())
for k in (5, 10):
    means = np.array(
        [
            cross_val_score(
                model, Xp, yp, cv=KFold(k, shuffle=True, random_state=s)
            ).mean()
            for s in range(200)
        ]
    )
    print(
        f"L2.2 {k:>2}-fold, 200 shuffles: mean {means.mean():.3f}, standard deviation {means.std():.4f}"
    )

# L3.3: how many copies it takes to fool cross-validation
base = rides.head(4000)
memorizer = DecisionTreeRegressor(random_state=0)
for n_copies in [0, 100, 250, 500, 1000, 2000]:
    data = pl.concat([base, base.sample(n_copies, seed=6, with_replacement=True)])
    data = data.sample(fraction=1.0, shuffle=True, seed=6)
    Xc = np.column_stack(
        [
            data["distance_km"].to_numpy(),
            data["duration_min"].to_numpy(),
            data["city"].to_dummies().to_numpy(),
        ]
    )
    rmse = -cross_val_score(
        memorizer,
        Xc,
        data["fare_eur"].to_numpy(),
        cv=5,
        scoring="neg_root_mean_squared_error",
    ).mean()
    print(
        f"L3.3 {n_copies:>5} copies ({n_copies / (4000 + n_copies):5.1%} of rows): CV RMSE {rmse:.3f}"
    )

# L3.4: each feature alone against the target, in the ticket example of layer 3
rng = np.random.default_rng(6)  # the same draws as ch3_6_leakage.py, part 2
n = 20_000
delay = rng.exponential(3.0, n)
low = rng.random(n) < 1 / (1 + np.exp(-(-2.0 + 0.25 * delay)))
ticket = rng.random(n) < np.where(low, 0.6, 0.03)
print(
    f"L3.4 AUC of delay alone {roc_auc_score(low, delay):.3f},"
    f" of ticket alone {roc_auc_score(low, ticket):.3f}"
)
print(
    f"     share of low ratings among rides with a ticket {low[ticket].mean():.1%},"
    f" without {low[~ticket].mean():.1%}"
)

# L4.5: the optimism of the best CV score grows with the number of settings tried
noise_rng = np.random.default_rng(7)  # the same coin flip as ch3_6_nested.py
Xn, yn = noise_rng.normal(size=(150, 10)), noise_rng.integers(0, 2, 150)
pipe = make_pipeline(StandardScaler(), KNeighborsClassifier())
inner = KFold(5, shuffle=True, random_state=0)
K = "kneighborsclassifier__n_neighbors"
grids: list[dict[str, list[object]]] = [
    {K: [15]},
    {K: list(range(1, 6))},
    {K: list(range(1, 26))},
    {
        K: list(range(1, 51)),
        "kneighborsclassifier__weights": ["uniform", "distance"],
        "kneighborsclassifier__p": [1, 2],
    },
]
for grid in grids:
    size = int(np.prod([len(v) for v in grid.values()]))
    best = GridSearchCV(pipe, grid, cv=inner).fit(Xn, yn).best_score_
    print(f"L4.5 coin flip, {size:>3} settings tried: best CV score {best:.3f}")

# L4.6: the Rust split against the Python rule, and the Python speed
rust = pl.read_csv("data/split_rust.csv")
python = np.array(
    [
        murmurhash3_32(str(k), seed=36, positive=True) % 10_000 < 2000
        for k in rust["key"]
    ]
)
print(
    f"L4.6 Rust vs Python on 10,000 keys: {(python != rust['test'].to_numpy().astype(bool)).sum()} mismatches"
)
times = []
for _ in range(4):
    start = time.perf_counter()
    count = sum(
        murmurhash3_32(str(k), seed=36, positive=True) % 10_000 < 2000
        for k in range(1_100_000)
    )
    times.append(time.perf_counter() - start)
print(
    f"     Python, 1,100,000 keys: {count:,} in test, {min(times):.2f} to {max(times):.2f} s over 4 runs"
)
