"""The numbers in the answer sketches of the chapter's exercises."""

import pickle

import numpy as np
from sklearn.datasets import load_breast_cancer, make_classification
from sklearn.tree import DecisionTreeClassifier

rng = np.random.default_rng(0)


def gini(c: np.ndarray) -> float:
    p = c / c.sum()
    return float(1 - (p**2).sum())


def entropy(c: np.ndarray) -> float:
    p = c[c > 0] / c.sum()
    return float(0.0 - (p * np.log2(p)).sum())


print("ex1: rescaling a feature (breast cancer, fully grown tree, training accuracy)")
x, y = load_breast_cancer(return_X_y=True)
for scale in (1.0, 1e-3, 1e-6, 1e-9):
    tree = DecisionTreeClassifier(random_state=0).fit(x * scale, y)
    print(
        f"     all features times {scale:g}: {tree.get_n_leaves()} leaves,"
        f" training accuracy {tree.score(x * scale, y):.4f}"
    )
print(f"     share of the majority class: {max(y.mean(), 1 - y.mean()):.4f}")

print("ex4: impurities")
for c in ([6, 2, 0], [4, 4], [5, 5, 5, 5]):
    arr = np.array(c, dtype=float)
    print(f"     counts {c}: Gini {gini(arr):.4f}, entropy {entropy(arr):.4f} bits")

print("ex5: ten points x = 1..10 with labels 0 0 0 1 0 1 1 1 1 1")
labels = np.array([0, 0, 0, 1, 0, 1, 1, 1, 1, 1])
for k in range(1, 10):
    left, right = labels[:k], labels[k:]
    cost = (
        k * gini(np.bincount(left, minlength=2).astype(float))
        + (10 - k) * gini(np.bincount(right, minlength=2).astype(float))
    ) / 10
    print(f"     x <= {k + 0.5}: weighted Gini {cost:.4f}")

print("ex6: y = 2 4 4 8 9 10 at x = 1..6")
yr = np.array([2, 4, 4, 8, 9, 10], dtype=float)
for k in range(1, 6):
    a, b = yr[:k], yr[k:]
    sse = ((a - a.mean()) ** 2).sum() + ((b - b.mean()) ** 2).sum()
    print(
        f"     x <= {k + 0.5}: means {a.mean():.3f} and {b.mean():.3f}, SSE {sse:.4f}"
    )

print("ex7: Gini decrease = 2 w_L w_R (p_L - p_R)^2, on 10,000 random two-class splits")
worst = 0.0
for _ in range(10_000):
    nl, nr = rng.integers(1, 50, 2)
    kl, kr = rng.integers(0, nl + 1), rng.integers(0, nr + 1)
    n = nl + nr
    parent = gini(np.array([kl + kr, n - kl - kr], dtype=float))
    children = (nl * gini(np.array([kl, nl - kl], dtype=float))) / n + (
        nr * gini(np.array([kr, nr - kr], dtype=float))
    ) / n
    formula = 2 * (nl / n) * (nr / n) * (kl / nl - kr / nr) ** 2
    worst = max(worst, abs(parent - children - formula))
print(f"     largest difference {worst:.1e}")
print(
    f"     worked example root: 2 (5/14)(9/14)(0 - 6/9)^2 = {2 * 5 / 14 * 9 / 14 * (6 / 9) ** 2:.4f}"
)

print("ex11: exact CART, 1,000,000 rows, 20 features, depth 10")
comparisons = 10 * 20 * 1_000_000 * np.log2(1_000_000)
print(
    f"     about {comparisons:.1e} comparisons for the sorts (10 levels x 20 sorts of n)"
)

print("ex12: the error of 1-nearest-neighbour-like leaves, E[2 eta (1 - eta)]")
xs = rng.uniform(0, 1, (1_000_000, 2))
eta = 1 / (1 + np.exp(-4 * (xs[:, 0] + xs[:, 1] - 1)))
bayes = np.minimum(eta, 1 - eta).mean()
print(
    f"     Bayes error {bayes:.4f}; E[2 eta (1 - eta)] = {(2 * eta * (1 - eta)).mean():.4f};"
    f" 2 R*(1 - R*) = {2 * bayes * (1 - bayes):.4f}"
)

print("ex15: memory of a fully grown tree (100,000 rows generated as in timings.py)")
xc, yc = make_classification(
    n_samples=100_000,
    n_features=20,
    n_informative=10,
    n_redundant=0,
    n_clusters_per_class=4,
    flip_y=0.05,
    random_state=0,
)
tree = DecisionTreeClassifier(random_state=0).fit(xc, yc)
state = tree.tree_.__getstate__()
node_bytes = state["nodes"].itemsize
value_bytes = state["values"].itemsize * state["values"][0].size
print(
    f"     {tree.tree_.node_count} nodes; {node_bytes} bytes per node record plus"
    f" {value_bytes} bytes of class values: {tree.tree_.node_count * (node_bytes + value_bytes) / 1e6:.2f} MB;"
    f" pickled model {len(pickle.dumps(tree)) / 1e6:.2f} MB"
)
