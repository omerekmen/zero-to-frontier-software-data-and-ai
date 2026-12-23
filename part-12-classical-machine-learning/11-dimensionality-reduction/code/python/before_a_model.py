"""Fewer features before a classifier: 70,000 pictures of clothes with principal components,
with discriminant directions that use the labels, and a case where the variance misleads.
Writes before_a_model.csv."""

import time

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline

from data import Array, clothes

SIZES = (2, 5, 10, 20, 50, 100, 200, 784)


def neighbours() -> KNeighborsClassifier:
    return KNeighborsClassifier(5, algorithm="brute", n_jobs=2)


def compare(z: Array, y: Array, learn: slice, check: slice) -> tuple[float, ...]:
    """Share right and seconds to predict for the neighbours; share right and seconds to fit
    for logistic regression."""
    near = neighbours().fit(z[learn], y[learn])
    t0 = time.perf_counter()
    a = near.score(z[check], y[check])
    t1 = time.perf_counter()
    line = LogisticRegression(alpha=10, max_iter=1000).fit(z[learn], y[learn])
    t2 = time.perf_counter()
    return a, t1 - t0, line.score(z[check], y[check]), t2 - t1


def hidden(rng: np.random.Generator) -> tuple[Array, Array]:
    """Twenty features. The classes differ in one of them, the one with the least variance."""
    y = np.arange(1000) % 2
    x = rng.normal(size=(1000, 20)) * np.linspace(5, 1, 20)
    x[:, -1] = 0.3 * rng.normal(size=1000) + np.where(y == 1, 0.8, -0.8)
    return x, y


if __name__ == "__main__":
    x, y = clothes("train")
    new, truth = clothes("t10k")
    learn, check = slice(0, 50_000), slice(50_000, 60_000)
    pca = PCA(svd_solver="covariance_eigh").fit(x[learn])
    share = np.cumsum(pca.explained_variance_ratio_)
    marks = [int(np.searchsorted(share, q)) + 1 for q in (0.5, 0.8, 0.9, 0.95, 0.99)]
    print(f"components for 50, 80, 90, 95 and 99% of the variance: {marks}")
    z = pca.transform(x)

    print("\n1. Fitted on 50,000 pictures, checked on 10,000 others: share right")
    print(
        "   components   variance   5 neighbours   seconds   logistic   seconds to fit"
    )
    rows = []
    for k in SIZES:
        a, t, b, fit_time = compare(z[:, :k], y, learn, check)
        rows.append((k, share[k - 1], a, t, b, fit_time))
        print(
            f"   {k:10d}   {share[k - 1]:8.1%}   {a:12.4f}   {t:7.2f}   {b:8.4f}   {fit_time:8.1f}"
        )
    columns = ["components", "variance", "neighbours", "seconds", "logistic", "fit"]
    pd.DataFrame(rows, columns=columns).round(4).to_csv(
        "before_a_model.csv", index=False
    )

    best = max(rows, key=lambda row: row[2])[0]
    print(f"\n2. The best number of components, {best}, on the 10,000 test pictures")
    for name, k in ((f"{best} components", best), ("all 784 pixels", 784)):
        model = make_pipeline(PCA(k, svd_solver="covariance_eigh"), neighbours())
        print(f"   {name:24s} {model.fit(x, y).score(new, truth):.4f}")

    print("\n3. Nine numbers per picture, 5 neighbours, the same test")
    for name, reduce in (
        ("principal components", PCA(9, random_state=0)),
        ("discriminant directions", LinearDiscriminantAnalysis(n_components=9)),
    ):
        model = make_pipeline(reduce, neighbours()).fit(x, y)
        print(f"   {name:24s} {model.score(new, truth):.4f}")

    print("\n4. Classes that differ in the direction with the least variance")
    x, y = hidden(np.random.default_rng(0))
    share = np.cumsum(PCA().fit(x).explained_variance_ratio_)
    for name, reduce in (
        (f"PCA, 19 of 20 ({share[18]:.1%} of the variance)", PCA(19)),
        ("one discriminant direction", LinearDiscriminantAnalysis()),
    ):
        model = make_pipeline(reduce, LogisticRegression())
        print(f"   {name:42s} {cross_val_score(model, x, y, cv=5).mean():.3f}")
