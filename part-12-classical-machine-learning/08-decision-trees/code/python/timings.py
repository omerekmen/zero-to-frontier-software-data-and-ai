"""Tree learners at scale, on one thread: exact split search on sorted values against
histograms of binned values, as n grows."""

import time
from collections.abc import Callable
from functools import partial
from typing import Any

from sklearn.datasets import make_classification
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_limits


def best_of(f: Callable[[], Any], repeat: int = 3) -> tuple[float, Any]:
    """Fastest of `repeat` calls in seconds, and the last call's result."""
    times, out = [], None
    for _ in range(repeat):
        t0 = time.perf_counter()
        out = f()
        times.append(time.perf_counter() - t0)
    return min(times), out


def exact(depth: int | None, x: Any, y: Any) -> DecisionTreeClassifier:
    return DecisionTreeClassifier(max_depth=depth, random_state=0).fit(x, y)


def histogram(depth: int, x: Any, y: Any) -> HistGradientBoostingClassifier:
    """One histogram tree: a single boosting iteration with learning rate 1."""
    return HistGradientBoostingClassifier(
        max_iter=1,
        learning_rate=1.0,
        max_depth=depth,
        max_leaf_nodes=None,
        min_samples_leaf=1,
        early_stopping=False,
        random_state=0,
    ).fit(x, y)


x, y = make_classification(
    n_samples=1_100_000,
    n_features=20,
    n_informative=10,
    n_redundant=0,
    n_clusters_per_class=4,
    flip_y=0.05,
    random_state=0,
)
x = x.astype("float32")
x_test, y_test = x[1_000_000:], y[1_000_000:]

with threadpool_limits(limits=1):
    print(
        "1. Depth-10 trees: 20 features, 2 classes, 100,000 test points; seconds, best of 3"
    )
    print(
        "         n   exact: fit  predict  leaves     acc   histogram: fit  predict  leaves     acc"
    )
    for n in (10_000, 30_000, 100_000, 300_000, 1_000_000):
        xt, yt = x[:n], y[:n]
        t_ex, ex = best_of(partial(exact, 10, xt, yt))
        t_exp, p_ex = best_of(partial(ex.predict, x_test))
        t_hi, hi = best_of(partial(histogram, 10, xt, yt))
        t_hip, p_hi = best_of(partial(hi.predict, x_test))
        leaves_hi = hi._predictors[0][0].get_n_leaf_nodes()  # private: the one tree
        print(
            f"   {n:7d}   {t_ex:10.3f}  {t_exp:7.3f}  {ex.get_n_leaves():6d}"
            f"  {(p_ex == y_test).mean():.4f}   {t_hi:14.3f}  {t_hip:7.3f}  {leaves_hi:6d}"
            f"  {(p_hi == y_test).mean():.4f}"
        )

    print("\n2. Fully grown exact trees; seconds, best of 3")
    print("         n        fit   predict   leaves    depth     acc")
    for n in (10_000, 30_000, 100_000, 300_000):
        xt, yt = x[:n], y[:n]
        t_ex, ex = best_of(partial(exact, None, xt, yt))
        t_exp, p_ex = best_of(partial(ex.predict, x_test))
        print(
            f"   {n:7d}   {t_ex:8.3f}   {t_exp:7.3f}   {ex.get_n_leaves():6d}"
            f"   {ex.get_depth():6d}  {(p_ex == y_test).mean():.4f}"
        )
