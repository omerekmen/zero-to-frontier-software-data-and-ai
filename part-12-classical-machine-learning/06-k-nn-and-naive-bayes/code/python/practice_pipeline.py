"""k-NN and naive Bayes in a real workflow: choosing k inside cross-validation, and
checking and fixing naive Bayes probabilities."""

import warnings

import numpy as np
from numpy.typing import NDArray
from sklearn.calibration import CalibratedClassifierCV
from sklearn.datasets import load_breast_cancer
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss
from sklearn.model_selection import (
    GridSearchCV,
    StratifiedKFold,
    cross_val_score,
    train_test_split,
)
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore", category=ConvergenceWarning)
Array = NDArray[np.float64]

x, y = load_breast_cancer(return_X_y=True)
print(f"Breast cancer: {len(y)} tumours, {x.shape[1]} features, {y.mean():.3f} benign")

print("\n1. Choosing k, the weighting and the distance inside cross-validation")
pipe = Pipeline([("scale", StandardScaler()), ("knn", KNeighborsClassifier())])
grid = {
    "knn__n_neighbors": list(range(1, 32, 2)),
    "knn__weights": ["uniform", "distance"],
    "knn__p": [1, 2],  # Manhattan or Euclidean
}
inner = StratifiedKFold(n_splits=5, shuffle=True, random_state=1)
outer = StratifiedKFold(n_splits=5, shuffle=True, random_state=2)
search = GridSearchCV(pipe, grid, cv=inner).fit(x, y)
best = search.best_params_
print(
    f"   best on all data: k = {best['knn__n_neighbors']}, {best['knn__weights']}, "
    f"p = {best['knn__p']}; its inner CV accuracy {search.best_score_:.4f}"
)
nested = cross_val_score(GridSearchCV(pipe, grid, cv=inner), x, y, cv=outer)
print(
    f"   nested CV accuracy (search repeated inside each outer fold): {nested.mean():.4f}"
)
print(f"   {len(search.cv_results_['params'])} settings searched")
for k in (1, 5, 15, 31):
    s = cross_val_score(
        make_pipeline(StandardScaler(), KNeighborsClassifier(k)), x, y, cv=outer
    )
    print(f"   fixed k = {k:2}: outer CV accuracy {s.mean():.4f}")


def ece(p: Array, y_true: NDArray[np.int64], bins: int = 10) -> float:
    """Expected calibration error with equal-width bins of the predicted probability."""
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1)
    total = 0.0
    for b in range(bins):
        mask = idx == b
        if mask.any():
            total += mask.mean() * abs(p[mask].mean() - y_true[mask].mean())
    return total


print("\n2. Naive Bayes probabilities: 50 random 70/30 splits, mean over splits")
models = {
    "GaussianNB": lambda: GaussianNB(),
    "GaussianNB + sigmoid": lambda: CalibratedClassifierCV(
        GaussianNB(), method="sigmoid", cv=5
    ),
    "GaussianNB + isotonic": lambda: CalibratedClassifierCV(
        GaussianNB(), method="isotonic", cv=5
    ),
    "logistic (a = 1)": lambda: make_pipeline(
        StandardScaler(), LogisticRegression(max_iter=5000)
    ),
    "15-NN": lambda: make_pipeline(StandardScaler(), KNeighborsClassifier(15)),
}
print(
    "   model                    accuracy  log loss   Brier     ECE   share p<0.001 or >0.999"
)
for name, make in models.items():
    acc, ll, br, ec, extreme = [], [], [], [], []
    for r in range(50):
        x_tr, x_te, y_tr, y_te = train_test_split(
            x, y, test_size=0.3, stratify=y, random_state=r
        )
        m = make().fit(x_tr, y_tr)
        p = m.predict_proba(x_te)[:, 1]
        acc.append(((p > 0.5) == y_te).mean())
        ll.append(log_loss(y_te, np.clip(p, 1e-15, 1 - 1e-15), labels=[0, 1]))
        br.append(brier_score_loss(y_te, p))
        ec.append(ece(p, y_te))
        extreme.append(((p < 1e-3) | (p > 1 - 1e-3)).mean())
    print(
        f"   {name:24} {np.mean(acc):8.4f}  {np.mean(ll):8.4f}  {np.mean(br):6.4f}  "
        f"{np.mean(ec):6.4f}  {np.mean(extreme):8.3f}"
    )

print("\n3. Why naive Bayes is overconfident: correlated features count twice")
corr = np.corrcoef(x, rowvar=False)
upper = np.abs(corr[np.triu_indices_from(corr, k=1)])
print(
    f"   |correlation| between feature pairs: median {np.median(upper):.2f}, "
    f"{(upper > 0.9).sum()} of {len(upper)} pairs above 0.9"
)
names = load_breast_cancer().feature_names
i, j = np.unravel_index(np.argmax(np.abs(corr - np.eye(len(corr)))), corr.shape)
print(f"   most correlated pair: {names[i]} and {names[j]}, r = {corr[i, j]:.4f}")
