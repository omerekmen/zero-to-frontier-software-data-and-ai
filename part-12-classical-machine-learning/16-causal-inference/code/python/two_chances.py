"""Doubly robust: what happens if one of the two models is wrong, or both? And why the models
must not have seen the rows that they judge. The true effect is 1."""

import numpy as np
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
)
from sklearn.linear_model import LinearRegression, LogisticRegression

import adjust

type Array = np.ndarray


def world(rng: np.random.Generator, n: int = 1000) -> tuple[Array, Array, Array]:
    """Treatment and outcome both depend on a hill in the first column."""
    x = rng.uniform(-2, 2, size=(n, 4))
    hill = np.cos(1.5 * x[:, 0])
    treated = rng.random(n) < 1 / (1 + np.exp(-(hill + 0.5 * x[:, 1])))
    return x, treated, treated + 2 * hill + x[:, 1] + rng.normal(size=n)


def with_hill(x: Array) -> Array:
    return np.column_stack([x, np.cos(1.5 * x[:, 0])])


rng = np.random.default_rng(0)
line, chance = LinearRegression(), LogisticRegression(alpha=0)
sums: dict[str, list[tuple[float, float, float]]] = {}
for _ in range(500):
    x, treated, y = world(rng)
    right = adjust.learn(with_hill(x), treated, y, line, chance)
    wrong = adjust.learn(x, treated, y, line, chance)
    for name, (yes, no, share) in {
        "both right": right,
        "outcome wrong": (*wrong[:2], right[2]),
        "chance wrong": (*right[:2], wrong[2]),
        "both wrong": wrong,
    }.items():
        found = (
            adjust.standardized(yes, no),
            adjust.weighted(y, treated, share),
            adjust.doubly_robust(y, treated, yes, no, share).value,
        )
        sums.setdefault(name, []).append(found)
print("mean estimate      predict only   weigh only   doubly robust")
for name, values in sums.items():
    print(f"  {name:16}" + "".join(f"{v:13.2f}" for v in np.mean(values, axis=0)))

settings = {"max_leaf_nodes": 8, "early_stopping": False, "random_state": 0}
trees = HistGradientBoostingRegressor(max_iter=60, **settings)
leaves = HistGradientBoostingClassifier(max_iter=30, **settings)
kept: dict[str, list[adjust.Effect]] = {
    "have seen the rows": [],
    "have not seen them": [],
}
alone = []
for _ in range(300):
    x, treated, y = world(rng)
    yes = trees.fit(x[treated], y[treated]).predict(x)
    no = trees.fit(x[~treated], y[~treated]).predict(x)
    share = leaves.fit(x, treated).predict_proba(x)[:, 1]
    kept["have seen the rows"].append(adjust.doubly_robust(y, treated, yes, no, share))
    yes, no, share = adjust.learn(x, treated, y, trees, leaves)
    kept["have not seen them"].append(adjust.doubly_robust(y, treated, yes, no, share))
    alone.append(adjust.standardized(yes, no))
print(
    "\nboosted trees that      mean   claimed error   true error   95% intervals that hold 1"
)
for name, effects in kept.items():
    v, e = (np.array([getattr(f, k) for f in effects]) for k in ("value", "error"))
    print(f"  {name:20}{v.mean():6.2f}{e.mean():16.3f}{v.std():13.3f}", end="")
    print(f"{np.mean(np.abs(v - 1) < 1.96 * e):28.0%}")
print(f"  predictions alone   {np.mean(alone):6.2f}{'none':>16}{np.std(alone):13.3f}")
