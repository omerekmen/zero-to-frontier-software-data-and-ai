"""Kernel SVMs at scale, on one thread: training and prediction time of an exact RBF SVM
as n grows, against a linear SVM and against linear SVMs on approximate kernel features
(Nystroem; random Fourier features)."""

import time
from collections.abc import Callable
from functools import partial
from typing import Any

from sklearn.datasets import make_classification
from sklearn.kernel_approximation import Nystroem, RBFSampler
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, LinearSVC
from threadpoolctl import threadpool_limits

GAMMA = 0.05  # scikit-learn's gamma="scale" for 20 standardized features: 1 / (20 * 1)


def best_of(f: Callable[[], Any], repeat: int = 3) -> tuple[float, Any]:
    """Fastest of `repeat` calls in seconds, and the last call's result."""
    times, out = [], None
    for _ in range(repeat):
        t0 = time.perf_counter()
        out = f()
        times.append(time.perf_counter() - t0)
    return min(times), out


def exact(x: Any, y: Any) -> Pipeline:
    return make_pipeline(StandardScaler(), SVC(gamma=GAMMA)).fit(x, y)


def linear(x: Any, y: Any) -> Pipeline:
    return make_pipeline(StandardScaler(), LinearSVC(random_state=0)).fit(x, y)


def approx(kind: str, components: int, x: Any, y: Any) -> Pipeline:
    feats = (
        Nystroem(gamma=GAMMA, n_components=components, random_state=0)
        if kind == "nystroem"
        else RBFSampler(gamma=GAMMA, n_components=components, random_state=0)
    )
    return make_pipeline(StandardScaler(), feats, LinearSVC(random_state=0)).fit(x, y)


x, y = make_classification(
    n_samples=42_000,
    n_features=20,
    n_informative=10,
    n_redundant=0,
    n_clusters_per_class=4,
    class_sep=1.0,
    flip_y=0.02,
    random_state=0,
)
x_test, y_test = x[32_000:], y[32_000:]

with threadpool_limits(limits=1):
    print(
        "1. Time against n: 20 features, 2 classes, 10,000 test points; seconds, best of 3"
    )
    print(
        "       n   RBF SVM: fit  predict    SVs     acc   linear: fit     acc   Nystroem 1000: fit  predict     acc"
    )
    for n in (1000, 2000, 4000, 8000, 16000, 32000):
        xt, yt = x[:n], y[:n]
        t_fit, svc = best_of(partial(exact, xt, yt))
        t_pred, pred = best_of(partial(svc.predict, x_test))
        t_lin, lin = best_of(partial(linear, xt, yt))
        t_ny, ny = best_of(partial(approx, "nystroem", 1000, xt, yt))
        t_nyp, ny_pred = best_of(partial(ny.predict, x_test))
        print(
            f"   {n:6d}   {t_fit:11.3f}  {t_pred:7.3f}  {svc[-1].n_support_.sum():5d}"
            f"  {(pred == y_test).mean():.4f}   {t_lin:11.4f}  {lin.score(x_test, y_test):.4f}"
            f"   {t_ny:18.3f}  {t_nyp:7.3f}  {(ny_pred == y_test).mean():.4f}"
        )

    print(
        "\n2. Approximate kernel features against their number, n = 16,000; seconds, best of 3"
    )
    print("   components   Nystroem: fit      acc   random Fourier: fit      acc")
    xt, yt = x[:16_000], y[:16_000]
    for m in (100, 200, 400, 800, 1600):
        t_ny, ny = best_of(partial(approx, "nystroem", m, xt, yt))
        t_rf, rf = best_of(partial(approx, "rff", m, xt, yt))
        print(
            f"   {m:10d}   {t_ny:13.3f}   {ny.score(x_test, y_test):.4f}"
            f"   {t_rf:19.3f}   {rf.score(x_test, y_test):.4f}"
        )
