"""The chapter's worked example: fourteen students split by hand with exact fractions, the
same tree from scikit-learn, cost-complexity pruning of it, and a regression split."""

from fractions import Fraction as F
from itertools import pairwise

import numpy as np
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor, export_text

# hours studied, hours slept, passed (1) or not (0)
data = [
    (1, 6, 0), (2, 8, 0), (2, 4, 0), (3, 7, 0), (4, 5, 0), (4, 9, 1),
    (5, 8, 1), (6, 4, 0), (6, 7, 1), (7, 6, 1), (8, 5, 0), (9, 8, 1),
    (9, 5, 1), (1, 9, 0),
]  # fmt: skip
names = ["studied", "slept"]


def gini(rows: list[tuple[int, int, int]]) -> F:
    if not rows:
        return F(0)
    p = F(sum(r[2] for r in rows), len(rows))
    return 1 - p**2 - (1 - p) ** 2


def best_splits(rows: list[tuple[int, int, int]]) -> list[tuple[F, str, F, int, int]]:
    """Every split 'feature <= midpoint' with its weighted child impurity."""
    out = []
    for j, name in enumerate(names):
        values = sorted({r[j] for r in rows})
        for lo, hi in pairwise(values):
            t = F(lo + hi, 2)
            left = [r for r in rows if r[j] <= t]
            right = [r for r in rows if r[j] > t]
            w = F(len(left), len(rows)) * gini(left) + F(len(right), len(rows)) * gini(
                right
            )
            out.append((w, name, t, len(left), len(right)))
    return sorted(out, key=lambda s: (s[0], s[1], s[2]))


n, n_pos = len(data), sum(r[2] for r in data)
print(f"1. The root: {n} students, {n_pos} passed")
root = gini(data)
print(
    f"   Gini impurity 1 - ({n_pos}/{n})^2 - ({n - n_pos}/{n})^2 = {root} = {float(root):.4f}"
)
splits = best_splits(data)
print("   the five best of the", len(splits), "candidate splits:")
print("   split              left  right   weighted Gini   decrease")
for w, name, t, nl, nr in splits[:5]:
    print(
        f"   {name} <= {float(t):<5}    {nl:4d}  {nr:5d}   {w!s:>7} = {float(w):.4f}"
        f"   {float(root - w):.4f}"
    )

print("\n2. Growing on: the best split of every impure node, depth first")


def grow(rows: list[tuple[int, int, int]], depth: int, path: str) -> None:
    pos = sum(r[2] for r in rows)
    g = gini(rows)
    if g == 0:
        print(f"   {path or 'root'}: {len(rows)} student(s), {pos} passed -> leaf")
        return
    w, name, t, _, _ = best_splits(rows)[0]
    j = names.index(name)
    print(
        f"   {path or 'root'}: {len(rows)} students, {pos} passed, Gini {float(g):.4f};"
        f" best split {name} <= {float(t)} (decrease {float(g - w):.4f})"
    )
    grow([r for r in rows if r[j] <= t], depth + 1, f"{path}L")
    grow([r for r in rows if r[j] > t], depth + 1, f"{path}R")


grow(data, 0, "")

print("\n3. The same data in scikit-learn (fully grown tree)")
x = np.array([r[:2] for r in data], dtype=float)
y = np.array([r[2] for r in data])
tree = DecisionTreeClassifier(random_state=0).fit(x, y)
print(export_text(tree, feature_names=names), end="")
print(
    f"   {tree.get_n_leaves()} leaves, depth {tree.get_depth()}, training accuracy {tree.score(x, y):.2f}"
)

print("\n4. Cost-complexity pruning: R_alpha(T) = R(T) + alpha |leaves(T)|")
path = tree.cost_complexity_pruning_path(x, y)
print("   alpha    total leaf impurity R(T)   leaves   training accuracy")
for a, imp in zip(path.ccp_alphas, path.impurities, strict=True):
    pruned = DecisionTreeClassifier(random_state=0, ccp_alpha=a).fit(x, y)
    print(
        f"   {a:.4f}   {imp:24.4f}   {pruned.get_n_leaves():6d}   {pruned.score(x, y):17.4f}"
    )
tt = tree.tree_
r_node = tt.impurity * tt.weighted_n_node_samples / tt.weighted_n_node_samples[0]
print(
    "   weakest-link values g(t) = (R(t) - R(T_t)) / (|leaves(T_t)| - 1) of the full tree:"
)


def subtree(node: int) -> tuple[float, int]:
    """Total weighted leaf impurity below `node` and its number of leaves."""
    if tt.children_left[node] == -1:
        return float(r_node[node]), 1
    a, la = subtree(tt.children_left[node])
    b, lb = subtree(tt.children_right[node])
    return a + b, la + lb


for node in range(tt.node_count):
    if tt.children_left[node] != -1:
        r_sub, leaves = subtree(node)
        g = (r_node[node] - r_sub) / (leaves - 1)
        print(
            f"   node {node}: {names[tt.feature[node]]} <= {tt.threshold[node]:.1f},"
            f" R(t) = {r_node[node]:.4f}, R(T_t) = {r_sub:.4f}, {leaves} leaves, g(t) = {g:.4f}"
        )

print("\n5. A regression split: minimize the sum of squared errors")
xr = np.array([1, 2, 3, 4, 5, 6], dtype=float)
yr = np.array([5, 6, 5, 10, 11, 12], dtype=float)
print(
    f"   y = {yr.astype(int).tolist()}, mean {yr.mean():.4f}, SSE {((yr - yr.mean()) ** 2).sum():.4f}"
)
for k in range(1, len(xr)):
    left, right = yr[:k], yr[k:]
    sse = ((left - left.mean()) ** 2).sum() + ((right - right.mean()) ** 2).sum()
    print(
        f"   x <= {xr[k - 1] + 0.5}: means {left.mean():.4f} and {right.mean():.4f}, SSE {sse:.4f}"
    )
reg = DecisionTreeRegressor(max_depth=1).fit(xr.reshape(-1, 1), yr)
print(
    f"   scikit-learn, depth 1: x <= {reg.tree_.threshold[0]}, leaf values"
    f" {reg.tree_.value[1, 0, 0]:.4f} and {reg.tree_.value[2, 0, 0]:.4f}"
)
