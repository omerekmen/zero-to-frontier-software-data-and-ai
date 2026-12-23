"""Chapter 3.5, layers 3 and 4: choosing features, and the leak of choosing them before cross-validation."""

import numpy as np
import polars as pl
from sklearn.feature_selection import (  # type: ignore[import-untyped]
    RFE,
    SelectKBest,
    f_classif,
    mutual_info_regression,
)
from sklearn.linear_model import (  # type: ignore[import-untyped]
    Lasso,
    LassoCV,
    LinearRegression,
    LogisticRegression,
)
from sklearn.model_selection import cross_val_score  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import StandardScaler  # type: ignore[import-untyped]

# 1. Fare data with 3 kinds of column: the real causes, a redundant proxy, and pure noise
rng = np.random.default_rng(5)
rides = pl.read_parquet(
    "data/rides.parquet",
    columns=["city", "distance_km", "duration_min", "fare_eur"],
    n_rows=5000,
)
cities = rides["city"].to_dummies().drop("city_Lisbon")
names = ["distance_km", "duration_min", *cities.columns] + [
    f"noise_{i:02d}" for i in range(20)
]
X = np.column_stack(
    [
        rides["distance_km"],
        rides["duration_min"],
        cities.to_numpy(),
        rng.normal(size=(rides.height, 20)),
    ]
)
y = rides["fare_eur"].to_numpy()
r = np.corrcoef(X[:, 0], X[:, 1])[0, 1]
print(
    f"1. {X.shape[0]:,} rides, {X.shape[1]} candidate columns; distance and duration correlate at r = {r:.2f}"
)

# 2. Three selectors
Xs = StandardScaler().fit_transform(X)
lasso = LassoCV(cv=5, random_state=0).fit(Xs, y)
coef = dict(zip(names, lasso.coef_, strict=True))
kept = [n for n, c in coef.items() if abs(c) > 1e-6]
biggest_noise = max(abs(c) for n, c in coef.items() if n.startswith("noise"))
print(
    f"2. Lasso, alpha {lasso.alpha_:.4f} chosen by CV, keeps {len(kept)} of {len(names)}, {sum(n.startswith('noise') for n in kept)} of them noise"
)
print(
    f"   coefficients: distance {coef['distance_km']:.3f}, duration {coef['duration_min']:.3f}, largest noise {biggest_noise:.3f}"
)
for alpha in [0.02, 0.05]:
    strong = Lasso(alpha=alpha).fit(Xs, y)
    print(
        f"   alpha {alpha}: keeps {', '.join(n for n, c in zip(names, strong.coef_, strict=True) if abs(c) > 1e-6)}"
    )
mi = mutual_info_regression(X, y, random_state=0)
order = np.argsort(-mi)
print(
    "   mutual information, top 8: "
    + ", ".join(f"{names[i]} {mi[i]:.2f}" for i in order[:8])
)
rfe = RFE(LinearRegression(), n_features_to_select=5).fit(Xs, y)
print(
    f"   RFE down to 5: {', '.join(n for n, s in zip(names, rfe.support_, strict=True) if s)}"
)

# 3. Does dropping columns cost anything? 5-fold cross-validated RMSE
subsets = {
    "all 26 columns": names,
    "the 5 RFE kept": [n for n, s in zip(names, rfe.support_, strict=True) if s],
    "distance only": ["distance_km"],
    "duration only": ["duration_min"],
}
for label, cols in subsets.items():
    idx = [names.index(c) for c in cols]
    rmse = -cross_val_score(
        LinearRegression(), X[:, idx], y, cv=5, scoring="neg_root_mean_squared_error"
    )
    print(f"3. {label:<16} RMSE {rmse.mean():.3f}")

# 4. The leak: choose the "best" columns on all the data, then cross-validate on the same data
n, p = 200, 5000
noise = rng.normal(size=(n, p))
coin = rng.integers(0, 2, size=n)  # a target with nothing to find
chosen = SelectKBest(f_classif, k=20).fit(noise, coin).get_support()
leaky = cross_val_score(LogisticRegression(max_iter=2000), noise[:, chosen], coin, cv=5)
honest = cross_val_score(
    make_pipeline(SelectKBest(f_classif, k=20), LogisticRegression(max_iter=2000)),
    noise,
    coin,
    cv=5,
)
print(f"4. {n} rows, {p:,} columns of pure noise, a coin-flip target:")
print(
    f"   select 20 on all rows, then 5-fold CV: accuracy {leaky.mean():.3f} (folds {leaky.min():.2f}-{leaky.max():.2f})"
)
print(
    f"   select inside each fold (pipeline):    accuracy {honest.mean():.3f} (folds {honest.min():.2f}-{honest.max():.2f})"
)
