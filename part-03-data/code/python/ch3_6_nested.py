"""Chapter 3.6, layer 4: tuning and judging on the same folds, and nested cross-validation."""

import numpy as np
import polars as pl
from sklearn.model_selection import (  # type: ignore[import-untyped]
    GridSearchCV,
    KFold,
    cross_val_score,
)
from sklearn.neighbors import KNeighborsClassifier  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import StandardScaler  # type: ignore[import-untyped]

GRID = {
    "kneighborsclassifier__n_neighbors": list(range(1, 51)),
    "kneighborsclassifier__weights": ["uniform", "distance"],
    "kneighborsclassifier__p": [1, 2],
}  # 200 combinations of three hyperparameters


def compare(name: str, X: np.ndarray, y: np.ndarray) -> None:
    pipe = make_pipeline(StandardScaler(), KNeighborsClassifier())
    inner = KFold(5, shuffle=True, random_state=0)
    outer = KFold(5, shuffle=True, random_state=1)
    search = GridSearchCV(pipe, GRID, cv=inner).fit(X, y)
    nested = cross_val_score(GridSearchCV(pipe, GRID, cv=inner), X, y, cv=outer)
    print(f"   {name}")
    best = {k.split("__")[1]: v for k, v in search.best_params_.items()}
    print(
        f"     best of 200 settings {best}, its own CV score: {search.best_score_:.3f}"
    )
    print(
        f"     nested CV (tuning redone inside each outer fold): {nested.mean():.3f}"
        f" (folds {nested.min():.3f} to {nested.max():.3f})"
    )


# 1. Real signal: a penguin's sex from its measurements and species
penguins = pl.read_csv("data/penguins.csv").drop_nulls()
COLS = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
Xp = np.column_stack(
    [
        penguins.select(COLS).to_numpy(),
        penguins["species"].to_dummies().to_numpy()[:, 1:],
    ]
)
yp = (penguins["sex"] == "MALE").to_numpy()
print("1. k-nearest neighbours tuned over 200 settings:")
compare(f"penguin sex, {len(yp)} rows", Xp, yp)

# 2. No signal: 150 rows of noise and a coin flip
rng = np.random.default_rng(7)
Xn, yn = rng.normal(size=(150, 10)), rng.integers(0, 2, 150)
compare("coin flip, 150 rows of noise", Xn, yn)
