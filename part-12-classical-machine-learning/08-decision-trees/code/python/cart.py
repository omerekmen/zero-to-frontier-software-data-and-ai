"""CART from scratch: greedy binary splits on sorted feature values (Gini, entropy or squared
error), and the weakest-link pruning sequence of cost-complexity pruning; both checked
against scikit-learn."""

from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray
from sklearn.datasets import load_breast_cancer, load_diabetes
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor


@dataclass
class Node:
    value: NDArray[np.float64]  # class counts, or the mean for regression
    n: int
    impurity: float
    feature: int = -1
    threshold: float = np.nan
    left: "Node | None" = None
    right: "Node | None" = None


@dataclass
class Cart:
    criterion: str = "gini"  # "gini", "entropy" or "squared_error"
    max_depth: int | None = None
    min_samples_leaf: int = 1
    root: Node | None = field(default=None, init=False)
    tied_nodes: int = field(default=0, init=False)  # nodes where several splits tie

    def impurity(self, stats: NDArray[np.float64], n: NDArray[np.float64]) -> NDArray:
        """Impurity of nodes from their summed statistics: class counts (one column per
        class) for classification, [sum y, sum y^2] for regression."""
        if self.criterion == "squared_error":
            return stats[..., 1] / n - (stats[..., 0] / n) ** 2
        p = stats / n[..., None]
        if self.criterion == "gini":
            return 1.0 - (p**2).sum(-1)
        with np.errstate(divide="ignore", invalid="ignore"):
            return -np.where(p > 0, p * np.log2(p), 0.0).sum(-1)

    def fit(self, x: NDArray, y: NDArray) -> "Cart":
        x = x.astype(np.float32)  # as scikit-learn does
        if self.criterion == "squared_error":
            target = np.column_stack([y, y * y]).astype(np.float64)
        else:
            self.classes_ = np.unique(y)
            target = (y[:, None] == self.classes_[None, :]).astype(np.float64)
        self.root = self._grow(x, target, np.arange(len(x)), 0)
        return self

    def _grow(self, x: NDArray, target: NDArray, idx: NDArray, depth: int) -> Node:
        n = len(idx)
        total = target[idx].sum(0)
        imp = float(self.impurity(total, np.array(float(n))))
        value = total[:1] / n if self.criterion == "squared_error" else total
        node = Node(value=value, n=n, impurity=imp)
        if imp <= 1e-12 or n < 2 * self.min_samples_leaf or depth == self.max_depth:
            return node
        best = (np.inf, -1, 0.0)
        feature_minima: list[tuple[float, int]] = []
        for j in range(x.shape[1]):
            order = idx[np.argsort(x[idx, j], kind="stable")]
            xs = x[order, j]
            left = np.cumsum(target[order], axis=0)[:-1]
            nl = np.arange(1, n, dtype=np.float64)
            nr = n - nl
            cost = nl * self.impurity(left, nl) + nr * self.impurity(total - left, nr)
            ok = (xs[1:] > xs[:-1]) & (nl >= self.min_samples_leaf)
            ok &= nr >= self.min_samples_leaf
            if ok.any():
                k = int(np.flatnonzero(ok)[np.argmin(cost[ok])])
                n_min = int((cost[ok] <= cost[k] * (1 + 1e-12) + 1e-12).sum())
                feature_minima.append((float(cost[k]), n_min))
                if cost[k] < best[0]:  # strictly better: the first feature wins ties
                    t = float(xs[k]) / 2.0 + float(xs[k + 1]) / 2.0
                    best = (float(cost[k]), j, t)
        if best[1] < 0:
            return node
        ties = sum(c for m, c in feature_minima if m <= best[0] * (1 + 1e-12) + 1e-12)
        self.tied_nodes += int(ties > 1)
        node.feature, node.threshold = best[1], best[2]
        go_left = x[idx, node.feature] <= node.threshold
        node.left = self._grow(x, target, idx[go_left], depth + 1)
        node.right = self._grow(x, target, idx[~go_left], depth + 1)
        return node

    def predict(self, x: NDArray) -> NDArray:
        x = x.astype(np.float32)
        out = []
        for row in x:
            node = self.root
            assert node is not None
            while node.left is not None and node.right is not None:
                node = node.left if row[node.feature] <= node.threshold else node.right
            out.append(node.value)
        values = np.array(out)
        if self.criterion == "squared_error":
            return values[:, 0]
        return self.classes_[values.argmax(1)]

    def shape(self) -> tuple[int, int, int]:
        """(nodes, leaves, depth)"""

        def walk(node: Node, d: int) -> tuple[int, int, int]:
            if node.left is None or node.right is None:
                return 1, 1, d
            a, b = walk(node.left, d + 1), walk(node.right, d + 1)
            return a[0] + b[0] + 1, a[1] + b[1], max(a[2], b[2])

        assert self.root is not None
        return walk(self.root, 0)


def pruning_path(
    left: NDArray, right: NDArray, impurity: NDArray, n_node: NDArray
) -> tuple[list[float], list[float]]:
    """Weakest-link pruning (Breiman et al., 1984, ch. 3) of a tree given as arrays:
    repeatedly collapse the internal node t with the smallest
    g(t) = (R(t) - R(T_t)) / (|leaves(T_t)| - 1), where R(t) = impurity(t) n_t / n."""
    r = impurity * n_node / n_node[0]
    parent = np.full(len(left), -1)
    for i in range(len(left)):
        if left[i] >= 0:
            parent[left[i]] = parent[right[i]] = i
    is_leaf = left < 0

    def collapsed(i: int) -> bool:  # i lies inside a pruned branch
        p = parent[i]
        while p >= 0:
            if is_leaf[p]:
                return True
            p = parent[p]
        return False

    alphas, totals = [0.0], [float(r[is_leaf].sum())]
    while not is_leaf[0]:
        live = [i for i in range(len(left)) if not collapsed(i)]
        r_branch = np.zeros(len(left))
        leaves = np.zeros(len(left), dtype=int)
        for i in sorted(live, reverse=True):  # children have larger indices
            if is_leaf[i]:
                r_branch[i], leaves[i] = r[i], 1
            else:
                r_branch[i] = r_branch[left[i]] + r_branch[right[i]]
                leaves[i] = leaves[left[i]] + leaves[right[i]]
        internal = [i for i in live if not is_leaf[i]]
        g = [(r[i] - r_branch[i]) / (leaves[i] - 1) for i in internal]
        weakest = internal[int(np.argmin(g))]  # the first of equal values, as sklearn
        is_leaf[weakest] = True
        live = [i for i in range(len(left)) if not collapsed(i)]
        alphas.append(float(min(g)))
        totals.append(float(sum(r[i] for i in live if is_leaf[i])))
    return alphas, totals


print("1. Classification: breast cancer, 398 training and 171 test tumours")
x, y = load_breast_cancer(return_X_y=True)
x_tr, x_te, y_tr, y_te = train_test_split(
    x, y, test_size=0.3, stratify=y, random_state=0
)
for crit in ("gini", "entropy"):
    ours = Cart(criterion=crit).fit(x_tr, y_tr)
    sk = DecisionTreeClassifier(criterion=crit, random_state=0).fit(x_tr, y_tr)
    root = ours.root
    assert root is not None
    p_ours, p_sk = ours.predict(x_te), sk.predict(x_te)
    nodes, leaves, depth = ours.shape()
    print(
        f"   {crit:8} root split: ours feature {root.feature} <= {root.threshold:.6f},"
        f" sklearn feature {sk.tree_.feature[0]} <= {sk.tree_.threshold[0]:.6f}"
    )
    print(
        f"            ours: {nodes} nodes, {leaves} leaves, depth {depth}, test accuracy"
        f" {(p_ours == y_te).mean():.4f}"
    )
    print(
        f"            sklearn: {sk.tree_.node_count} nodes, {sk.get_n_leaves()} leaves,"
        f" depth {sk.get_depth()}, test accuracy {(p_sk == y_te).mean():.4f};"
        f" predictions agree on {(p_ours == p_sk).sum()}/{len(y_te)}"
    )
    print(
        f"            splits chosen among equally good candidates: {ours.tied_nodes}"
        f" of {nodes - leaves}"
    )
accs = [
    DecisionTreeClassifier(random_state=s).fit(x_tr, y_tr).score(x_te, y_te)
    for s in range(20)
]
print(
    f"   sklearn, random_state 0 to 19 (it visits features in random order and keeps the"
    f" first best): test accuracy {min(accs):.4f} to {max(accs):.4f},"
    f" {len(set(accs))} different values"
)

print("\n2. Regression: diabetes, 309 training and 133 test patients, squared error")
xd, yd = load_diabetes(return_X_y=True)
xd_tr, xd_te, yd_tr, yd_te = train_test_split(xd, yd, test_size=0.3, random_state=0)
for leaf in (1, 5, 20):
    ours_r = Cart("squared_error", min_samples_leaf=leaf).fit(xd_tr, yd_tr)
    sk_r = DecisionTreeRegressor(min_samples_leaf=leaf, random_state=0).fit(
        xd_tr, yd_tr
    )
    q_ours, q_sk = ours_r.predict(xd_te), sk_r.predict(xd_te)
    rmse = np.sqrt(((q_ours - yd_te) ** 2).mean())
    rmse_sk = np.sqrt(((q_sk - yd_te) ** 2).mean())
    print(
        f"   min_samples_leaf {leaf:2d}: ours {ours_r.shape()[1]:3d} leaves, test RMSE {rmse:.2f};"
        f" sklearn {sk_r.get_n_leaves():3d} leaves, test RMSE {rmse_sk:.2f};"
        f" max |prediction diff| {np.abs(q_ours - q_sk).max():.2e}"
    )

print("\n3. Cost-complexity pruning path of scikit-learn's breast-cancer tree (Gini)")
sk = DecisionTreeClassifier(random_state=0).fit(x_tr, y_tr)
t = sk.tree_
alphas, totals = pruning_path(
    t.children_left, t.children_right, t.impurity, t.weighted_n_node_samples
)
path = sk.cost_complexity_pruning_path(x_tr, y_tr)
print(f"   {len(alphas)} steps; sklearn {len(path.ccp_alphas)} steps")
print(
    f"   max |alpha difference| {np.abs(np.array(alphas) - path.ccp_alphas).max():.1e},"
    f" max |total impurity difference| {np.abs(np.array(totals) - path.impurities).max():.1e}"
)
print("      alpha   leaf impurity R(T)   leaves   test accuracy")
for a, total in list(zip(alphas, totals, strict=True))[::3]:
    m = DecisionTreeClassifier(random_state=0, ccp_alpha=a).fit(x_tr, y_tr)
    print(
        f"   {a:8.5f}   {total:18.5f}   {m.get_n_leaves():6d}   {m.score(x_te, y_te):.4f}"
    )
