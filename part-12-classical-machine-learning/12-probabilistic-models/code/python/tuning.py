"""Choosing the next experiment with a Gaussian process (Bayesian optimization): six
settings of a boosting model. All 1,200 candidates are tried once and stored in
tuning_pool.csv, so that searches can be repeated many times. Writes tuning.csv."""

import csv
from pathlib import Path

import numpy as np
from joblib import Parallel, delayed
from scipy.stats import norm
from xgboost import XGBRegressor

from data import Array, concrete
from gp import fit

POOL = Path(__file__).parent / "tuning_pool.csv"
FIRST, LAST = 8, 60  # random trials at the start, trials in total


def error(u: Array, x: Array, y: Array, fold: Array) -> float:
    """The cross-validated error for one candidate, a point in the unit cube."""
    model = XGBRegressor(
        n_estimators=300,
        n_jobs=1,
        learning_rate=10 ** (-2.5 + 2.2 * u[0]),
        max_depth=int(2 + 9 * u[1]),
        min_child_weight=10 ** (2 * u[2]),
        subsample=0.4 + 0.6 * u[3],
        colsample_bytree=0.4 + 0.6 * u[4],
        reg_lambda=10 ** (-2 + 4 * u[5]),
    )
    lost = [
        (model.fit(x[fold != k], y[fold != k]).predict(x[fold == k]) - y[fold == k])
        ** 2
        for k in range(3)
    ]
    return float(np.sqrt(np.concatenate(lost).mean()))


def pool() -> tuple[Array, Array]:
    """The candidates and their errors; computed once, in about four minutes."""
    if not POOL.exists():
        x, y, _ = concrete()
        fold = np.random.default_rng(1).permutation(len(y)) % 3
        candidates = np.random.default_rng(0).random((1_200, 6))
        errors = Parallel(2)(delayed(error)(u, x, y, fold) for u in candidates)
        np.savetxt(POOL, np.column_stack([candidates, errors]), "%.6f", ",")
    table = np.loadtxt(POOL, delimiter=",")
    return table[:, :-1], table[:, -1]


def search(x: Array, errors: Array, seed: int) -> Array:
    """The best error so far: after the first trials, always try the candidate with the
    largest expected improvement."""
    tried = list(np.random.default_rng(seed).permutation(len(x))[:FIRST])
    y = np.log(errors)
    while len(tried) < LAST:
        level, unit = y[tried].mean(), y[tried].std()
        model = fit(x[tried], (y[tried] - level) / unit)
        rest = np.setdiff1d(np.arange(len(x)), tried)
        mean, sd = model.predict(x[rest])
        gain = (y[tried].min() - level) / unit - mean
        expected = gain * norm.cdf(gain / sd) + sd * norm.pdf(gain / sd)
        tried.append(rest[expected.argmax()])
    return np.minimum.accumulate(errors[tried])


if __name__ == "__main__":
    x, errors = pool()
    print(f"{len(x):,} candidates: best error {errors.min():.3f} MPa, ", end="")
    print(f"median {np.median(errors):.3f}")
    guided = np.array(Parallel(2)(delayed(search)(x, errors, s) for s in range(50)))
    rng = np.random.default_rng(0)
    random = np.minimum.accumulate(
        errors[np.array([rng.permutation(len(x)) for _ in range(2_000)])], axis=1
    )
    print("Best error after so many trials, median of the searches")
    print("trials  at random   guided   random trials with the same median")
    middle = np.median(random, 0)
    for n in (8, 15, 20, 30, 40, 60):
        best = np.median(guided[:, n - 1])
        needed = int(np.argmax(middle <= best)) + 1
        print(f"{n:6d} {middle[n - 1]:10.3f} {best:8.3f} {needed:9d}")
    with open("tuning.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["trials", "search", "low", "median", "high"])
        for name, runs in (("at random", random), ("guided", guided)):
            for n in range(1, LAST + 1):
                values = np.quantile(runs[:, n - 1], [0.25, 0.5, 0.75])
                writer.writerow([n, name, *(f"{v:.4f}" for v in values)])
