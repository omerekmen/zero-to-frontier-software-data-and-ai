"""The theory of ensembles in numbers: the variance of an average of trees, the out-of-bag
error, a bound on a forest's error, the contraction of L2 boosting, bias and variance against
the number of boosting rounds, and boosting under label noise."""

import csv

import numpy as np
from sklearn.datasets import load_digits, make_friedman1
from sklearn.ensemble import (
    AdaBoostClassifier,
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.model_selection import train_test_split

rng = np.random.default_rng(0)
x_test, f_test = make_friedman1(1000, n_features=10, noise=0.0, random_state=10_000)


def training_set(seed: int, n: int = 200) -> tuple[np.ndarray, np.ndarray]:
    """Friedman's function of five of ten uniform features, plus noise of variance 1."""
    return make_friedman1(n, n_features=10, noise=1.0, random_state=seed)


print(
    "1. The variance of an average: 200 training sets of 200 points, 50 trees on each"
)
print("   features   one tree               floor     mean of 10 trees    50 trees")
print("   per split    bias^2  variance   rho   rho*var   formula  measured     MSE")
sets, trees = 200, 50
rows: list[tuple[int, int, float, float]] = []
for m in (10, 5, 3, 1):
    p = np.empty((sets, trees, len(x_test)))
    for s in range(sets):
        x, y = training_set(s)
        forest = RandomForestRegressor(trees, max_features=m, random_state=s).fit(x, y)
        p[s] = [tree.predict(x_test) for tree in forest.estimators_]
    within = p.var(axis=1, ddof=1).mean(axis=0)  # (1 - rho) * variance
    between = p.mean(axis=1).var(axis=0, ddof=1) - within / trees  # rho * variance
    bias = float(np.mean((p.mean(axis=(0, 1)) - f_test) ** 2))
    floor, spread = float(between.mean()), float(within.mean())
    measured = {
        b: float(p[:, :b].mean(axis=1).var(axis=0, ddof=1).mean())
        for b in (1, 2, 5, 10, 20, 50)
    }
    error = float(np.mean((p.mean(axis=1) - f_test) ** 2))
    print(
        f"   {m:9d}   {bias:7.3f}  {floor + spread:8.3f}  {floor / (floor + spread):4.2f}"
        f"  {floor:8.3f}  {floor + spread / 10:8.3f}  {measured[10]:8.3f}  {error:6.3f}"
    )
    rows += [(m, b, floor + spread / b, value) for b, value in measured.items()]
with open("variance.csv", "w", newline="") as out:
    writer = csv.writer(out)
    writer.writerow(["features", "trees", "formula", "measured"])
    writer.writerows((m, b, f"{f:.4f}", f"{v:.4f}") for m, b, f, v in rows)

print(
    "\n2. Out-of-bag against test error: MSE, 100 training sets of 200 points, noise 1"
)
print("   trees   out of bag    test")
x_many, f_many = make_friedman1(20_000, n_features=10, noise=0.0, random_state=20_000)
for b in (50, 200, 800):
    oob, test = [], []
    for s in range(100):
        x, y = training_set(s)
        fixed = {"max_features": 3, "oob_score": True, "random_state": s}
        forest = RandomForestRegressor(b, **fixed).fit(x, y)
        oob.append(np.mean((forest.oob_prediction_ - y) ** 2))
        fresh = slice(200 * s, 200 * (s + 1))
        test.append(np.mean((forest.predict(x_many[fresh]) - f_many[fresh]) ** 2) + 1)
    print(f"   {b:5d}   {np.mean(oob):10.3f}  {np.mean(test):6.3f}")

print("\n3. Chebyshev's bound on a forest's error, digits, 500 trees")
x, y = load_digits(return_X_y=True)
xt, xv, yt, yv = train_test_split(x, y, test_size=0.5, random_state=0, stratify=y)
print("   features per split   strength   variance of margin    bound   test error")
for m in (1, 8, 64):
    forest = RandomForestClassifier(500, max_features=m, random_state=0).fit(xt, yt)
    votes = np.zeros((len(xv), 10))
    for tree in forest.estimators_:
        votes[np.arange(len(xv)), tree.predict(xv).astype(int)] += 1 / 500
    right = votes[np.arange(len(xv)), yv].copy()
    votes[np.arange(len(xv)), yv] = -1
    margin = right - votes.max(axis=1)
    strength, spread = margin.mean(), margin.var()
    print(
        f"   {m:18d}   {strength:8.3f}   {spread:18.4f}   {spread / strength**2:6.3f}"
        f"   {np.mean(margin <= 0):10.3f}"
    )

print("\n4. L2 boosting shrinks the residual by 1 - v(2 - v)cos^2 per tree (v = 0.1)")
x, y = training_set(0)
v, residual = 0.1, y - y.mean()
print(
    "   tree   cos^2(tree, residual)   predicted ratio   measured ratio   training MSE"
)
for t in range(1, 101):
    weak = GradientBoostingRegressor(n_estimators=1, learning_rate=1.0, max_depth=3)
    step = weak.fit(x, residual).predict(x)
    cos2 = float((step @ residual) ** 2 / (step @ step) / (residual @ residual))
    new = residual - v * step
    ratio = float((new @ new) / (residual @ residual))
    residual = new
    if t in (1, 2, 10, 100):
        print(
            f"   {t:4d}   {cos2:21.4f}   {1 - v * (2 - v) * cos2:15.6f}   {ratio:14.6f}"
            f"   {float(np.mean(residual**2)):12.3f}"
        )

print("\n5. Boosting against rounds: 100 training sets of 200 points, depth-3 trees")
marks = (1, 3, 10, 30, 100, 300, 1000)
print("                     trees " + "".join(f"{m:>8,}" for m in marks))
for rate in (1.0, 0.1):
    staged = np.empty((100, len(marks), len(x_test)))
    for s in range(100):
        x, y = training_set(s)
        model = GradientBoostingRegressor(
            n_estimators=1000, learning_rate=rate, max_depth=3, random_state=0
        ).fit(x, y)
        for t, f in enumerate(model.staged_predict(x_test), 1):
            if t in marks:
                staged[s, marks.index(t)] = f
    bias2 = np.mean((staged.mean(axis=0) - f_test) ** 2, axis=1)
    variance = staged.var(axis=0, ddof=1).mean(axis=1)
    for name, values in (
        ("bias^2", bias2),
        ("variance", variance),
        ("sum", bias2 + variance),
    ):
        cells = "".join(f"{value:8.3f}" for value in values)
        print(f"   rate {rate:3.1f}, {name:9s}     {cells}")


def long_servedio(n: int, noise: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """21 features of +1 or -1. A quarter of the examples have every feature equal to the
    label; a quarter have 11 equal and 10 opposite; half have 5 of the first 11 and 6 of the
    last 10 equal. The plain majority of the 21 features is always right."""
    y = rng.choice([-1, 1], n)
    agree = np.ones((n, 21))
    kind = rng.random(n)
    agree[(kind >= 0.25) & (kind < 0.5), 11:] = -1
    hard = np.flatnonzero(kind >= 0.5)
    first = rng.random((len(hard), 11)).argsort(axis=1) < 5
    last = rng.random((len(hard), 10)).argsort(axis=1) < 6
    agree[hard] = np.where(np.hstack([first, last]), 1, -1)
    flipped = np.where(rng.random(n) < noise, -y, y)
    return agree * y[:, None], y, flipped


print("\n6. Label noise on Long and Servedio's data: error on clean test labels, %")
print(
    "   labels    majority   AdaBoost,   logistic boosting,   logistic boosting,   random"
)
print(
    "   flipped    of 21      stumps          stumps               depth 6         forest"
)
for noise in (0.0, 0.05, 0.1, 0.2):
    x, _, y = long_servedio(4000, noise)
    xv, yv, _ = long_servedio(20_000, 0.0)
    fixed = {"n_estimators": 200, "random_state": 0}
    models = (
        AdaBoostClassifier(**fixed),
        GradientBoostingClassifier(max_depth=1, learning_rate=1.0, **fixed),
        GradientBoostingClassifier(max_depth=6, **fixed),
        RandomForestClassifier(**fixed),
    )
    errors = [100 * float(np.mean(np.sign(xv.sum(axis=1)) != yv))]
    errors += [
        100 * float(np.mean(model.fit(x, y).predict(xv) != yv)) for model in models
    ]
    print(
        f"   {noise:6.0%}   {errors[0]:8.1f}   {errors[1]:9.1f}   {errors[2]:18.1f}"
        f"   {errors[3]:18.1f}   {errors[4]:6.1f}"
    )
