"""Evaluation in practice: a leak that fakes skill, baselines, and choosing a threshold.

1. Pure noise: selecting features on all the data before cross-validation reports skill
   that does not exist; selecting inside the pipeline does not.
2. RAND, 10+ doctor visits: a logistic regression against base-rate and coin-flip baselines,
   on six scores at once.
3. The F1-optimal threshold, chosen on training folds and applied to a held-out test set,
   compared with one chosen on the test set itself. Writes thresholds.csv.
"""

import numpy as np
import statsmodels.api as sm
from sklearn.dummy import DummyClassifier
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import (
    StratifiedKFold,
    cross_val_predict,
    cross_val_score,
    cross_validate,
    train_test_split,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from metrics import threshold_counts

rng = np.random.default_rng(0)
folds = StratifiedKFold(5, shuffle=True, random_state=0)

# 1. A leak: 100 cases, 10,000 noise features, random labels
X_noise = rng.normal(size=(100, 10_000))
y_noise = rng.integers(0, 2, size=100)
# the leak: the 20 features are picked using every label, test folds included
leaky_X = SelectKBest(f_classif, k=20).fit_transform(X_noise, y_noise)
leaky = cross_val_score(LogisticRegression(), leaky_X, y_noise, cv=folds)
honest = cross_val_score(
    make_pipeline(SelectKBest(f_classif, k=20), LogisticRegression()),
    X_noise,
    y_noise,
    cv=folds,
)
print("1. noise only (true accuracy 0.5), 5-fold cross-validated accuracy")
print(
    f"   features chosen before the split: {leaky.mean():.3f} (folds {np.round(leaky, 2)})"
)
print(
    f"   features chosen inside each fold: {honest.mean():.3f} (folds {np.round(honest, 2)})"
)

# 2. Baselines on the RAND data
df = sm.datasets.randhie.load_pandas().data
y = (df["mdvis"] >= 10).to_numpy(dtype=int)
X = df.drop(columns="mdvis").to_numpy(dtype=float)
scoring = [
    "accuracy",
    "balanced_accuracy",
    "roc_auc",
    "average_precision",
    "neg_log_loss",
    "neg_brier_score",
]
models = {
    "base rate (prior)": DummyClassifier(strategy="prior"),
    "coin flip": DummyClassifier(strategy="uniform", random_state=0),
    "logistic regression": make_pipeline(StandardScaler(), LogisticRegression()),
}
print(f"\n2. RAND, {len(y)} person-years, prevalence {y.mean():.4f}; 5-fold means")
labels = ["accuracy", "bal. acc.", "ROC AUC", "AP", "log loss", "Brier"]
print(f"   {'model':20s}" + "".join(f"{label:>10s}" for label in labels))
for name, model in models.items():
    res = cross_validate(model, X, y, cv=folds, scoring=scoring)
    vals = [abs(res[f"test_{s}"].mean()) for s in scoring]
    print(f"   {name:20s}" + "".join(f"{v:10.4f}" for v in vals))

# 3. The threshold that maximizes F1: choose it on training folds, then test it
X_tr, X_te, y_tr, y_te = train_test_split(
    X, y, test_size=0.3, stratify=y, random_state=0
)
model = make_pipeline(StandardScaler(), LogisticRegression())
p_oof = cross_val_predict(model, X_tr, y_tr, cv=folds, method="predict_proba")[:, 1]


def f1_by_threshold(yy: np.ndarray, pp: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    tps, fps, thr = threshold_counts(yy, pp)
    return thr, 2 * tps / (tps + fps + tps[-1])  # 2TP / (2TP + FP + FN), as FN = P - TP


thr_tr, f1_tr = f1_by_threshold(y_tr, p_oof)
best = int(np.argmax(f1_tr))
t_star, f1_star = float(thr_tr[best]), float(f1_tr[best])
print("\n3. F1 against the threshold, on out-of-fold training predictions")
print(
    f"   best threshold {t_star:.4f} gives F1 {f1_star:.4f}; F1*/2 = {f1_star / 2:.4f}"
)
half = f1_score(y_tr, (p_oof >= f1_star / 2).astype(int))
print(f"   at the threshold F1*/2 instead: F1 {half:.4f}")
print(
    f"   at the default threshold 0.5: F1 {f1_score(y_tr, (p_oof >= 0.5).astype(int)):.4f}"
)
model.fit(X_tr, y_tr)
p_te = model.predict_proba(X_te)[:, 1]
thr_te, f1_te = f1_by_threshold(y_te, p_te)
print(
    f"   test set ({len(y_te)} cases), threshold {t_star:.4f} from training: "
    f"F1 {f1_score(y_te, (p_te >= t_star).astype(int)):.4f}"
)
print(
    f"   test set, threshold tuned on the test set itself ({thr_te[np.argmax(f1_te)]:.4f}): "
    f"F1 {f1_te.max():.4f}  <- optimistic"
)

# precision, recall and F1 against the threshold, on the training folds, for the chart
grid = np.round(np.arange(0.01, 0.41, 0.01), 2)
with open("thresholds.csv", "w") as f:
    f.write("threshold,precision,recall,f1\n")
    for t in grid:
        flagged = p_oof >= t
        tp = int(np.sum(flagged & (y_tr == 1)))
        prec = tp / max(int(flagged.sum()), 1)
        rec = tp / int(y_tr.sum())
        f1 = 2 * prec * rec / (prec + rec) if tp else 0.0
        f.write(f"{t:.2f},{prec:.4f},{rec:.4f},{f1:.4f}\n")
