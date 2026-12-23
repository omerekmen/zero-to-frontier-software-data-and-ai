"""Generative against discriminative (Ng and Jordan, 2002): learning curves of naive Bayes
and logistic regression on two real data sets and on simulated data where the naive Bayes
assumption holds and where it fails."""

import csv
import warnings
from math import erf, sqrt

import numpy as np
from numpy.typing import NDArray
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.datasets import load_breast_cancer, load_digits
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import BernoulliNB, GaussianNB
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore", category=ConvergenceWarning)
Array = NDArray[np.float64]


class SharedVarianceNB(ClassifierMixin, BaseEstimator):
    """Gaussian naive Bayes with one variance per feature shared by all classes: the
    continuous-input model of Ng and Jordan, whose decision boundary is linear."""

    def fit(self, x: Array, y: NDArray[np.int64]) -> "SharedVarianceNB":
        self.classes_, idx = np.unique(y, return_inverse=True)
        k = len(self.classes_)
        self.mean_ = np.array([x[idx == c].mean(axis=0) for c in range(k)])
        resid = x - self.mean_[idx]
        self.var_ = (resid**2).mean(axis=0) + 1e-9 * x.var(axis=0).max()
        self.log_prior_ = np.log(np.bincount(idx) / len(y))
        return self

    def predict(self, x: Array) -> NDArray[np.int64]:
        jll = np.column_stack(
            [
                self.log_prior_[c]
                - 0.5 * (((x - self.mean_[c]) ** 2) / self.var_).sum(axis=1)
                for c in range(len(self.classes_))
            ]
        )
        return self.classes_[jll.argmax(axis=1)]


def logistic(alpha: float) -> ClassifierMixin:
    return make_pipeline(
        StandardScaler(), LogisticRegression(alpha=alpha, max_iter=5000)
    )


def curve(
    x: Array,
    y: NDArray[np.int64],
    models: dict[str, ClassifierMixin],
    sizes: list[int],
    reps: int,
) -> dict[str, list[float]]:
    """Mean test error over `reps` random training sets of each size; the rest is the test set."""
    out: dict[str, list[float]] = {name: [] for name in models}
    for m in sizes:
        errs: dict[str, list[float]] = {name: [] for name in models}
        for r in range(reps):
            x_tr, x_te, y_tr, y_te = train_test_split(
                x, y, train_size=m, stratify=y, random_state=r
            )
            for name, model in models.items():
                model.fit(x_tr, y_tr)
                errs[name].append(float((model.predict(x_te) != y_te).mean()))
        for name in models:
            out[name].append(float(np.mean(errs[name])))
    return out


def show(title: str, sizes: list[int], res: dict[str, list[float]]) -> None:
    print(title)
    print("      m  " + "  ".join(f"{name:>15}" for name in res))
    for i, m in enumerate(sizes):
        print(f"   {m:4}  " + "  ".join(f"{res[name][i]:15.4f}" for name in res))


rows: list[list[str]] = []

x, y = load_breast_cancer(return_X_y=True)
sizes = [10, 20, 40, 80, 160, 320]
res = curve(
    x,
    y,
    {
        "NB shared var": SharedVarianceNB(),
        "GaussianNB": GaussianNB(),
        "logistic a=1e-4": logistic(1e-4),
        "logistic a=1": logistic(1.0),
    },
    sizes,
    reps=100,
)
show(
    "1. Breast cancer (30 features), test error, mean of 100 training sets", sizes, res
)

x, y = load_digits(return_X_y=True)
xb = (x > 7).astype(float)
sizes = [30, 60, 120, 240, 480, 960]
res = curve(
    xb,
    y,
    {
        "Bernoulli NB": BernoulliNB(),
        "logistic a=1e-4": logistic(1e-4),
        "logistic a=1": logistic(1.0),
    },
    sizes,
    reps=20,
)
show(
    "\n2. Digits, pixels > 7 as 64 binary features, 10 classes, mean of 20 training sets",
    sizes,
    res,
)
print("\n3. Simulated: 10 independent Gaussian features, class means 0.4 apart on each")
rng = np.random.default_rng(0)
D, SHIFT, N = 10, 0.4, 40_000
bayes = 0.5 * (1 + erf(-(SHIFT * sqrt(D) / 2) / sqrt(2)))
print(f"   Bayes error Phi(-0.4 * sqrt(10) / 2) = {bayes:.4f}")
y_sim = np.repeat([0, 1], N // 2)
x_sim = rng.normal(size=(N, D)) + SHIFT * y_sim[:, None]
sizes = [20, 50, 100, 200, 500, 2000, 10000]
res = curve(
    x_sim,
    y_sim,
    {"NB shared var": SharedVarianceNB(), "logistic a=1e-4": logistic(1e-4)},
    sizes,
    reps=20,
)
show("   (a) the naive Bayes assumption holds", sizes, res)
for i, m in enumerate(sizes):
    rows.append(
        [
            "holds",
            str(m),
            f"{res['NB shared var'][i]:.5f}",
            f"{res['logistic a=1e-4'][i]:.5f}",
        ]
    )
copies = np.repeat(x_sim[:, :2], 8, axis=1) + 0.1 * rng.normal(size=(N, 16))
x_dup = np.hstack([x_sim, copies])
res = curve(
    x_dup,
    y_sim,
    {"NB shared var": SharedVarianceNB(), "logistic a=1e-4": logistic(1e-4)},
    sizes,
    reps=20,
)
show(
    "   (b) the first two features copied 8 more times each (with small noise): "
    "same information, strongly dependent features",
    sizes,
    res,
)
for i, m in enumerate(sizes):
    rows.append(
        [
            "fails",
            str(m),
            f"{res['NB shared var'][i]:.5f}",
            f"{res['logistic a=1e-4'][i]:.5f}",
        ]
    )
with open("ng_jordan.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["assumption", "m", "naive_bayes", "logistic"])
    w.writerows(rows)
