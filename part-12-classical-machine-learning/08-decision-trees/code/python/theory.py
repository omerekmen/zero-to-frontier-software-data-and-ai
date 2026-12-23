"""The theory of trees in numbers: bias and variance against depth, consistency when the
leaves grow with n, the cost of axis-aligned splits, and the myopia of greedy growth."""

import numpy as np
from numpy.typing import NDArray
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

rng = np.random.default_rng(0)


def f(x: NDArray) -> NDArray:
    return np.sin(2 * np.pi * x[:, 0]) + x[:, 1] ** 2


print("1. Bias and variance against depth: y = sin(2 pi x1) + x2^2 + noise (sd 0.5)")
print("   200 training sets of 300 points; error measured on 2,000 fixed test points")
x_test = rng.uniform(0, 1, (2000, 2))
f_test = f(x_test)
depths: list[int | None] = [1, 2, 3, 4, 5, 6, 8, 10, 12, None]
preds = {d: np.empty((200, len(x_test))) for d in depths}
for b in range(200):
    xb = rng.uniform(0, 1, (300, 2))
    yb = f(xb) + rng.normal(0, 0.5, 300)
    for d in depths:
        preds[d][b] = (
            DecisionTreeRegressor(max_depth=d, random_state=0)
            .fit(xb, yb)
            .predict(x_test)
        )
rows = []
print("   depth   bias^2   variance   noise   expected test MSE")
for d in depths:
    p = preds[d]
    bias2 = ((p.mean(0) - f_test) ** 2).mean()
    var = p.var(0).mean()
    rows.append((d if d is not None else 20, bias2, var, bias2 + var + 0.25))
    print(
        f"   {d!s:>5}   {bias2:6.4f}   {var:8.4f}   {0.25:5.2f}   {bias2 + var + 0.25:.4f}"
    )
np.savetxt(
    "bias_variance.csv",
    np.array(rows),
    delimiter=",",
    header="depth,bias2,variance,total",
    comments="",
    fmt="%.6g",
)
print("   (depth 20 in bias_variance.csv stands for the fully grown tree)")

print(
    "\n2. Consistency: P(y = 1 | x) = 1 / (1 + exp(-4 (x1 + x2 - 1))), Bayes error known"
)


def p1(x: NDArray) -> NDArray:
    return 1 / (1 + np.exp(-4 * (x[:, 0] + x[:, 1] - 1)))


x_big = rng.uniform(0, 1, (200_000, 2))
bayes = np.minimum(p1(x_big), 1 - p1(x_big)).mean()
x_ev = rng.uniform(0, 1, (50_000, 2))
y_ev = (rng.random(50_000) < p1(x_ev)).astype(int)
print(
    f"   Bayes error {bayes:.4f}; test error on 50,000 points, mean of 5 training sets"
)
print("         n   fully grown   leaves of >= sqrt(n) points   leaves (sqrt rule)")
for n in (100, 1000, 10_000, 100_000):
    e_full, e_sqrt, n_leaves = [], [], []
    for _ in range(5):
        xn = rng.uniform(0, 1, (n, 2))
        yn = (rng.random(n) < p1(xn)).astype(int)
        full = DecisionTreeClassifier(random_state=0).fit(xn, yn)
        k = int(np.ceil(np.sqrt(n)))
        grown = DecisionTreeClassifier(min_samples_leaf=k, random_state=0).fit(xn, yn)
        e_full.append(1 - full.score(x_ev, y_ev))
        e_sqrt.append(1 - grown.score(x_ev, y_ev))
        n_leaves.append(grown.get_n_leaves())
    print(
        f"   {n:7d}   {np.mean(e_full):11.4f}   {np.mean(e_sqrt):27.4f}"
        f"   {np.mean(n_leaves):18.1f}"
    )

print(
    "\n3. Axis-aligned splits against a diagonal boundary: y = 1 when x2 > x1, no noise"
)
print("         n   leaves   test error   leaves on the rotated feature x2 - x1")
x_ev2 = rng.uniform(0, 1, (50_000, 2))
y_ev2 = (x_ev2[:, 1] > x_ev2[:, 0]).astype(int)
for n in (100, 1000, 10_000, 100_000):
    xn = rng.uniform(0, 1, (n, 2))
    yn = (xn[:, 1] > xn[:, 0]).astype(int)
    tree = DecisionTreeClassifier(random_state=0).fit(xn, yn)
    rot = DecisionTreeClassifier(random_state=0).fit((xn[:, 1] - xn[:, 0])[:, None], yn)
    print(
        f"   {n:7d}   {tree.get_n_leaves():6d}   {1 - tree.score(x_ev2, y_ev2):10.4f}"
        f"   {rot.get_n_leaves():d}"
    )

print(
    "\n4. Greedy is myopic: XOR of x1 and x2 plus 8 noise features, 400 points, depth 2"
)


def best_child_cost(x: NDArray, y: NDArray) -> float:
    """Smallest weighted Gini (times n) over all single splits of one node."""
    n = len(y)
    if n < 2 or y.min() == y.max():
        return 0.0
    best = float(n * (1 - y.mean() ** 2 - (1 - y.mean()) ** 2))
    for j in range(x.shape[1]):
        order = np.argsort(x[:, j], kind="stable")
        xs, ys = x[order, j], y[order]
        pos = np.cumsum(ys)[:-1]
        nl = np.arange(1, n)
        nr = n - nl
        pl, pr = pos / nl, (ys.sum() - pos) / nr
        cost = nl * 2 * pl * (1 - pl) + nr * 2 * pr * (1 - pr)
        ok = xs[1:] > xs[:-1]
        if ok.any():
            best = min(best, float(cost[ok].min()))
    return best


for trial in range(5):
    xx = rng.uniform(0, 1, (400, 10))
    yx = ((xx[:, 0] > 0.5) ^ (xx[:, 1] > 0.5)).astype(int)
    flip = rng.random(400) < 0.05
    yx[flip] = 1 - yx[flip]
    greedy = DecisionTreeClassifier(max_depth=2, random_state=0).fit(xx, yx)
    best = (np.inf, -1, 0.0)
    for j in range(10):  # exhaustive over root splits at 19 quantiles, best children
        for t in np.quantile(xx[:, j], np.linspace(0.05, 0.95, 19)):
            go = xx[:, j] <= t
            c = best_child_cost(xx[go], yx[go]) + best_child_cost(xx[~go], yx[~go])
            if c < best[0]:
                best = (c, j, float(t))
    tg = greedy.tree_
    leaf = tg.children_left == -1
    greedy_gini = (tg.impurity[leaf] * tg.n_node_samples[leaf]).sum() / 400
    print(
        f"   trial {trial}: greedy root x{tg.feature[0] + 1}, leaf Gini {greedy_gini:.4f},"
        f" training accuracy {greedy.score(xx, yx):.4f};"
        f" searched root x{best[1] + 1}, leaf Gini {best[0] / 400:.4f}"
    )
