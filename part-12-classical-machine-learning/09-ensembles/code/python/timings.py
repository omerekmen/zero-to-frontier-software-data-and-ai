"""Tree ensembles as the data grow, on one thread: 100 trees fitted to 10,000 to 1,000,000
rows with 20 features, scoring in one batch and one row at a time, and boosting until the
validation loss stops falling.

Run it as `python timings.py`, and as `python3.14 timings.py catboost` for CatBoost, which has
no wheels for Python 3.15 yet.
"""

import sys
import time
from collections.abc import Callable
from functools import partial
from typing import Any

import numpy as np
from sklearn.datasets import make_classification
from threadpoolctl import threadpool_limits

SIZES = (10_000, 30_000, 100_000, 300_000, 1_000_000)


def best_of(f: Callable[[], Any]) -> tuple[float, Any]:
    """The fastest of three calls in seconds, or of as many as start within 20 seconds, and
    the last call's result."""
    times: list[float] = []
    out = None
    while len(times) < 3 and sum(times) < 20:
        start = time.perf_counter()
        out = f()
        times.append(time.perf_counter() - start)
    return min(times), out


def make(name: str) -> Any:
    """An unfitted model with 100 trees, the library's own tree size and, for boosting, a
    learning rate of 0.1."""
    if name == "scikit-learn histogram":
        from sklearn.ensemble import HistGradientBoostingClassifier

        return HistGradientBoostingClassifier(early_stopping=False, random_state=0)
    if name == "XGBoost":
        import xgboost

        return xgboost.XGBClassifier(n_estimators=100, learning_rate=0.1, n_jobs=1)
    if name == "LightGBM":
        import lightgbm

        return lightgbm.LGBMClassifier(n_estimators=100, n_jobs=1, verbose=-1)
    if name == "random forest":
        from sklearn.ensemble import RandomForestClassifier

        return RandomForestClassifier(100, n_jobs=1, random_state=0)
    from catboost import CatBoostClassifier

    return CatBoostClassifier(
        iterations=100,
        learning_rate=0.1,
        thread_count=1,
        random_seed=0,
        verbose=False,
        allow_writing_files=False,
    )


names = ["scikit-learn histogram", "XGBoost", "LightGBM", "random forest"]
if sys.argv[1:] == ["catboost"]:
    names = ["CatBoost"]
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
seconds: dict[tuple[str, int], float] = {}
accuracy: dict[tuple[str, int], float] = {}
scoring: dict[str, tuple[float, float]] = {}
with threadpool_limits(limits=1):
    for name in names:
        for n in SIZES:
            if name == "random forest" and n > 100_000:
                continue
            model = make(name)
            seconds[name, n], _ = best_of(partial(model.fit, x[:n], y[:n]))
            batch, p = best_of(partial(model.predict_proba, x_test))
            accuracy[name, n] = float(np.mean((p[:, 1] > 0.5) == y_test))
            if n == 100_000:
                single = []
                for i in range(1000):
                    start = time.perf_counter()
                    model.predict_proba(x_test[i : i + 1])
                    single.append(time.perf_counter() - start)
                scoring[name] = batch, 1e6 * float(np.median(single))

header = " " * 26 + "".join(f"{n:>11,}" for n in SIZES)
for title, cells, digits in (
    ("1. Fitting 100 trees, one thread; seconds, best of 3", seconds, 3),
    ("\n2. Accuracy on 100,000 test rows", accuracy, 4),
):
    print(title)
    print(header)
    for name in names:
        row = [f"{cells[name, n]:11.{digits}f}" for n in SIZES if (name, n) in cells]
        print(f"   {name:23s}" + "".join(row))
print("\n3. Scoring with the models of 100,000 rows")
print(" " * 26 + "   100,000 rows, s   one row, microseconds (median of 1,000)")
for name in names:
    print(f"   {name:23s}   {scoring[name][0]:15.3f}   {scoring[name][1]:21.0f}")

if "LightGBM" in names:
    import lightgbm

    print("\n4. LightGBM until 50 rounds bring no gain on the last fifth of the rows")
    print("        rows   leaves   trees   seconds   accuracy")
    for n in (10_000, 100_000):
        cut = 4 * n // 5
        for leaves in (31, 127):
            model = lightgbm.LGBMClassifier(
                n_estimators=10_000, num_leaves=leaves, n_jobs=1, verbose=-1
            )
            stop = lightgbm.early_stopping(50, verbose=False)
            start = time.perf_counter()
            model.fit(
                x[:cut], y[:cut], eval_X=x[cut:n], eval_y=y[cut:n], callbacks=[stop]
            )
            took = time.perf_counter() - start
            print(
                f"   {n:9,}   {leaves:6d}   {model.best_iteration_:5d}   {took:7.2f}"
                f"   {model.score(x_test, y_test):.4f}"
            )
