"""Chapter 3.5, layer 2: scaling: why the units of a column can decide what a model sees."""

import numpy as np
import polars as pl
from sklearn.model_selection import cross_val_score  # type: ignore[import-untyped]
from sklearn.neighbors import KNeighborsClassifier  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import (  # type: ignore[import-untyped]
    MinMaxScaler,
    RobustScaler,
    StandardScaler,
)

COLS = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
penguins = pl.read_csv("data/penguins.csv").drop_nulls(COLS)
X, y = penguins.select(COLS).to_numpy(), penguins["species"].to_numpy()

# 1. The columns live on very different scales
print("1. spread of each column:")
for c, col in zip(COLS, X.T, strict=True):
    print(
        f"   {c:<18} range {col.min():7.1f} to {col.max():7.1f}   standard deviation {col.std():7.1f}"
    )

# 2. What a distance between two penguins is made of
a, b = X[0], X[200]  # an Adelie and a Chinstrap of similar mass
for i, row in [(0, a), (200, b)]:
    print(f"2. penguin {i}, {y[i]}: " + ", ".join(f"{v:g}" for v in row))
share = (a - b) ** 2 / ((a - b) ** 2).sum()
print(
    "   share of the squared distance from each column, raw:          "
    + "  ".join(f"{s:6.1%}" for s in share)
)
z = (X - X.mean(axis=0)) / X.std(axis=0)
share = (z[0] - z[200]) ** 2 / ((z[0] - z[200]) ** 2).sum()
print(
    "   share of the squared distance from each column, standardized: "
    + "  ".join(f"{s:6.1%}" for s in share)
)

# 3. A nearest-neighbour classifier with and without scaling
print("3. 5-nearest-neighbour accuracy for species, 5-fold cross-validation:")
for name, scaler in [
    ("no scaling", None),
    ("standardized (z-scores)", StandardScaler()),
    ("min-max to [0, 1]", MinMaxScaler()),
    ("robust (median and IQR)", RobustScaler()),
]:
    steps = (
        [scaler, KNeighborsClassifier(n_neighbors=5)]
        if scaler
        else [KNeighborsClassifier(n_neighbors=5)]
    )
    acc = cross_val_score(make_pipeline(*steps), X, y, cv=5)
    print(f"   {name:<25} {acc.mean():.3f}  (folds {acc.min():.3f} to {acc.max():.3f})")

# 4. Mass alone, and mass in kilograms instead of grams
for name, cols in [("body mass only", [3]), ("all four, mass in kg", None)]:
    Xv = X[:, cols] if cols else X * np.array([1, 1, 1, 0.001])
    acc = cross_val_score(KNeighborsClassifier(n_neighbors=5), Xv, y, cv=5)
    print(f"4. unscaled, {name:<22} {acc.mean():.3f}")
