"""Write the data and the reference answers that the Rust crates read: the breast-cancer
split, the digits with XGBoost's margins, an XGBoost model of the flights with rows to score,
and the synthetic data of timings.py as raw little-endian float32."""

from pathlib import Path

import numpy as np
import xgboost as xgb
from sklearn.datasets import load_breast_cancer, load_digits, make_classification
from sklearn.model_selection import train_test_split

from flights import CATEGORICAL, FEATURES, by_day, load


def save(name: str, *columns: np.ndarray) -> None:
    np.savetxt(name, np.column_stack(columns), delimiter=",", fmt="%.9g")


x, y = load_breast_cancer(return_X_y=True)
xt, xv, yt, yv = train_test_split(x, y, test_size=0.3, random_state=0, stratify=y)
save("bc_train.csv", xt, yt)
save("bc_test.csv", xv, yv)
print(f"breast cancer: {len(yt)} training and {len(yv)} test tumours")

digits, label = load_digits(return_X_y=True)
even = (label % 2 == 0).astype(int)
gaps = np.where(np.random.default_rng(0).random(digits.shape) < 0.2, np.nan, digits)
for name, pixels in (("digits", digits), ("digits_gaps", gaps)):
    xt, xv, yt, yv = train_test_split(pixels, even, test_size=0.5, random_state=0)
    model = xgb.XGBClassifier(
        n_estimators=100,
        learning_rate=0.1,
        max_depth=6,
        tree_method="exact",
        base_score=0.5,
    ).fit(xt, yt)
    save(f"{name}_train.csv", xt, yt)
    save(f"{name}_test.csv", xv, yv)
    save(f"{name}_xgboost.csv", model.predict(xv, output_margin=True))
    leaves = model.get_booster().trees_to_dataframe()["Feature"].eq("Leaf").sum()
    print(
        f"{name}: XGBoost has {leaves} leaves, test accuracy {model.score(xv, yv):.4f}"
    )

flights = load()
table, late = flights[FEATURES], flights["late"].to_numpy()
train, valid, test = by_day(flights)[0]
model = xgb.XGBClassifier(
    n_estimators=5000, learning_rate=0.1, early_stopping_rounds=50
)
model.fit(
    table[train], late[train], eval_set=[(table[valid], late[valid])], verbose=False
)
booster = model.get_booster()[: model.best_iteration + 1]
booster.save_model("flights_model.json")
rows = table[test].iloc[::7].head(10_000)
margins = booster.predict(xgb.DMatrix(rows), output_margin=True)
codes = rows.assign(**{c: rows[c].cat.codes for c in CATEGORICAL}).to_numpy("<f4")
codes.tofile("flights_rows.f32")
margins.astype("<f4").tofile("flights_margins.f32")
size = Path("flights_model.json").stat().st_size
print(
    f"flights: {booster.num_boosted_rounds()} trees, flights_model.json {size:,} bytes,"
    f" {len(rows):,} rows with {np.isnan(codes).mean():.1%} missing values"
)

xs, ys = make_classification(
    n_samples=1_100_000,
    n_features=20,
    n_informative=10,
    n_redundant=0,
    n_clusters_per_class=4,
    flip_y=0.05,
    random_state=0,
)  # the data of timings.py
xs.astype("<f4").tofile("syn_x.f32")
ys.astype(np.uint8).tofile("syn_y.u8")
print(
    f"synthetic: {xs.shape[0]:,} rows x {xs.shape[1]} features -> syn_x.f32, syn_y.u8"
)
