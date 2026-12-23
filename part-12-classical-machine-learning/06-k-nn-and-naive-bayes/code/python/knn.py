"""k-nearest neighbours from scratch: checked against scikit-learn, the effect of k on a
problem with a known Bayes error, and the effect of feature scaling."""

import csv
from math import exp, log

import numpy as np
from numpy.typing import NDArray
from sklearn.datasets import load_breast_cancer, load_digits, load_wine
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import MinMaxScaler, StandardScaler

Array = NDArray[np.float64]


def squared_distances(a: Array, b: Array) -> Array:
    """All squared Euclidean distances between rows of a and rows of b."""
    d = (a * a).sum(axis=1)[:, None] + (b * b).sum(axis=1)[None, :] - 2.0 * a @ b.T
    return np.maximum(d, 0.0)  # rounding can make tiny distances negative


class KNN:
    def __init__(self, k: int, weights: str = "uniform") -> None:
        self.k, self.weights = k, weights

    def fit(self, x: Array, y: NDArray[np.int64]) -> "KNN":
        self.x = x
        self.classes, self.y = np.unique(y, return_inverse=True)
        return self

    def kneighbors(self, q: Array) -> tuple[Array, NDArray[np.intp]]:
        d = squared_distances(q, self.x)
        # the k smallest distances in each row, in no particular order
        idx = np.argpartition(d, self.k - 1, axis=1)[:, : self.k]
        order = np.take_along_axis(d, idx, axis=1).argsort(axis=1, kind="stable")
        idx = np.take_along_axis(idx, order, axis=1)
        return np.sqrt(np.take_along_axis(d, idx, axis=1)), idx

    def predict_proba(self, q: Array) -> Array:
        dist, idx = self.kneighbors(q)
        if self.weights == "uniform":
            w = np.ones_like(dist)
        else:  # inverse distance; an exact match takes all the weight
            with np.errstate(divide="ignore"):
                w = 1.0 / dist
            exact = np.isinf(w).any(axis=1)
            w[exact] = np.isinf(w[exact]).astype(float)
        votes = np.zeros((len(q), len(self.classes)))
        rows = np.repeat(np.arange(len(q)), self.k)
        np.add.at(votes, (rows, self.y[idx].ravel()), w.ravel())
        return votes / votes.sum(axis=1, keepdims=True)

    def predict(self, q: Array) -> NDArray[np.int64]:
        # argmax returns the first maximum, so ties go to the smallest label, as in sklearn
        return self.classes[self.predict_proba(q).argmax(axis=1)]


print("1. From scratch against scikit-learn (70/30 split, brute-force search)")
print("   data            k  weights   accuracy  agree  max |proba diff|")
datasets = {
    "breast cancer": (load_breast_cancer(return_X_y=True), True),
    "wine": (load_wine(return_X_y=True), True),
    "digits": (load_digits(return_X_y=True), False),
}
for name, ((x_all, y_all), scale) in datasets.items():
    x_tr, x_te, y_tr, y_te = train_test_split(
        x_all, y_all, test_size=0.3, stratify=y_all, random_state=0
    )
    if scale:
        scaler = StandardScaler().fit(x_tr)
        x_tr, x_te = scaler.transform(x_tr), scaler.transform(x_te)
    for k in (1, 5, 15):
        for weights in ("uniform", "distance"):
            mine = KNN(k, weights).fit(x_tr, y_tr)
            ref = KNeighborsClassifier(
                n_neighbors=k, weights=weights, algorithm="brute"
            )
            ref.fit(x_tr, y_tr)
            pred = mine.predict(x_te)
            agree = (pred == ref.predict(x_te)).mean()
            diff = np.abs(mine.predict_proba(x_te) - ref.predict_proba(x_te)).max()
            acc = (pred == y_te).mean()
            if diff > 1e-12:  # which test points differ, and why
                gap = np.abs(mine.predict_proba(x_te) - ref.predict_proba(x_te))
                differ = gap.max(axis=1) > 1e-12
                d_sorted = np.sort(squared_distances(x_te, x_tr), axis=1)
                tied = d_sorted[:, k - 1] == d_sorted[:, k]
                ties_note = (
                    f"  <- {differ.sum()} test points differ, all with a distance tie at "
                    f"the k-th neighbour: {bool(np.all(tied[differ]))}"
                )
            else:
                ties_note = ""
            print(
                f"   {name:14} {k:2}  {weights:8}  {acc:8.4f}  {agree:5.3f}  {diff:.1e}"
                + ties_note
            )

print("\n2. The effect of k: two classes in 2-D, N(0, I) and N(0, 9I), equal priors")
SCALE = 3.0
t = 2 * SCALE**2 * log(SCALE**2) / (SCALE**2 - 1)  # Bayes boundary: |x|^2 = t
bayes = 0.5 * (exp(-t / 2) + 1 - exp(-t / (2 * SCALE**2)))  # |x|^2 / s^2 is chi^2_2
print(f"   Bayes rule: class 1 when |x|^2 > {t:.4f}; Bayes error {bayes:.4f}")
rng = np.random.default_rng(0)
N_TRAIN, N_TEST, REPS = 200, 20_000, 20
ks = [1, 3, 5, 7, 9, 15, 21, 31, 41, 51, 71, 101, 151, 199]


def sample(n: int) -> tuple[Array, NDArray[np.int64]]:
    y = np.repeat([0, 1], n // 2)
    x = rng.normal(size=(n, 2))
    x[y == 1] *= SCALE
    return x, y


x_test, y_test = sample(N_TEST)
train_err = np.zeros((REPS, len(ks)))
cv_err = np.zeros((REPS, len(ks)))
test_err = np.zeros((REPS, len(ks)))
folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
for r in range(REPS):
    x_tr, y_tr = sample(N_TRAIN)
    for j, k in enumerate(ks):
        model = KNN(k).fit(x_tr, y_tr)
        train_err[r, j] = (model.predict(x_tr) != y_tr).mean()
        test_err[r, j] = (model.predict(x_test) != y_test).mean()
        errs = []
        for a, b in folds.split(x_tr, y_tr):
            if k <= len(a):
                m = KNN(k).fit(x_tr[a], y_tr[a])
                errs.append((m.predict(x_tr[b]) != y_tr[b]).mean())
        cv_err[r, j] = np.mean(errs) if errs else np.nan
print(f"   {N_TRAIN} training points, {N_TEST:,} test points, {REPS} training sets")
print("     k   train    5-fold CV   test")
rows: list[list[str]] = []
for j, k in enumerate(ks):
    tr, te = train_err[:, j].mean(), test_err[:, j].mean()
    cv_mean = cv_err[:, j].mean()  # nan where k exceeds the training folds
    has_cv = not np.isnan(cv_mean)
    cv_txt = f"{cv_mean:9.4f}" if has_cv else "        -"
    print(f"   {k:3}  {tr:6.4f}  {cv_txt}  {te:7.4f}")
    rows.append([str(k), f"{tr:.5f}", f"{cv_mean:.5f}" if has_cv else "", f"{te:.5f}"])
best = int(np.argmin(test_err.mean(axis=0)))
best_cv = np.nanargmin(cv_err, axis=1)
print(f"   lowest mean test error at k = {ks[best]}: {test_err.mean(axis=0)[best]:.4f}")
picked = np.array([test_err[r, best_cv[r]] for r in range(REPS)])
chosen = [ks[i] for i in best_cv]
tally = ", ".join(f"k={k} x{chosen.count(k)}" for k in ks if chosen.count(k))
print(f"   k chosen by 5-fold CV on each training set: {tally}")
print(f"   mean test error with the CV choice: {picked.mean():.4f}")
with open("knn_k.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["k", "train_error", "cv_error", "test_error"])
    w.writerows(rows)

print(
    "\n3. Scaling: wine data, 13 features on different scales, 5-NN, 5-fold CV accuracy"
)
wine = load_wine()
x_w, y_w = wine.data, wine.target
ranges = np.ptp(x_w, axis=0)
lo, hi = int(ranges.argmin()), int(ranges.argmax())
print(
    f"   feature ranges: smallest {ranges[lo]:.2f} ({wine.feature_names[lo]}), "
    f"largest {ranges[hi]:.0f} ({wine.feature_names[hi]})"
)
folds5 = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
for label, model in [
    ("raw features", KNeighborsClassifier(5)),
    ("min-max scaled", make_pipeline(MinMaxScaler(), KNeighborsClassifier(5))),
    ("standardized", make_pipeline(StandardScaler(), KNeighborsClassifier(5))),
]:
    s = cross_val_score(model, x_w, y_w, cv=folds5)
    print(f"   {label:15} {s.mean():.4f} (folds {s.min():.3f}-{s.max():.3f})")
