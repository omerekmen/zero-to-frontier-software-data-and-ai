"""Chapter 3.6, layer 2: how much one split can mislead, and what cross-validation buys."""

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.model_selection import (  # type: ignore[import-untyped]
    KFold,
    LeaveOneOut,
    StratifiedKFold,
    cross_val_score,
    train_test_split,
)
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import StandardScaler  # type: ignore[import-untyped]

# Predict a penguin's sex from its measurements and species: harder than species
penguins = pl.read_csv("data/penguins.csv").drop_nulls()
COLS = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
X = np.column_stack(
    [
        penguins.select(COLS).to_numpy(),
        penguins["species"].to_dummies().to_numpy()[:, 1:],
    ]
)
y = (penguins["sex"] == "MALE").to_numpy()
model = make_pipeline(StandardScaler(), LogisticRegression())
print(f"1. {len(y)} penguins, {y.mean():.1%} male")

# 2. The same model scored on 200 different random 80/20 splits
holdout = []
for seed in range(200):
    a, b, c, d = train_test_split(X, y, test_size=0.2, random_state=seed)
    holdout.append(model.fit(a, c).score(b, d))
h = np.array(holdout)
print(
    f"2. 200 single 80/20 splits: accuracy {h.min():.3f} to {h.max():.3f},"
    f" mean {h.mean():.3f}, standard deviation {h.std():.3f}"
)

# 3. 5-fold cross-validation, also repeated with 200 different shuffles
cv5 = np.array(
    [
        cross_val_score(model, X, y, cv=KFold(5, shuffle=True, random_state=s)).mean()
        for s in range(200)
    ]
)
print(
    f"3. 200 runs of 5-fold CV:   accuracy {cv5.min():.3f} to {cv5.max():.3f},"
    f" mean {cv5.mean():.3f}, standard deviation {cv5.std():.3f}"
)

# 4. Leave-one-out: n folds of one penguin each, so n fits instead of 5
loo = cross_val_score(model, X, y, cv=LeaveOneOut())
print(f"4. leave-one-out: {len(loo)} fits, accuracy {loo.mean():.3f}")

# 5. Folds and a rare class: Chinstrap penguins are a fifth of the data
chin = (penguins["species"] == "Chinstrap").to_numpy()
print(f"5. Chinstrap share overall {chin.mean():.1%}; share in each test fold:")
for name, cv in [
    ("plain", KFold(5, shuffle=True, random_state=3)),
    ("stratified", StratifiedKFold(5, shuffle=True, random_state=3)),
]:
    shares = [chin[test].mean() for _, test in cv.split(X, chin)]
    print(f"   {name:<10} " + "  ".join(f"{s:.1%}" for s in shares))

# 6. For the chart: the 200 holdout accuracies and 200 CV means, in bins of 0.02
edges = np.arange(0.80, 1.0001, 0.02)
for label, values in [("holdout", h), ("5-fold", cv5)]:
    counts = np.histogram(values, bins=edges)[0]
    print(f"6. {label:<8} " + " ".join(str(c) for c in counts))
