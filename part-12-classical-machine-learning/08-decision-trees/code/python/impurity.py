"""Impurity measures: their shapes, why the misclassification rate is a poor splitting
criterion, and how often Gini and entropy choose different splits on real data."""

import numpy as np
from numpy.typing import NDArray
from sklearn.datasets import load_breast_cancer, load_digits, load_wine
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.tree import DecisionTreeClassifier


def gini(c: NDArray) -> NDArray:
    p = c / c.sum(-1, keepdims=True)
    return 1 - (p**2).sum(-1)


def entropy(c: NDArray) -> NDArray:
    p = c / c.sum(-1, keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        return 0.0 - np.where(p > 0, p * np.log2(p), 0.0).sum(-1)


def misclassification(c: NDArray) -> NDArray:
    return 1 - c.max(-1) / c.sum(-1)


print("1. Two classes, a share p of class 1")
p = np.linspace(0, 1, 101)
counts = np.column_stack([1 - p, p])
table = np.column_stack(
    [p, gini(counts), entropy(counts), entropy(counts) / 2, misclassification(counts)]
)
np.savetxt(
    "impurity.csv",
    table,
    delimiter=",",
    header="p,gini,entropy,entropy_half,misclassification",
    comments="",
    fmt="%.6g",
)
print("      p    Gini 2p(1-p)   entropy (bits)   entropy / 2   misclassification")
for row in table[::10]:
    print(
        f"   {row[0]:4.1f}   {row[1]:12.4f}   {row[2]:14.4f}   {row[3]:11.4f}   {row[4]:17.4f}"
    )

print("\n2. Why not the misclassification rate? 400 + 400 points, two candidate splits")
parent = np.array([400.0, 400.0])
for name, children in (
    ("A: (300, 100) | (100, 300)", np.array([[300.0, 100.0], [100.0, 300.0]])),
    ("B: (200, 400) | (200, 0)  ", np.array([[200.0, 400.0], [200.0, 0.0]])),
):
    w = children.sum(1) / parent.sum()
    print(f"   {name}", end="")
    for f in (misclassification, gini, entropy):
        print(f"   {f.__name__} {(w * f(children)).sum():.4f}", end="")
    print()
print(
    f"   parent: misclassification {misclassification(parent):.4f}, Gini {gini(parent):.4f},"
    f" entropy {entropy(parent):.4f}"
)


def best_split(x: NDArray, y: NDArray, crit: str) -> tuple[int, float, float]:
    """(feature, threshold, weighted child impurity) of the best split of one node."""
    f = gini if crit == "gini" else entropy
    onehot = (y[:, None] == np.unique(y)[None, :]).astype(float)
    best = (-1, 0.0, np.inf)
    for j in range(x.shape[1]):
        order = np.argsort(x[:, j], kind="stable")
        xs, left = x[order, j], np.cumsum(onehot[order], 0)[:-1]
        right = onehot.sum(0) - left
        nl = left.sum(1)
        cost = (nl * f(left) + (len(y) - nl) * f(right)) / len(y)
        ok = np.flatnonzero(xs[1:] > xs[:-1])
        if len(ok) and cost[ok].min() < best[2]:
            k = ok[np.argmin(cost[ok])]
            best = (j, float(xs[k] + xs[k + 1]) / 2, float(cost[k]))
    return best


print(
    "\n3. Gini against entropy: the best split of every internal node of a fully grown tree"
)
print(
    "   data            internal nodes   same partition   nodes with >= 50 points   same partition"
)
for name, loader in (
    ("breast cancer", load_breast_cancer),
    ("wine", load_wine),
    ("digits", load_digits),
):
    x, y = loader(return_X_y=True)
    tree = DecisionTreeClassifier(random_state=0).fit(x, y)
    members = tree.decision_path(x).tocsc()
    n_nodes, same, big, same_big = 0, 0, 0, 0
    for node in range(tree.tree_.node_count):
        if tree.tree_.children_left[node] == -1:
            continue
        rows = members[:, node].nonzero()[0]
        xg, yg = x[rows], y[rows]
        a, b = best_split(xg, yg, "gini"), best_split(xg, yg, "entropy")
        agree = bool(
            np.array_equal(xg[:, a[0]] <= a[1], xg[:, b[0]] <= b[1])
            or np.array_equal(xg[:, a[0]] <= a[1], xg[:, b[0]] > b[1])
        )
        n_nodes += 1
        same += agree
        if len(rows) >= 50:
            big += 1
            same_big += agree
    print(
        f"   {name:13}  {n_nodes:14d}   {same:6d} ({same / n_nodes:.2f})"
        f"   {big:23d}   {same_big:6d} ({same_big / big:.2f})"
    )

print("\n4. Does it matter? 10-fold cross-validated accuracy of fully grown trees")
print("   data            Gini     entropy")
for name, loader in (
    ("breast cancer", load_breast_cancer),
    ("wine", load_wine),
    ("digits", load_digits),
):
    x, y = loader(return_X_y=True)
    cv = StratifiedKFold(10, shuffle=True, random_state=0)
    res = [
        cross_val_score(
            DecisionTreeClassifier(criterion=c, random_state=0), x, y, cv=cv
        )
        for c in ("gini", "entropy")
    ]
    print(
        f"   {name:13}  {res[0].mean():.4f}   {res[1].mean():.4f}"
        f"   (fold-by-fold difference: sd {np.std(res[0] - res[1]):.4f})"
    )
