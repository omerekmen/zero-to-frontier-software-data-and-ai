# 12.8 Decision trees

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.7 SVMs and kernel methods](../07-svms-and-kernel-methods/README.md) · [12.9 Ensembles →](../09-ensembles/README.md) · [Code](code/)

A decision tree asks one yes-or-no question about one feature at a time and predicts with the majority class, or the mean, of the training points that end in the same leaf. This chapter goes from impurity measures and the greedy CART algorithm to cost-complexity pruning, what a tree can and cannot explain, how tree learners scale to millions of rows with histograms, and why trees, weak on their own, are the building block of the ensembles in 12.9.

## Level map

Read up to your level, then skim the next one. Each layer assumes the ones before it.

| Level | Read | You will be able to |
| --- | --- | --- |
| L1 | The big idea | Explain how a tree splits data and predicts, why a fully grown tree overfits, and when a single tree is a good first choice |
| L2 | Formal setup, worked example, Python | Define Gini impurity, entropy and squared error, grow and prune a small tree by hand, and implement greedy CART and cost-complexity pruning so that they match scikit-learn |
| L3 | Derivations, in practice, Rust | Derive why splits never raise impurity, the sorted scan, the weakest-link sequence and the ordering trick for categories; size a tree by validation, handle missing values and categories, read importances correctly, and build exact and histogram trees in Rust |
| L4 | Theory and proofs, at scale | Explain bias and variance against depth, consistency, the cost of axis-aligned splits and why optimal trees are NP-hard; estimate training cost and scale with histograms |
| L5 | Architecture and trade-offs | Choose between one tree, a tree ensemble, a linear model and a neural network for a tabular problem, and govern a tree that makes decisions about people |
| L6 | Frontier | Explain optimal and sparse trees, soft and differentiable trees, and where trees stand against deep learning on tabular data |

**Prerequisites**

| Chapter | Used in | From level |
| --- | --- | --- |
| [12.1 Linear regression](../01-linear-regression/README.md) | Squared error; the mean as the best constant prediction | L1 |
| [1.10 Information theory](../../part-01-mathematical-foundations/10-information-theory.md) | Entropy | L2 |
| [12.2 Regularization](../02-regularization/README.md) | Penalizing complexity; choosing the penalty by validation | L2 |
| [12.4 Evaluation and metrics](../04-evaluation-and-metrics/README.md) | Cross-validation, accuracy, precision and recall | L2 |
| [3.3 Cleaning data](../../part-03-data/03-cleaning-data.md) | Missing values | L3 |
| [3.5 Feature engineering](../../part-03-data/05-feature-engineering.md) | Encoding categorical features | L3 |
| [1.8 Statistics and inference](../../part-01-mathematical-foundations/08-statistics-and-inference.md) | Bias and variance, the bootstrap | L3 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |
| [12.5 Statistical learning theory](../05-statistical-learning-theory/README.md) | The bias–variance trade-off, consistency | L4 |
| [12.6 k-NN and naive Bayes](../06-k-nn-and-naive-bayes/README.md) | Local averaging: a leaf is a neighbourhood chosen from the data | L4 |

## [L1] The big idea

Think of the game of twenty questions. A decision tree predicts by asking a short series of yes-or-no questions about one feature at a time: “did the student sleep more than 5.5 hours?”, then “did they study more than 3.5 hours?”. Each answer sends the case down one branch, and the last branch ends in a **leaf** that holds a prediction: the most common class of the training cases that ended there, or their average for a number.

**How a tree learns.** Start with all training cases in one node. Try every feature and every place to cut it, and keep the question that makes the two groups purest, meaning each group is as dominated by one class as possible. Then do the same inside each group, and again, until the groups are pure or too small to split. This is greedy: each question is the best one for now, with no look-ahead.

**Why a fully grown tree overfits.** Keep splitting and every leaf ends up pure, even if that means a leaf for one lucky student. The tree then reproduces its training data perfectly, noise included. In this chapter’s code, a fully grown tree on data with one weak signal and two noise columns has 247 leaves and 57% test accuracy; limited to depth 2, it has 4 leaves and 71%. The size of a tree is its main control: limit the depth or the leaf size, or grow it fully and then prune back the branches that do not pay for themselves.

**What trees are good at.** No feature scaling, because a question about one feature does not care about its units. Numbers, categories and missing values in one model. Interactions for free: a question asked only in one branch applies only there. And a small tree is a set of rules that a person can read and check.

**What they are bad at.** A single tree is unstable: in this chapter, 200 trees grown on resampled versions of the same tumour data chose 27 different sets of top three questions. Boundaries are staircases of horizontal and vertical steps, so a diagonal boundary needs many leaves. A regression tree cannot predict beyond the range it saw: trained on y = 2x for x up to 10, it predicts 20 for x = 100. And one tree is usually less accurate than an ensemble of many.

**Where trees are used.** As readable rules where a decision must be explained, such as triage or credit checks; as a quick first model for tabular data; and above all as the building block of random forests and gradient boosting (12.9), which are among the strongest methods for tabular data.

## [L2] Formal setup

**Data and trees.** Training data are pairs (xᵢ, yᵢ), i = 1, …, n, with xᵢ ∈ ℝᵖ and yᵢ a class in {1, …, K} or a number. A binary tree with M leaves splits the feature space into M boxes R₁, …, R\_M and predicts a constant in each:

```math
f(x) = \sum_{m=1}^{M} c_m \, \mathbf{1}[x \in R_m]
```

where c\_m is the most common class of the training points in R\_m (or the vector of class shares, for probabilities), or their mean for regression. Each internal node t holds a **split** (j, s): points with x\_j ≤ s go left, the others right.

**Impurity.** Let p\_{tk} be the share of class k among the n\_t training points in node t. Three measures of how mixed the node is:

```math
\text{Gini: } G(t) = 1 - \sum_k p_{tk}^2 = \sum_k p_{tk}(1 - p_{tk}) \qquad
\text{entropy: } H(t) = -\sum_k p_{tk} \log_2 p_{tk} \qquad
\text{misclassification: } E(t) = 1 - \max_k p_{tk}
```

For regression the impurity is the mean squared error around the node mean, Q(t) = (1/n\_t) Σ\_{i∈t} (yᵢ − ȳ\_t)². All are zero for a pure node and largest when the classes are evenly mixed (the chart below).

**The best split.** A split of node t into L and R is scored by the impurity left over, weighted by size, and the tree picks the split that leaves the least, which is the split with the largest **impurity decrease**:

```math
\Delta I(j, s) = I(t) - \frac{n_L}{n_t} I(L) - \frac{n_R}{n_t} I(R)
```

Only n\_t − 1 thresholds per feature can give different partitions; scikit-learn puts each threshold halfway between two consecutive distinct values. Searching all of them for all p features is the **CART** algorithm of Breiman, Friedman, Olshen and Stone (1984), applied recursively until a stopping rule holds: the node is pure, a depth limit is reached, a child would have fewer than a minimum number of points, or the decrease is too small.

**Cost-complexity pruning.** Grow a large tree T₀, then cut it back. For a subtree T with leaves T̃, let R(T) be its leaf impurity weighted by the share of points, R(T) = Σ\_{t∈T̃} (n\_t/n) I(t) (Breiman et al. use the misclassification rate; scikit-learn uses the splitting impurity). For α ≥ 0, the pruned tree minimizes

```math
R_\alpha(T) = R(T) + \alpha \, |\tilde{T}|
```

Every leaf costs α. As α grows, branches drop off in a fixed order: the **weakest link** is the internal node t whose branch T\_t buys the least impurity per extra leaf,

```math
g(t) = \frac{R(t) - R(T_t)}{|\tilde{T}_t| - 1}
```

and it is pruned first, at α = g(t). Repeating gives a nested sequence of trees, one per interval of α, and cross-validation chooses α.

**Feature importance.** The impurity importance of feature j sums, over the nodes that split on j, the decrease ΔI weighted by n\_t/n, normalized to sum to 1. The In practice section shows why it can mislead.

![Gini and entropy are strictly concave; the misclassification rate is piecewise linear. impurity.csv from impurity.py · two classes · p from 0 to 1 in steps of 0.01](images/1-gini-and-entropy-are-strictly-concave.png)

*impurity.csv from impurity.py · two classes · p from 0 to 1 in steps of 0.01*

**Library naming.**

| Idea | scikit-learn 1.10 | linfa-trees 0.9.0 | This chapter’s code |
| --- | --- | --- | --- |
| Impurity | `criterion="gini"`, `"entropy"`, `"log_loss"`; `"squared_error"` for regression | `split_quality(SplitQuality::Gini)` or `Entropy`; classification only | `criterion` |
| Depth limit | `max_depth` | `max_depth(Some(d))` | `max_depth` |
| Smallest leaf | `min_samples_leaf` (points) | `min_weight_leaf` (weight) | `min_samples_leaf` |
| Smallest node to split | `min_samples_split` | `min_weight_split` | — |
| Smallest decrease | `min_impurity_decrease`, weighted by n\_t/n | `min_impurity_decrease`, unweighted, at least 1.19 × 10⁻⁷ | — |
| Leaf limit, best first | `max_leaf_nodes` | — | — |
| Pruning | `ccp_alpha`, `cost_complexity_pruning_path` | — | `pruning_path` |
| Categories, missing values | `categorical_features` (new in 1.10), NaN in X | — | — |

## [L2] Worked example

Fourteen students, two features (hours studied, hours slept) and whether they passed. The numbers come from `worked_example.py` in the [code bundle](code/), which also does the arithmetic with exact fractions.

| Studied | Slept | Passed |  | Studied | Slept | Passed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 6 | no |  | 6 | 4 | no |
| 2 | 8 | no |  | 6 | 7 | yes |
| 2 | 4 | no |  | 7 | 6 | yes |
| 3 | 7 | no |  | 8 | 5 | no |
| 4 | 5 | no |  | 9 | 8 | yes |
| 4 | 9 | yes |  | 9 | 5 | yes |
| 5 | 8 | yes |  | 1 | 9 | no |

**Step 1: the root.** 6 of 14 passed, so the Gini impurity is 1 − (6/14)² − (8/14)² = 24/49 = 0.4898. Studied takes 9 distinct values and slept 6, so there are 8 + 5 = 13 candidate thresholds. The best five:

| Split | Left | Right | Weighted Gini | Decrease |
| --- | --- | --- | --- | --- |
| studied ≤ 3.5 | 5 | 9 | 2/7 = 0.2857 | 0.2041 |
| studied ≤ 4.5 | 7 | 7 | 16/49 = 0.3265 | 0.1633 |
| studied ≤ 2.5 | 4 | 10 | 12/35 = 0.3429 | 0.1469 |
| studied ≤ 8.5 | 12 | 2 | 8/21 = 0.3810 | 0.1088 |
| studied ≤ 5.5 | 8 | 6 | 17/42 = 0.4048 | 0.0850 |

Take the winner: the 5 students who studied at most 3 hours all failed, so the left child is pure (Gini 0), and the right child has 6 passes among 9, Gini 1 − (6/9)² − (3/9)² = 4/9 = 0.4444. The weighted sum is (9/14)(4/9) = 2/7.

**Step 2: grow on.** Repeat inside the impure right child (9 students, 6 passed). Its best split is slept ≤ 5.5, a decrease of 0.2778: the 5 students who slept more than 5.5 hours all passed, and the 4 who slept less hold 1 pass. That last node splits on studied ≤ 8.5 into 3 failures and the one student who studied 9 hours and passed. Every leaf is now pure:

```text
studied <= 3.5                      -> fail (5 students)
studied >  3.5
    slept <= 5.5
        studied <= 8.5              -> fail (3)
        studied >  8.5              -> pass (1)
    slept >  5.5                    -> pass (5)
```

scikit-learn grows exactly this tree: 4 leaves, depth 3, training accuracy 1.

**Step 3: prune.** With R(t) = (n\_t/14) × Gini(t), the three internal nodes have:

| Node | R(t) | Leaves below | g(t) = R(t) / (leaves − 1) |
| --- | --- | --- | --- |
| root (studied ≤ 3.5) | 14/14 × 0.4898 = 0.4898 | 4 | 0.1633 |
| slept ≤ 5.5 | 9/14 × 0.4444 = 0.2857 | 3 | 0.1429 |
| studied ≤ 8.5 | 4/14 × 0.375 = 0.1071 | 2 | 0.1071 |

The leaves are pure, so R(T\_t) = 0 throughout. The weakest link is the node studied ≤ 8.5: it costs one leaf and saves only 0.1071, so it goes first, at α = 0.1071. Then recompute. The node slept ≤ 5.5 now has 2 leaves and R(T\_t) = 0.1071, so g = 0.2857 − 0.1071 = 0.1786; the root has 3 leaves, g = (0.4898 − 0.1071)/2 = 0.1913. The smaller goes next, at α = 0.1786, and the root follows at 0.4898 − 0.2857 = 0.2041:

| α from | Leaves | R(T) | Training accuracy |
| --- | --- | --- | --- |
| 0 | 4 | 0 | 1.0000 |
| 0.1071 | 3 | 0.1071 | 0.9286 |
| 0.1786 | 2 | 0.2857 | 0.7857 |
| 0.2041 | 1 | 0.4898 | 0.5714 |

scikit-learn’s `cost_complexity_pruning_path` returns the same four values of α. Note that the order is not simply bottom-up by depth: had the root been the weakest link, the whole tree would have gone at once.

**Step 4: a regression split.** Six points with x = 1, …, 6 and y = 5, 6, 5, 10, 11, 12. The root’s sum of squared errors around the mean 8.1667 is 50.83. Each threshold leaves:

| Split | Means | Sum of squared errors |
| --- | --- | --- |
| x ≤ 1.5 | 5.0 and 8.8 | 38.80 |
| x ≤ 2.5 | 5.5 and 9.5 | 29.50 |
| x ≤ 3.5 | 5.33 and 11.0 | 2.67 |
| x ≤ 4.5 | 6.5 and 11.5 | 17.50 |
| x ≤ 5.5 | 7.4 and 12.0 | 33.20 |

The tree cuts at 3.5 and predicts 5.33 on the left and 11 on the right, as scikit-learn’s depth-1 regression tree does.

## [L2] Python

Two scripts build the formal setup in code.

| Script | What it shows |
| --- | --- |
| `cart.py` | CART from scratch (Gini, entropy, squared error) and weakest-link pruning, against scikit-learn |
| `impurity.py` | The impurity curves, why misclassification is a poor criterion, and Gini against entropy on real data |

**The data.** Breast cancer (569 tumours, 30 measurements, also used in 12.6 and 12.7), split 398 for training and 171 for testing; diabetes (442 patients, 10 measurements, a disease-progression score) for regression; wine (178 wines, 13 measurements, 3 classes) and digits (1,797 images of 8 × 8 pixels with intensities 0 to 16, 10 classes).

### CART from scratch: `cart.py`

In each node the code sorts the node’s values of every feature once, takes cumulative class counts (or cumulative sums of y and y² for regression), and so scores all n\_t − 1 thresholds of a feature in one vectorized pass. Like scikit-learn it stores X as float32 and puts thresholds halfway between consecutive distinct values. Ties go to the first feature in column order.

```python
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
```

Output (about 2 seconds):

```text
1. Classification: breast cancer, 398 training and 171 test tumours
   gini     root split: ours feature 22 <= 106.099998, sklearn feature 22 <= 106.099998
            ours: 31 nodes, 16 leaves, depth 6, test accuracy 0.9181
            sklearn: 31 nodes, 16 leaves, depth 6, test accuracy 0.9064; predictions agree on 169/171
            splits chosen among equally good candidates: 8 of 15
   entropy  root split: ours feature 22 <= 106.099998, sklearn feature 22 <= 106.099998
            ours: 23 nodes, 12 leaves, depth 6, test accuracy 0.9240
            sklearn: 23 nodes, 12 leaves, depth 6, test accuracy 0.9298; predictions agree on 168/171
            splits chosen among equally good candidates: 4 of 11
   sklearn, random_state 0 to 19 (it visits features in random order and keeps the first best): test accuracy 0.8947 to 0.9357, 8 different values

2. Regression: diabetes, 309 training and 133 test patients, squared error
   min_samples_leaf  1: ours 298 leaves, test RMSE 77.12; sklearn 298 leaves, test RMSE 76.03; max |prediction diff| 1.40e+02
   min_samples_leaf  5: ours  48 leaves, test RMSE 71.99; sklearn  48 leaves, test RMSE 71.99; max |prediction diff| 0.00e+00
   min_samples_leaf 20: ours  11 leaves, test RMSE 65.59; sklearn  11 leaves, test RMSE 65.59; max |prediction diff| 0.00e+00

3. Cost-complexity pruning path of scikit-learn's breast-cancer tree (Gini)
   12 steps; sklearn 12 steps
   max |alpha difference| 3.5e-18, max |total impurity difference| 1.4e-17
      alpha   leaf impurity R(T)   leaves   test accuracy
    0.00000              0.00000       16   0.9064
    0.00419              0.01417       11   0.9123
    0.00879              0.04263        6   0.9181
    0.02586              0.09707        3   0.8889
```

**Reading it.**

- **The same algorithm, nearly the same tree.** Both implementations split the root on feature 22 (worst perimeter) at 106.1 and grow trees of the same shape: 31 nodes, 16 leaves, depth 6 with Gini. Yet 2 of 171 test predictions differ, because 8 of the 15 splits were chosen among equally good candidates. In a small node, several features often separate the same few tumours perfectly; this code takes the first such feature, scikit-learn the first one it meets in a random feature order. Over 20 values of `random_state`, scikit-learn’s test accuracy runs from 0.8947 to 0.9357: with an unpruned tree, the seed is part of the model.
- **Regression agrees exactly once leaves hold 5 or more points.** With 1-point leaves, 298 leaves each, ties again send a few test patients into different leaves, and their predictions differ by up to 140.
- **The pruning path is the same to rounding** (3.5 × 10⁻¹⁸): the weakest-link rule of the formal setup is exactly what `cost_complexity_pruning_path` computes. Pruning to 6 leaves gives the best test accuracy here (0.9181), but a test set may not choose α; the In practice section chooses it by cross-validation.

### Impurity measures: `impurity.py`

```python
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
```

Output (about 3 seconds):

```text
1. Two classes, a share p of class 1
      p    Gini 2p(1-p)   entropy (bits)   entropy / 2   misclassification
    0.0         0.0000           0.0000        0.0000              0.0000
    0.1         0.1800           0.4690        0.2345              0.1000
    0.2         0.3200           0.7219        0.3610              0.2000
    0.3         0.4200           0.8813        0.4406              0.3000
    0.4         0.4800           0.9710        0.4855              0.4000
    0.5         0.5000           1.0000        0.5000              0.5000
    0.6         0.4800           0.9710        0.4855              0.4000
    0.7         0.4200           0.8813        0.4406              0.3000
    0.8         0.3200           0.7219        0.3610              0.2000
    0.9         0.1800           0.4690        0.2345              0.1000
    1.0         0.0000           0.0000        0.0000              0.0000

2. Why not the misclassification rate? 400 + 400 points, two candidate splits
   A: (300, 100) | (100, 300)   misclassification 0.2500   gini 0.3750   entropy 0.8113
   B: (200, 400) | (200, 0)     misclassification 0.2500   gini 0.3333   entropy 0.6887
   parent: misclassification 0.5000, Gini 0.5000, entropy 1.0000

3. Gini against entropy: the best split of every internal node of a fully grown tree
   data            internal nodes   same partition   nodes with >= 50 points   same partition
   breast cancer              21       14 (0.67)                         9        4 (0.44)
   wine                       11       10 (0.91)                         6        5 (0.83)
   digits                    167      122 (0.73)                        60       32 (0.53)

4. Does it matter? 10-fold cross-validated accuracy of fully grown trees
   data            Gini     entropy
   breast cancer  0.9226   0.9314   (fold-by-fold difference: sd 0.0378)
   wine           0.8817   0.9092   (fold-by-fold difference: sd 0.0587)
   digits         0.8498   0.8698   (fold-by-fold difference: sd 0.0391)
```

**Reading it.**

- **The misclassification rate cannot tell the two splits apart:** both leave 25% of the 800 points misclassified. Gini and entropy prefer split B, which creates a pure node of 200 points that needs no further work; derivation 1 shows that this preference comes from their strict concavity. In a node where every split leaves the majority class unchanged, the misclassification rate sees no gain at all and growth stops too early.
- **Gini and entropy often pick different partitions,** in a third of the nodes of the breast-cancer tree and more often in the large nodes than in the small ones. The two curves have nearly the same shape but different curvature, so when several splits are close, they rank them differently.
- **It hardly matters for accuracy.** Cross-validated, entropy is ahead on all three data sets by 0.009 to 0.028, while the fold-to-fold differences have a standard deviation of 0.04 to 0.06. The size of the tree, the subject of the In practice section, matters far more than the impurity.

## [L3] Derivations

Six derivations: why splitting never raises impurity, what Gini and entropy measure, how the split search gets fast, why pruning produces a sequence, and how categories avoid an exponential search.

### 1. A split never raises a concave impurity

Write the impurity as a function of the class shares, I(t) = φ(p\_t). The parent’s shares are the size-weighted average of the children’s, because every point of t lands in exactly one child:

```math
p_t = w_L \, p_L + w_R \, p_R, \qquad w_L = \frac{n_L}{n_t}, \; w_R = \frac{n_R}{n_t}
```

If φ is concave, Jensen’s inequality gives φ(p\_t) ≥ w\_L φ(p\_L) + w\_R φ(p\_R), so the decrease ΔI is never negative. Gini, φ(p) = 1 − Σp\_k², and entropy, φ(p) = −Σp\_k log p\_k, are strictly concave, so the decrease is zero only when p\_L = p\_R: every split that changes the class mix earns something. The misclassification rate φ(p) = 1 − max\_k p\_k is concave but linear wherever the same class is the majority, so any split whose children keep the parent’s majority class earns exactly nothing, however much purer they are. That is the failure `impurity.py` shows: splits A and B both leave 0.25, while Gini rewards B’s pure child.

### 2. What Gini and entropy measure

**Gini is a variance.** Code the class as a one-hot vector e\_y. Its k-th entry is a Bernoulli variable with mean p\_k and variance p\_k(1 − p\_k), so

```math
G(t) = \sum_k p_k (1 - p_k) = \sum_k \mathop{\mathrm{Var}}_t\left(\mathbf{1}[y = k]\right)
```

and a Gini split is exactly a squared-error regression split on the one-hot targets: classification CART with Gini is regression CART with K outputs. G(t) is also the chance that two points drawn at random from the node, with replacement, have different classes.

**Entropy decrease is mutual information.** Let S be the indicator “goes left” for a point drawn at random from the node. Then H(Y | S) = w\_L H(L) + w\_R H(R), so

```math
\Delta H = H(Y) - H(Y \mid S) = I(Y; S)
```

the information that the answer to the question carries about the class (1.10). This is why entropy splitting is also called information gain.

### 3. The sorted scan

Scoring one threshold by counting from scratch costs O(n\_t); doing that for all n\_t − 1 thresholds costs O(n\_t²). Sorting the node by feature j first makes every count a running sum. Moving the points one by one from right to left, the class counts of both children update in O(1) per point, and each threshold costs O(K) to score:

```math
n_L \, G(L) = n_L - \frac{1}{n_L} \sum_k c_{L,k}^2, \qquad
n_L \, Q(L) = \sum_{i \in L} y_i^2 - \frac{1}{n_L} \Bigl(\sum_{i \in L} y_i\Bigr)^2
```

where c\_{L,k} is the number of class-k points on the left; regression keeps two running sums, of y and of y². One node then costs O(p n\_t log n\_t) for the sorts plus O(p n\_t K) for the scans. The nodes of one depth hold each training point at most once, so a tree of depth D costs O(p n log n · D): for a balanced tree D ≈ log₂ n, which gives O(p n log² n). Sorting once at the root and passing sorted index lists down to the children, partitioned in order, removes the log n from every level below the root; histograms (the At scale section) remove the sort altogether.

The running sums also show why only n\_t − 1 thresholds matter: the partition changes only when the threshold passes a value, so any threshold strictly between two consecutive distinct values gives the same split. The midpoint is a convention that hedges between the two.

### 4. The best constant in a leaf

For squared error, the constant c minimizing Σ(yᵢ − c)² over a leaf has derivative −2Σ(yᵢ − c) = 0, so c is the leaf mean (12.1). For classification with 0–1 loss, the best constant is the majority class; with log loss, it is the vector of class shares, which is what `predict_proba` returns. A leaf of a fully grown tree holds one class, so its probabilities are 0 and 1: a reason not to trust a deep tree’s probabilities without calibration (12.4).

### 5. Why pruning gives a nested sequence

Compare keeping the branch T\_t below an internal node t with cutting it to a single leaf. Keeping it costs R(T\_t) + α|T̃\_t|, cutting it costs R(t) + α, so the branch is worth keeping exactly when

```math
R(T_t) + \alpha \, |\tilde{T}_t| \lt R(t) + \alpha
\iff \alpha \lt \frac{R(t) - R(T_t)}{|\tilde{T}_t| - 1} = g(t)
```

The right-hand side is positive, because by derivation 1 every split lowers the weighted impurity, R(T\_t) < R(t). Start from α = 0, where nothing is cut, and raise α: the first branch to fail the test is the one with the smallest g(t), the weakest link. Cutting it changes g only for its ancestors, so recompute along that path and repeat. Breiman et al. (1984, ch. 3) prove that this produces, for every α, the smallest subtree minimizing R\_α, and that the subtrees are nested: T(α₁) contains T(α₂) when α₁ < α₂. The whole path therefore has at most as many steps as the tree has internal nodes, and choosing α by cross-validation means trying only those breakpoints.

### 6. Categories without exponential search

A categorical feature with q categories can be split into two groups in 2^{q−1} − 1 ways: 8,388,607 ways for q = 24. For two classes and for squared-error regression there is a shortcut, due to Fisher (1958) for regression and proved for classification by Breiman et al. (1984, §4.2.2). Order the categories by their mean response, the share of class 1 or the mean of y in the node. Then an optimal split puts a prefix of that order on one side, so only q − 1 splits need checking, as for a numerical feature.

The reason, for the two-class Gini case: with N\_c points and a share μ\_c of class 1 in category c, the cost of a split with left group A is

```math
n_A \, G(A) + n_B \, G(B), \qquad G(A) = 2 \mu_A (1 - \mu_A), \;
\mu_A = \frac{\sum_{c \in A} N_c \mu_c}{\sum_{c \in A} N_c}
```

and minimizing it is the same as maximizing n\_A μ\_A² + n\_B μ\_B², the between-group spread of the means, as in one-dimensional k-means with two groups. If a category with a larger mean sat in the group with the smaller mean while one with a smaller mean sat in the other, swapping them would move the two group means apart without changing their sizes much; Breiman et al. turn this into an exact argument, so the optimum never interleaves the order. scikit-learn 1.10 applies the shortcut when `categorical_features` is set, and for this reason supports categorical features with the default splitter only for binary classification and single-output regression. With three or more classes no single ordering exists.

## [L3] In practice

`practice.py` walks through the decisions a tree forces on you: how big to grow it, what to do with missing values and categories, how to read its importances and its rules, and what it cannot do.

```python
"""Decision trees in a real workflow: choosing the size, missing values, categorical
features, feature importances, extrapolation and instability."""

import numpy as np
from sklearn.compose import make_column_transformer
from sklearn.datasets import load_breast_cancer
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.model_selection import (
    GridSearchCV,
    StratifiedKFold,
    cross_val_score,
    train_test_split,
    validation_curve,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor, export_text

rng = np.random.default_rng(0)
cv = StratifiedKFold(5, shuffle=True, random_state=0)
x, y = load_breast_cancer(return_X_y=True)
names = load_breast_cancer().feature_names

print("1. How big? Breast cancer, 5-fold cross-validation")
full = cross_val_score(DecisionTreeClassifier(random_state=0), x, y, cv=cv)
print(f"   fully grown tree: CV accuracy {full.mean():.4f}")
for param, values in (
    ("max_depth", [1, 2, 3, 4, 5, 6, 8]),
    ("min_samples_leaf", [1, 2, 5, 10, 20, 50]),
    ("max_leaf_nodes", [2, 4, 8, 16, 32]),
):
    search = GridSearchCV(
        DecisionTreeClassifier(random_state=0), {param: values}, cv=cv
    ).fit(x, y)
    row = "  ".join(
        f"{v}: {s:.4f}"
        for v, s in zip(values, search.cv_results_["mean_test_score"], strict=True)
    )
    print(f"   {param:16}  {row}")
x_tr, x_te, y_tr, y_te = train_test_split(
    x, y, test_size=0.3, stratify=y, random_state=0
)
path = DecisionTreeClassifier(random_state=0).cost_complexity_pruning_path(x_tr, y_tr)
alphas = path.ccp_alphas[:-1]  # the last alpha leaves only the root
train, test = validation_curve(
    DecisionTreeClassifier(random_state=0),
    x,
    y,
    param_name="ccp_alpha",
    param_range=alphas,
    cv=cv,
)
leaves = [
    DecisionTreeClassifier(random_state=0, ccp_alpha=a).fit(x, y).get_n_leaves()
    for a in alphas
]
rows = np.column_stack([alphas, train.mean(1), test.mean(1), leaves])
np.savetxt(
    "alpha_curve.csv",
    rows,
    delimiter=",",
    header="ccp_alpha,train_accuracy,cv_accuracy,leaves",
    comments="",
    fmt="%.6g",
)
print("   ccp_alpha from the training split's pruning path; CV on all 569 tumours:")
print("     ccp_alpha   train acc   CV acc   leaves (fitted on all 569)")
for r in rows:
    print(f"    {r[0]:9.5f}   {r[1]:9.4f}   {r[2]:.4f}   {int(r[3]):6d}")
best = rows[np.argmax(rows[:, 2])]
print(
    f"   best ccp_alpha {best[0]:.5f}: CV accuracy {best[2]:.4f} with {int(best[3])} leaves"
)

print("\n2. Missing values: y depends on x0; 30% of x0 removed, two ways (4,000 rows)")
n = 4000
xs = rng.normal(size=(n, 4))
ys = (xs[:, 0] + 0.5 * xs[:, 1] + rng.normal(0, 0.5, n) > 0).astype(int)
for how in ("at random", "when x0 is large"):
    xm = xs.copy()
    if how == "at random":
        drop = rng.random(n) < 0.3
    else:  # missing not at random: the larger x0, the likelier it is unrecorded
        drop = rng.random(n) < 0.6 * (xs[:, 0] > 0)
    xm[drop, 0] = np.nan
    a_tr, a_te, b_tr, b_te = train_test_split(xm, ys, test_size=0.5, random_state=0)
    scores = []
    for model in (
        DecisionTreeClassifier(min_samples_leaf=20, random_state=0),
        make_pipeline(
            SimpleImputer(strategy="median"),
            DecisionTreeClassifier(min_samples_leaf=20, random_state=0),
        ),
        make_pipeline(
            SimpleImputer(strategy="median", add_indicator=True),
            DecisionTreeClassifier(min_samples_leaf=20, random_state=0),
        ),
    ):
        scores.append(model.fit(a_tr, b_tr).score(a_te, b_te))
    print(
        f"   missing {how:16} ({drop.mean():.0%}): NaN handled by the tree {scores[0]:.4f},"
        f" median imputed {scores[1]:.4f}, imputed + indicator {scores[2]:.4f}"
    )

print(
    "\n3. A categorical feature with 24 categories (binary target, 6,000 rows, test 50%)"
)
n = 6000
cat = rng.integers(0, 24, n)
good = rng.permutation(24)[:8]  # 8 of the 24 categories raise the odds
num = rng.normal(size=(n, 3))
logit = 2.5 * np.isin(cat, good) - 1.2 + num[:, 0]
yc = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
xc = np.column_stack([cat, num])
c_tr, c_te, d_tr, d_te = train_test_split(xc, yc, test_size=0.5, random_state=0)
cands = {
    "integer codes as numbers": DecisionTreeClassifier(random_state=0),
    "one-hot, 24 columns": make_pipeline(
        make_column_transformer(
            (OneHotEncoder(sparse_output=False), [0]), remainder="passthrough"
        ),
        DecisionTreeClassifier(random_state=0),
    ),
    "categorical_features=[0]": DecisionTreeClassifier(
        categorical_features=[0], random_state=0
    ),
}
print(
    "   encoding                    depth   CV-chosen min_samples_leaf   test accuracy"
)
for label, model in cands.items():
    key = (
        "decisiontreeclassifier__min_samples_leaf"
        if hasattr(model, "steps")
        else "min_samples_leaf"
    )
    search = GridSearchCV(model, {key: [1, 5, 20, 50, 100]}, cv=cv).fit(c_tr, d_tr)
    est = search.best_estimator_
    tree = est[-1] if hasattr(est, "steps") else est
    print(
        f"   {label:26}  {tree.get_depth():5d}   {search.best_params_[key]:26d}"
        f"   {search.score(c_te, d_te):.4f}"
    )
bayes = np.mean(
    (1 / (1 + np.exp(-(2.5 * np.isin(c_te[:, 0], good) - 1.2 + c_te[:, 1]))) > 0.5)
    == d_te
)
print(f"   the true model's decision rule on the same test rows: {bayes:.4f}")

print("\n4. Feature importances: one weak real signal and two kinds of pure noise")
n = 1000
signal = rng.integers(0, 2, n)  # P(y = 1) is 0.7 when signal = 1 and 0.3 otherwise
yi = (rng.random(n) < np.where(signal == 1, 0.7, 0.3)).astype(int)
xi = np.column_stack([signal, rng.normal(size=n), rng.integers(0, 10, n)])
labels = ["signal, binary", "noise, continuous", "noise, 10 levels"]
i_tr, i_te, j_tr, j_te = train_test_split(xi, yi, test_size=0.3, random_state=0)
for depth in (None, 2):
    tree = DecisionTreeClassifier(max_depth=depth, random_state=0).fit(i_tr, j_tr)
    perm = permutation_importance(tree, i_te, j_te, n_repeats=30, random_state=0)
    print(
        f"   {'fully grown' if depth is None else 'depth 2'} tree:"
        f" {tree.get_n_leaves()} leaves, test accuracy {tree.score(i_te, j_te):.4f}"
    )
    for k, label in enumerate(labels):
        print(
            f"     {label:18}  impurity importance {tree.feature_importances_[k]:.4f},"
            f" permutation importance on test {perm.importances_mean[k]:+.4f}"
            f" +- {perm.importances_std[k]:.4f}"
        )

print("\n5. Reading a small tree (depth 3, fitted on the 398 training tumours)")
small = DecisionTreeClassifier(max_depth=3, random_state=0).fit(x_tr, y_tr)
print(export_text(small, feature_names=list(names), show_weights=True), end="")
print(f"   test accuracy {small.score(x_te, y_te):.4f}")

print("\n6. Trees do not extrapolate: y = 2x + noise, trained on x in [0, 10]")
xr = rng.uniform(0, 10, 500)
yr = 2 * xr + rng.normal(0, 1, 500)
reg = DecisionTreeRegressor(min_samples_leaf=10, random_state=0).fit(xr[:, None], yr)
for v in (5.0, 9.9, 12.0, 20.0, 100.0):
    print(
        f"   x = {v:5.1f}: tree predicts {reg.predict([[v]])[0]:6.2f}, true mean {2 * v:6.1f}"
    )

print("\n7. Instability: 200 bootstrap samples of the training tumours, depth-3 trees")
roots: dict[str, int] = {}
firsts: dict[tuple[str, str, str], int] = {}
acc = []
for b in range(200):
    idx = rng.integers(0, len(x_tr), len(x_tr))
    t = DecisionTreeClassifier(max_depth=3, random_state=0).fit(x_tr[idx], y_tr[idx])
    f0 = names[t.tree_.feature[0]]
    roots[f0] = roots.get(f0, 0) + 1
    split = (f0, names[t.tree_.feature[1]], names[t.tree_.feature[4]])
    firsts[split] = firsts.get(split, 0) + 1
    acc.append(t.score(x_te, y_te))
print(
    "   root split feature: "
    + ", ".join(f"{k} {v}" for k, v in sorted(roots.items(), key=lambda kv: -kv[1]))
)
print(
    f"   different top three splits (root and both children): {len(firsts)} among 200 trees"
)
print(f"   test accuracy: {min(acc):.4f} to {max(acc):.4f}, mean {np.mean(acc):.4f}")
```

Output (about 12 seconds):

```text
1. How big? Breast cancer, 5-fold cross-validation
   fully grown tree: CV accuracy 0.9262
   max_depth         1: 0.8963  2: 0.9175  3: 0.9297  4: 0.9262  5: 0.9385  6: 0.9262  8: 0.9262
   min_samples_leaf  1: 0.9262  2: 0.9174  5: 0.9332  10: 0.9227  20: 0.9280  50: 0.8928
   max_leaf_nodes    2: 0.8963  4: 0.9245  8: 0.9315  16: 0.9244  32: 0.9209
   ccp_alpha from the training split's pruning path; CV on all 569 tumours:
     ccp_alpha   train acc   CV acc   leaves (fitted on all 569)
      0.00000      1.0000   0.9262       22
      0.00249      0.9952   0.9350       13
      0.00250      0.9952   0.9350       13
      0.00419      0.9881   0.9456        9
      0.00490      0.9842   0.9403        7
      0.00492      0.9842   0.9403        7
      0.00879      0.9710   0.9297        6
      0.00899      0.9710   0.9297        6
      0.01959      0.9578   0.9245        3
      0.02586      0.9460   0.9245        3
      0.02655      0.9460   0.9245        3
   best ccp_alpha 0.00419: CV accuracy 0.9456 with 9 leaves

2. Missing values: y depends on x0; 30% of x0 removed, two ways (4,000 rows)
   missing at random        (30%): NaN handled by the tree 0.7615, median imputed 0.7675, imputed + indicator 0.7685
   missing when x0 is large (31%): NaN handled by the tree 0.8370, median imputed 0.8265, imputed + indicator 0.8335

3. A categorical feature with 24 categories (binary target, 6,000 rows, test 50%)
   encoding                    depth   CV-chosen min_samples_leaf   test accuracy
   integer codes as numbers       13                           20   0.7117
   one-hot, 24 columns            19                           20   0.7210
   categorical_features=[0]        8                          100   0.7347
   the true model's decision rule on the same test rows: 0.7467

4. Feature importances: one weak real signal and two kinds of pure noise
   fully grown tree: 247 leaves, test accuracy 0.5733
     signal, binary      impurity importance 0.2020, permutation importance on test +0.1074 +- 0.0194
     noise, continuous   impurity importance 0.6021, permutation importance on test -0.0282 +- 0.0228
     noise, 10 levels    impurity importance 0.1959, permutation importance on test -0.0163 +- 0.0164
   depth 2 tree: 4 leaves, test accuracy 0.7067
     signal, binary      impurity importance 0.9180, permutation importance on test +0.1999 +- 0.0277
     noise, continuous   impurity importance 0.0820, permutation importance on test +0.0034 +- 0.0079
     noise, 10 levels    impurity importance 0.0000, permutation importance on test +0.0000 +- 0.0000

5. Reading a small tree (depth 3, fitted on the 398 training tumours)
|--- worst perimeter <= 106.10
|   |--- worst concave points <= 0.16
|   |   |--- area error <= 48.98
|   |   |   |--- weights: [3.00, 231.00] class: 1
|   |   |--- area error >  48.98
|   |   |   |--- weights: [1.00, 0.00] class: 0
|   |--- worst concave points >  0.16
|   |   |--- worst concavity <= 1.05
|   |   |   |--- weights: [5.00, 0.00] class: 0
|   |   |--- worst concavity >  1.05
|   |   |   |--- weights: [0.00, 1.00] class: 1
|--- worst perimeter >  106.10
|   |--- worst perimeter <= 115.35
|   |   |--- mean texture <= 19.48
|   |   |   |--- weights: [2.00, 14.00] class: 1
|   |   |--- mean texture >  19.48
|   |   |   |--- weights: [17.00, 2.00] class: 0
|   |--- worst perimeter >  115.35
|   |   |--- mean symmetry <= 0.13
|   |   |   |--- weights: [0.00, 1.00] class: 1
|   |   |--- mean symmetry >  0.13
|   |   |   |--- weights: [120.00, 1.00] class: 0
   test accuracy 0.9006

6. Trees do not extrapolate: y = 2x + noise, trained on x in [0, 10]
   x =   5.0: tree predicts   9.87, true mean   10.0
   x =   9.9: tree predicts  20.05, true mean   19.8
   x =  12.0: tree predicts  20.05, true mean   24.0
   x =  20.0: tree predicts  20.05, true mean   40.0
   x = 100.0: tree predicts  20.05, true mean  200.0

7. Instability: 200 bootstrap samples of the training tumours, depth-3 trees
   root split feature: worst perimeter 100, worst concave points 43, mean concave points 29, worst radius 17, worst area 11
   different top three splits (root and both children): 27 among 200 trees
   test accuracy: 0.8655 to 0.9415, mean 0.9125
```

Reading the output:

- **Size is the knob that matters.** The fully grown tree scores 0.926 in cross-validation. Each size control finds something better: depth 5 (0.939), leaves of at least 5 points (0.933), 8 leaves at most (0.932). Cost-complexity pruning does best here, 0.946 with 9 leaves (the chart below). The curves are noisy because 569 tumours give folds of 114: a difference of 0.01 is about one tumour per fold, so prefer the smallest tree within noise of the best.
- **Missing values.** scikit-learn’s trees accept NaN since version 1.3: at each split they try sending the missing values left and right and keep the better side. When values are missing at random, median imputation is as good or slightly better (0.768 against 0.762). When missingness carries information, here because large x0 values go unrecorded, the native handling wins (0.837 against 0.827), and an imputer with a missing-value indicator column recovers most of the gap (0.834).
- **Categories.** Integer codes impose a made-up order on the 24 categories, and the tree needs 13 levels to carve out the 8 good ones. One-hot columns let it pick off one category per split (depth 19). `categorical_features`, new in scikit-learn 1.10, finds the best grouping in one split with derivation 6, gives the shallowest tree (depth 8) and the best accuracy, 0.735 against 0.747 for the true model’s own decision rule.
- **Impurity importances lie about noise.** In the fully grown tree, a continuous column of pure noise gets 60% of the impurity importance and the real signal only 20%: the noise column offers the most thresholds, so the tree uses it to memorize. Permutation importance on held-out data is honest: shuffling the signal costs 0.107 of accuracy, shuffling either noise column costs nothing (slightly negative). A pruned tree mostly fixes both measures. This bias toward features with many distinct values is studied by Strobl et al. (2007).
- **Reading the rules.** In the depth-3 tree, the weights are \[malignant, benign\] counts in each leaf. Three leaves hold one tumour each, and a rule built on one tumour (worst concavity > 1.05, say) is not a finding. Read a tree together with its leaf counts.
- **No extrapolation.** Trained on x ≤ 10, the regression tree predicts 20.05 for every x beyond the data, including 100, where the truth is 200. Every prediction is the mean of some training leaf, so it never leaves the range of the training targets.
- **Instability.** On 200 bootstrap samples of the same 398 tumours, the root feature is worst perimeter only 100 times; the root and its two children form 27 different combinations, and test accuracy runs from 0.866 to 0.942. One tree’s structure is one draw from this distribution.

![Pruning the 22-leaf tree back to 9 leaves raises cross-validated accuracy. alpha_curve.csv from practice.py · breast cancer, 569 tumours · 5-fold cross-validation · leaves counted on the tree fitted to all 569](images/2-pruning-the-22-leaf-tree-back.png)

*alpha\_curve.csv from practice.py · breast cancer, 569 tumours · 5-fold cross-validation · leaves counted on the tree fitted to all 569*

### Common mistakes

1. **Growing to the default.** `DecisionTreeClassifier()` grows until every leaf is pure. Choose the size by cross-validation: `ccp_alpha` from the pruning path, `max_depth`, `min_samples_leaf` or `max_leaf_nodes`.
2. **Reading impurity importance as relevance.** It favours features with many distinct values and is computed on training data. Use permutation importance on held-out data, and never read either as causal.
3. **Integer codes for unordered categories.** They invent an order. Use `categorical_features` for binary classification and single-output regression, or one-hot columns otherwise.
4. **Imputing away informative missingness.** Let the tree handle NaN, or add indicator columns.
5. **Trusting deep-leaf probabilities.** A pure leaf predicts 0 or 1. Use `min_samples_leaf`, or calibrate (12.4), before acting on `predict_proba`.
6. **Expecting extrapolation or smooth outputs.** A tree predicts a staircase that is flat outside the training range. For trends, model them first, or use a linear model or boosting with linear leaves.
7. **Treating one tree as the explanation.** Another sample would give another tree. Report rules with their leaf sizes, and check stability with bootstrap refits.
8. **Scaling features for a tree.** Harmless but pointless: splits depend only on the order of values.
9. **Ignoring `random_state` when features tie.** With an unpruned tree, different seeds give different trees and test accuracies (8 values over 20 seeds in `cart.py`). Fix the seed for reproducibility, and prune to remove the fragile deep splits.

## [L3–L4] Rust

Two crates. `trees-rs` has no dependencies: exact CART on sorted values, with the same tie rule and thresholds as `cart.py`, and CART on histograms of binned values with the subtraction trick. `trees-ext` checks linfa-trees against scikit-learn and against `trees-rs`, runs four small experiments on how it searches for splits, and times it. Both read the files that `export_for_rust.py` writes.

| Crate | Version | Role here |
| --- | --- | --- |
| `trees-rs` | this chapter | Exact and histogram CART, 6 tests, timings |
| linfa | 0.9.0 | The `Dataset` type and the `Fit` and `Predict` traits |
| linfa-trees | 0.9.0 | Decision-tree classifiers with Gini or entropy |
| ndarray | 0.16 | Arrays; linfa 0.9.0 needs 0.16 |
| smartcore | 0.9.1 | Another Rust ML crate with decision trees; not used here |

### The library

```rust
//! Classification trees from scratch (CART, Breiman et al., 1984): greedy binary splits found
//! either exactly, by sorting each feature's values in every node, or from histograms of
//! binned values, as LightGBM and scikit-learn's HistGradientBoosting do.

/// Points stored row by row as f32 (as scikit-learn stores them), with labels 0..k.
pub struct Data {
    pub x: Vec<f32>,
    pub dim: usize,
    pub y: Vec<u8>,
    pub n_classes: usize,
}

impl Data {
    pub fn new(x: Vec<f32>, dim: usize, y: Vec<u8>) -> Self {
        assert_eq!(x.len(), dim * y.len());
        let n_classes = y.iter().map(|&c| c as usize + 1).max().unwrap_or(1);
        Self {
            x,
            dim,
            y,
            n_classes,
        }
    }

    pub fn len(&self) -> usize {
        self.y.len()
    }

    pub fn is_empty(&self) -> bool {
        self.y.is_empty()
    }

    pub fn get(&self, i: usize, j: usize) -> f32 {
        self.x[i * self.dim + j]
    }

    pub fn row(&self, i: usize) -> &[f32] {
        &self.x[i * self.dim..(i + 1) * self.dim]
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Criterion {
    Gini,
    Entropy,
}

#[derive(Clone, Copy, Debug)]
pub struct Params {
    pub criterion: Criterion,
    pub max_depth: Option<usize>,
    pub min_samples_leaf: usize,
}

impl Default for Params {
    fn default() -> Self {
        Self {
            criterion: Criterion::Gini,
            max_depth: None,
            min_samples_leaf: 1,
        }
    }
}

/// Impurity of a node from its class counts.
pub fn impurity(counts: &[u32], criterion: Criterion) -> f64 {
    let n: u32 = counts.iter().sum();
    if n == 0 {
        return 0.0;
    }
    let n = f64::from(n);
    match criterion {
        Criterion::Gini => {
            1.0 - counts
                .iter()
                .map(|&c| (f64::from(c) / n).powi(2))
                .sum::<f64>()
        }
        Criterion::Entropy => -counts
            .iter()
            .filter(|&&c| c > 0)
            .map(|&c| {
                let p = f64::from(c) / n;
                p * p.log2()
            })
            .sum::<f64>(),
    }
}

/// n_left * impurity(left) + n_right * impurity(right): what a split minimizes.
fn split_cost(left: &[u32], right: &[u32], criterion: Criterion) -> f64 {
    let nl: u32 = left.iter().sum();
    let nr: u32 = right.iter().sum();
    f64::from(nl) * impurity(left, criterion) + f64::from(nr) * impurity(right, criterion)
}

pub const LEAF: usize = usize::MAX;

#[derive(Clone, Debug)]
pub struct Node {
    /// `LEAF` for a leaf
    pub feature: usize,
    /// go left when x[feature] <= threshold
    pub threshold: f64,
    pub left: usize,
    pub right: usize,
    pub counts: Vec<u32>,
    pub depth: usize,
}

#[derive(Clone, Debug, Default)]
pub struct Tree {
    pub nodes: Vec<Node>,
}

impl Tree {
    pub fn predict(&self, row: &[f32]) -> u8 {
        let mut k = 0;
        while self.nodes[k].feature != LEAF {
            let node = &self.nodes[k];
            k = if f64::from(row[node.feature]) <= node.threshold {
                node.left
            } else {
                node.right
            };
        }
        // the first class among equal counts, as numpy's argmax
        let counts = &self.nodes[k].counts;
        let mut best = 0;
        for (c, &v) in counts.iter().enumerate() {
            if v > counts[best] {
                best = c;
            }
        }
        best as u8
    }

    pub fn n_leaves(&self) -> usize {
        self.nodes.iter().filter(|n| n.feature == LEAF).count()
    }

    pub fn depth(&self) -> usize {
        self.nodes.iter().map(|n| n.depth).max().unwrap_or(0)
    }

    pub fn accuracy(&self, d: &Data) -> f64 {
        let right = (0..d.len())
            .filter(|&i| self.predict(d.row(i)) == d.y[i])
            .count();
        right as f64 / d.len() as f64
    }

    fn push_leaf(&mut self, counts: Vec<u32>, depth: usize) -> usize {
        self.nodes.push(Node {
            feature: LEAF,
            threshold: f64::NAN,
            left: LEAF,
            right: LEAF,
            counts,
            depth,
        });
        self.nodes.len() - 1
    }
}

fn class_counts(d: &Data, idx: &[u32]) -> Vec<u32> {
    let mut counts = vec![0u32; d.n_classes];
    for &i in idx {
        counts[d.y[i as usize] as usize] += 1;
    }
    counts
}

fn stop(counts: &[u32], m: usize, depth: usize, p: &Params) -> bool {
    let pure = counts.iter().filter(|&&c| c > 0).count() <= 1;
    pure || p.max_depth == Some(depth) || m < 2 * p.min_samples_leaf
}

/// Move the rows that go left to the front of `idx`; returns how many there are.
fn partition(idx: &mut [u32], goes_left: impl Fn(usize) -> bool) -> usize {
    let mut k = 0;
    for t in 0..idx.len() {
        if goes_left(idx[t] as usize) {
            idx.swap(k, t);
            k += 1;
        }
    }
    k
}

/// Exact CART: in every node, sort the node's values of every feature and try every
/// threshold between two different consecutive values. Ties go to the first feature.
pub fn fit_exact(d: &Data, p: &Params) -> Tree {
    let mut tree = Tree::default();
    let mut idx: Vec<u32> = (0..d.len() as u32).collect();
    let mut buf = Vec::with_capacity(d.len());
    grow_exact(d, p, &mut idx, 0, &mut tree, &mut buf);
    tree
}

fn grow_exact(
    d: &Data,
    p: &Params,
    idx: &mut [u32],
    depth: usize,
    tree: &mut Tree,
    buf: &mut Vec<(f32, u8)>,
) -> usize {
    let counts = class_counts(d, idx);
    let m = idx.len();
    let id = tree.push_leaf(counts.clone(), depth);
    if stop(&counts, m, depth, p) {
        return id;
    }
    let (mut best_cost, mut best_feature, mut best_threshold) = (f64::INFINITY, LEAF, 0.0);
    let mut left = vec![0u32; d.n_classes];
    let mut right = vec![0u32; d.n_classes];
    for j in 0..d.dim {
        buf.clear();
        buf.extend(idx.iter().map(|&i| (d.get(i as usize, j), d.y[i as usize])));
        buf.sort_unstable_by(|a, b| a.0.total_cmp(&b.0));
        left.fill(0);
        right.copy_from_slice(&counts);
        for k in 0..m - 1 {
            let c = buf[k].1 as usize;
            left[c] += 1;
            right[c] -= 1;
            let (nl, nr) = (k + 1, m - k - 1);
            if buf[k + 1].0 <= buf[k].0 || nl < p.min_samples_leaf || nr < p.min_samples_leaf {
                continue;
            }
            let cost = split_cost(&left, &right, p.criterion);
            if cost < best_cost {
                best_cost = cost;
                best_feature = j;
                best_threshold = f64::from(buf[k].0) / 2.0 + f64::from(buf[k + 1].0) / 2.0;
            }
        }
    }
    if best_feature == LEAF {
        return id;
    }
    let n_left = partition(idx, |i| f64::from(d.get(i, best_feature)) <= best_threshold);
    let (l, r) = idx.split_at_mut(n_left);
    let left_id = grow_exact(d, p, l, depth + 1, tree, buf);
    let right_id = grow_exact(d, p, r, depth + 1, tree, buf);
    let node = &mut tree.nodes[id];
    (node.feature, node.threshold, node.left, node.right) =
        (best_feature, best_threshold, left_id, right_id);
    id
}

/// Every feature mapped to at most `max_bins` bins. `edges[j][b]` is the largest value in bin
/// b of feature j, so the split "bin <= b" is the split "x <= edges[j][b]".
pub struct Binned {
    pub codes: Vec<u8>, // feature by feature: codes[j * n + i]
    pub edges: Vec<Vec<f32>>,
    pub n_bins: usize,
}

/// Bin edges from the sorted values: midpoints between distinct values when there are at
/// most `max_bins` of them, otherwise quantiles.
pub fn bin(d: &Data, max_bins: usize) -> Binned {
    assert!((2..=256).contains(&max_bins));
    let n = d.len();
    let mut codes = vec![0u8; n * d.dim];
    let mut edges = Vec::with_capacity(d.dim);
    let mut col: Vec<f32> = Vec::with_capacity(n);
    for j in 0..d.dim {
        col.clear();
        col.extend((0..n).map(|i| d.get(i, j)));
        col.sort_unstable_by(f32::total_cmp);
        let mut distinct = col.clone();
        distinct.dedup();
        let mut e: Vec<f32> = if distinct.len() <= max_bins {
            distinct
                .windows(2)
                .map(|w| w[0] / 2.0 + w[1] / 2.0)
                .collect()
        } else {
            (1..max_bins)
                .map(|b| col[b * (n - 1) / max_bins])
                .collect::<Vec<_>>()
        };
        e.dedup();
        for i in 0..n {
            let v = d.get(i, j);
            codes[j * n + i] = e.partition_point(|&edge| edge < v) as u8;
        }
        edges.push(e);
    }
    Binned {
        codes,
        edges,
        n_bins: max_bins,
    }
}

/// CART on binned features: one histogram of class counts per feature and bin in every
/// node. The larger child's histogram is the parent's minus the smaller child's.
pub fn fit_histogram(d: &Data, b: &Binned, p: &Params) -> Tree {
    let mut tree = Tree::default();
    let mut idx: Vec<u32> = (0..d.len() as u32).collect();
    let hist = histogram(d, b, &idx);
    grow_hist(d, b, p, &mut idx, hist, 0, &mut tree);
    tree
}

fn histogram(d: &Data, b: &Binned, idx: &[u32]) -> Vec<u32> {
    let (n, k) = (d.len(), d.n_classes);
    let mut h = vec![0u32; d.dim * b.n_bins * k];
    for j in 0..d.dim {
        let codes = &b.codes[j * n..(j + 1) * n];
        let hj = &mut h[j * b.n_bins * k..(j + 1) * b.n_bins * k];
        for &i in idx {
            let i = i as usize;
            hj[codes[i] as usize * k + d.y[i] as usize] += 1;
        }
    }
    h
}

fn grow_hist(
    d: &Data,
    b: &Binned,
    p: &Params,
    idx: &mut [u32],
    hist: Vec<u32>,
    depth: usize,
    tree: &mut Tree,
) -> usize {
    let k = d.n_classes;
    let counts: Vec<u32> =
        hist[..b.n_bins * k]
            .chunks_exact(k)
            .fold(vec![0u32; k], |mut acc, bin| {
                acc.iter_mut().zip(bin).for_each(|(a, v)| *a += v);
                acc
            });
    let m = idx.len();
    let id = tree.push_leaf(counts.clone(), depth);
    if stop(&counts, m, depth, p) {
        return id;
    }
    let (mut best_cost, mut best_feature, mut best_bin) = (f64::INFINITY, LEAF, 0);
    let mut left = vec![0u32; k];
    let mut right = vec![0u32; k];
    for j in 0..d.dim {
        left.fill(0);
        right.copy_from_slice(&counts);
        let mut nl = 0;
        let n_edges = b.edges[j].len(); // bins 0..=n_edges are in use
        for bin in 0..n_edges {
            let h = &hist[(j * b.n_bins + bin) * k..(j * b.n_bins + bin + 1) * k];
            let in_bin: u32 = h.iter().sum();
            if in_bin == 0 {
                continue; // the same partition as the previous bin
            }
            for c in 0..k {
                left[c] += h[c];
                right[c] -= h[c];
            }
            nl += in_bin as usize;
            if nl < p.min_samples_leaf || m - nl < p.min_samples_leaf {
                continue;
            }
            if nl == m {
                break;
            }
            let cost = split_cost(&left, &right, p.criterion);
            if cost < best_cost {
                (best_cost, best_feature, best_bin) = (cost, j, bin);
            }
        }
    }
    if best_feature == LEAF {
        return id;
    }
    let n = d.len();
    let codes = &b.codes[best_feature * n..(best_feature + 1) * n];
    let n_left = partition(idx, |i| codes[i] as usize <= best_bin);
    let (l, r) = idx.split_at_mut(n_left);
    // histogram the smaller child; the larger one is the difference
    let (small, large_is_left) = if l.len() <= r.len() {
        (histogram(d, b, l), false)
    } else {
        (histogram(d, b, r), true)
    };
    let large: Vec<u32> = hist.iter().zip(&small).map(|(a, s)| a - s).collect();
    let (hl, hr) = if large_is_left {
        (large, small)
    } else {
        (small, large)
    };
    let left_id = grow_hist(d, b, p, l, hl, depth + 1, tree);
    let right_id = grow_hist(d, b, p, r, hr, depth + 1, tree);
    let threshold = f64::from(b.edges[best_feature][best_bin]);
    let node = &mut tree.nodes[id];
    (node.feature, node.threshold, node.left, node.right) =
        (best_feature, threshold, left_id, right_id);
    id
}
```

Notes on the code:

- **One index array, partitioned in place.** `grow_exact` reorders the slice `idx` so that the left child’s rows come first and hands the two halves to the recursive calls with `split_at_mut`, so the borrow checker guarantees that the two children never touch each other’s rows. The tree itself is a flat `Vec<Node>` addressed by index, which avoids boxes and lifetimes.
- **Sorting compact pairs.** Each node sorts (value, label) pairs for one feature at a time in a reused buffer with `sort_unstable_by` and `total_cmp`, which orders all floats, NaN included, so the comparison cannot panic.
- **The same choices as `cart.py`:** float32 features, midpoint thresholds in f64, strictly better cost to replace the best, ties to the first feature. scikit-learn instead treats values within 10⁻⁷ as equal and visits features in a random order.
- **Histograms.** `bin` gives each feature at most 256 bins, stored as one byte per value, column by column. `grow_hist` builds the histogram of the smaller child only and gets the larger one by subtraction, so each level costs about half a pass over the data per feature. This version sorts every full column to find its bins; scikit-learn finds bin edges from a subsample of at most 200,000 rows.

### Tests

Six tests in `lib.rs`: the worked example’s tree comes out as by hand; on 50 random data sets with many tied values the sorted scan finds the brute-force best split; a fully grown tree fits distinct points exactly with both criteria; with a bin for every distinct value, the histogram tree makes exactly the exact tree’s partitions; depth and leaf-size limits hold for both learners; and the impurities match their definitions.

```text
running 6 tests
test tests::a_fully_grown_tree_fits_distinct_points_exactly ... ok
test tests::depth_and_leaf_size_limits_hold ... ok
test tests::impurities_match_their_definitions ... ok
test tests::histograms_with_a_bin_per_value_give_the_exact_partitions ... ok
test tests::the_worked_example_comes_out_as_by_hand ... ok
test tests::the_sorted_scan_finds_the_brute_force_best_split ... ok
test result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.01s
running 0 tests
test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
running 0 tests
test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

### The program

`main.rs` grows the worked example, compares with scikit-learn on breast cancer and the digits, and times both learners on the synthetic data of `timings.py`.

```rust
use std::error::Error;
use std::time::Instant;
use trees_rs::{Criterion, Data, LEAF, Params, Tree, bin, fit_exact, fit_histogram};

/// Comma-separated rows; the last column is the class label.
fn load_csv(path: &str) -> Result<Data, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let (mut x, mut y, mut dim) = (Vec::new(), Vec::new(), 0);
    for line in text.lines().filter(|l| !l.is_empty()) {
        let row: Vec<f64> = line.split(',').map(str::parse).collect::<Result<_, _>>()?;
        dim = row.len() - 1;
        x.extend(row[..dim].iter().map(|&v| v as f32));
        y.push(row[dim] as u8);
    }
    Ok(Data::new(x, dim, y))
}

/// The synthetic data of timings.py: raw little-endian f32 features and u8 labels.
fn load_raw(n: usize, dim: usize) -> Result<Data, Box<dyn Error>> {
    let xb = std::fs::read("../python/syn_x.f32")?;
    let y = std::fs::read("../python/syn_y.u8")?;
    let x: Vec<f32> = xb
        .as_chunks::<4>()
        .0
        .iter()
        .map(|b| f32::from_le_bytes(*b))
        .collect();
    assert_eq!((x.len(), y.len()), (n * dim, n));
    Ok(Data::new(x, dim, y))
}

fn subset(d: &Data, from: usize, to: usize) -> Data {
    Data::new(
        d.x[from * d.dim..to * d.dim].to_vec(),
        d.dim,
        d.y[from..to].to_vec(),
    )
}

/// Fastest of three runs in seconds, and the last run's result.
fn best_of<T>(mut f: impl FnMut() -> T) -> (f64, T) {
    let mut best = f64::INFINITY;
    let mut out = None;
    for _ in 0..3 {
        let t0 = Instant::now();
        out = Some(f());
        best = best.min(t0.elapsed().as_secs_f64());
    }
    (best, out.expect("ran at least once"))
}

fn print_tree(t: &Tree, k: usize, names: &[&str], indent: usize) {
    let node = &t.nodes[k];
    let pad = "|   ".repeat(indent);
    if node.feature == LEAF {
        println!("  {pad}|--- counts {:?}", node.counts);
        return;
    }
    println!("  {pad}|--- {} <= {}", names[node.feature], node.threshold);
    print_tree(t, node.left, names, indent + 1);
    println!("  {pad}|--- {} >  {}", names[node.feature], node.threshold);
    print_tree(t, node.right, names, indent + 1);
}

fn worked_example() {
    println!("worked example: 14 students (hours studied, hours slept)");
    let rows: [(f32, f32, u8); 14] = [
        (1.0, 6.0, 0),
        (2.0, 8.0, 0),
        (2.0, 4.0, 0),
        (3.0, 7.0, 0),
        (4.0, 5.0, 0),
        (4.0, 9.0, 1),
        (5.0, 8.0, 1),
        (6.0, 4.0, 0),
        (6.0, 7.0, 1),
        (7.0, 6.0, 1),
        (8.0, 5.0, 0),
        (9.0, 8.0, 1),
        (9.0, 5.0, 1),
        (1.0, 9.0, 0),
    ];
    let x = rows.iter().flat_map(|r| [r.0, r.1]).collect();
    let d = Data::new(x, 2, rows.iter().map(|r| r.2).collect());
    let tree = fit_exact(&d, &Params::default());
    print_tree(&tree, 0, &["studied", "slept"], 0);
}

fn against_sklearn() -> Result<(), Box<dyn Error>> {
    println!("\nagainst scikit-learn (files written by export_for_rust.py)");
    let train = load_csv("../python/bc_train.csv")?;
    let test = load_csv("../python/bc_test.csv")?;
    for (name, criterion) in [("gini", Criterion::Gini), ("entropy", Criterion::Entropy)] {
        let sk = std::fs::read_to_string(format!("../python/bc_sklearn_{name}_pred.csv"))?;
        let sk: Vec<u8> = sk.lines().map(str::parse).collect::<Result<_, _>>()?;
        let p = Params {
            criterion,
            ..Params::default()
        };
        let tree = fit_exact(&train, &p);
        let agree = (0..test.len())
            .filter(|&i| tree.predict(test.row(i)) == sk[i])
            .count();
        println!(
            "  breast cancer, {name:7}: {} nodes, {} leaves, depth {}, test accuracy {:.4};\
             \x20predictions agree with sklearn on {agree}/{}",
            tree.nodes.len(),
            tree.n_leaves(),
            tree.depth(),
            tree.accuracy(&test),
            test.len()
        );
    }
    let digits = load_csv("../python/digits.csv")?;
    let tree = fit_exact(&digits, &Params::default());
    println!(
        "  digits, fully grown: {} leaves, training accuracy {:.4}",
        tree.n_leaves(),
        tree.accuracy(&digits)
    );
    Ok(())
}

fn timings() -> Result<(), Box<dyn Error>> {
    let all = load_raw(1_100_000, 20)?;
    let test = subset(&all, 1_000_000, 1_100_000);
    println!(
        "\nDepth-10 trees, Gini, one thread; synthetic data of timings.py, 100,000 test points;\
         \x20seconds, best of 3"
    );
    println!(
        "        n   exact: fit  predict  leaves     acc   bin: fit  histogram: fit  predict  leaves     acc"
    );
    let depth10 = Params {
        max_depth: Some(10),
        ..Params::default()
    };
    for n in [10_000, 30_000, 100_000, 300_000, 1_000_000] {
        let d = subset(&all, 0, n);
        let (t_ex, ex) = best_of(|| fit_exact(&d, &depth10));
        let (t_exp, acc_ex) = best_of(|| ex.accuracy(&test));
        let (t_bin, b) = best_of(|| bin(&d, 256));
        let (t_hi, hi) = best_of(|| fit_histogram(&d, &b, &depth10));
        let (t_hip, acc_hi) = best_of(|| hi.accuracy(&test));
        println!(
            "  {n:7}   {t_ex:10.3}  {t_exp:7.3}  {:6}  {acc_ex:.4}   {t_bin:8.3}  {t_hi:14.3}\
             \x20 {t_hip:7.3}  {:6}  {acc_hi:.4}",
            ex.n_leaves(),
            hi.n_leaves()
        );
    }
    println!("\nFully grown exact trees; seconds, best of 3");
    println!("        n        fit   predict   leaves    depth     acc");
    for n in [10_000, 30_000, 100_000, 300_000] {
        let d = subset(&all, 0, n);
        let (t_ex, ex) = best_of(|| fit_exact(&d, &Params::default()));
        let (t_exp, acc) = best_of(|| ex.accuracy(&test));
        println!(
            "  {n:7}   {t_ex:8.3}   {t_exp:7.3}   {:6}   {:6}  {acc:.4}",
            ex.n_leaves(),
            ex.depth()
        );
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    worked_example();
    against_sklearn()?;
    timings()?;
    Ok(())
}
```

Output of `cargo run --release` (the fourth of the four runs):

```text
worked example: 14 students (hours studied, hours slept)
  |--- studied <= 3.5
  |   |--- counts [5, 0]
  |--- studied >  3.5
  |   |--- slept <= 5.5
  |   |   |--- studied <= 8.5
  |   |   |   |--- counts [3, 0]
  |   |   |--- studied >  8.5
  |   |   |   |--- counts [0, 1]
  |   |--- slept >  5.5
  |   |   |--- counts [0, 5]

against scikit-learn (files written by export_for_rust.py)
  breast cancer, gini   : 31 nodes, 16 leaves, depth 6, test accuracy 0.9181; predictions agree with sklearn on 169/171
  breast cancer, entropy: 23 nodes, 12 leaves, depth 6, test accuracy 0.9240; predictions agree with sklearn on 168/171
  digits, fully grown: 168 leaves, training accuracy 1.0000

Depth-10 trees, Gini, one thread; synthetic data of timings.py, 100,000 test points; seconds, best of 3
        n   exact: fit  predict  leaves     acc   bin: fit  histogram: fit  predict  leaves     acc
    10000        0.096    0.009     386  0.7529      0.012           0.032    0.009     411  0.7509
    30000        0.318    0.009     509  0.7678      0.039           0.045    0.009     507  0.7683
   100000        0.998    0.009     755  0.7978      0.108           0.079    0.008     755  0.7990
   300000        2.381    0.008     885  0.8018      0.320           0.108    0.008     898  0.8004
  1000000        8.910    0.008     969  0.8108      1.236           0.283    0.008     980  0.8105

Fully grown exact trees; seconds, best of 3
        n        fit   predict   leaves    depth     acc
    10000      0.082     0.016     1290       27  0.7294
    30000      0.298     0.019     3432       30  0.7651
   100000      1.213     0.024    10078       35  0.7981
   300000      4.402     0.034    26776       46  0.8262
```

The Rust tree is the Python tree of `cart.py`: the same test accuracies (0.9181 and 0.9240) and the same agreement with scikit-learn (169 and 168 of 171), because both use the same tie rule and thresholds.

### linfa-trees

```rust
//! linfa-trees 0.9.0 checked against scikit-learn and against trees-rs, four small
//! experiments on how it searches for splits, and timings.

use linfa::prelude::*;
use linfa_trees::{DecisionTree, SplitQuality};
use ndarray::{Array1, Array2, s};
use std::error::Error;
use std::time::Instant;
use trees_rs::{Criterion, Data, Params, fit_exact};

type Table = (Array2<f32>, Array1<usize>);

/// Comma-separated rows; the last column is the class label.
fn load_csv(path: &str) -> Result<Table, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let rows: Vec<Vec<f64>> = text
        .lines()
        .filter(|l| !l.is_empty())
        .map(|l| l.split(',').map(str::parse).collect())
        .collect::<Result<_, _>>()?;
    let dim = rows[0].len() - 1;
    let x = Array2::from_shape_fn((rows.len(), dim), |(i, j)| rows[i][j] as f32);
    let y = rows.iter().map(|r| r[dim] as usize).collect();
    Ok((x, y))
}

fn to_data(x: &Array2<f32>, y: &Array1<usize>) -> Data {
    Data::new(
        x.iter().copied().collect(),
        x.ncols(),
        y.iter().map(|&c| c as u8).collect(),
    )
}

fn linfa(
    x: &Array2<f32>,
    y: &Array1<usize>,
    quality: SplitQuality,
    depth: Option<usize>,
    min_decrease: f32,
) -> Result<DecisionTree<f32, usize>, Box<dyn Error>> {
    let data = Dataset::new(x.clone(), y.clone());
    Ok(DecisionTree::params()
        .split_quality(quality)
        .max_depth(depth)
        .min_weight_split(2.0)
        .min_weight_leaf(1.0)
        .min_impurity_decrease(min_decrease)
        .fit(&data)?)
}

fn accuracy(pred: &Array1<usize>, y: &Array1<usize>) -> f64 {
    pred.iter().zip(y).filter(|(a, b)| a == b).count() as f64 / y.len() as f64
}

fn against_sklearn() -> Result<(), Box<dyn Error>> {
    println!("linfa-trees 0.9.0 against scikit-learn and trees-rs (breast cancer, fully grown)");
    let (x_tr, y_tr) = load_csv("../python/bc_train.csv")?;
    let (x_te, y_te) = load_csv("../python/bc_test.csv")?;
    let (train, test) = (to_data(&x_tr, &y_tr), to_data(&x_te, &y_te));
    for (name, quality, criterion) in [
        ("gini", SplitQuality::Gini, Criterion::Gini),
        ("entropy", SplitQuality::Entropy, Criterion::Entropy),
    ] {
        let sk = std::fs::read_to_string(format!("../python/bc_sklearn_{name}_pred.csv"))?;
        let sk: Vec<usize> = sk.lines().map(str::parse).collect::<Result<_, _>>()?;
        let model = linfa(&x_tr, &y_tr, quality, None, f32::EPSILON)?;
        let pred = model.predict(&x_te);
        let ours = fit_exact(
            &train,
            &Params {
                criterion,
                ..Params::default()
            },
        );
        let agree_sk = pred.iter().zip(&sk).filter(|(a, b)| a == b).count();
        let agree_ours = (0..test.len())
            .filter(|&i| ours.predict(test.row(i)) as usize == pred[i])
            .count();
        println!(
            "  {name:7}: {} leaves, depth {}, test accuracy {:.4}; agrees with sklearn on\
             \x20{agree_sk}/{n}, with trees-rs on {agree_ours}/{n}",
            model.num_leaves(),
            model.max_depth(),
            accuracy(&pred, &y_te),
            n = y_te.len()
        );
    }
    Ok(())
}

/// The split search walks one global sorted order per feature and skips a candidate when
/// the next value in that global order is equal, even if that next row is in another node.
fn ties_across_nodes() -> Result<(), Box<dyn Error>> {
    println!("\nRepeated values: digits (pixel intensities 0 to 16), fully grown trees");
    let (x, y) = load_csv("../python/digits.csv")?;
    for min_decrease in [f32::EPSILON, 1e-5] {
        let model = linfa(&x, &y, SplitQuality::Gini, None, min_decrease)?;
        println!(
            "  linfa-trees, min_impurity_decrease {min_decrease:e}: {} leaves, training accuracy\
             \x20{:.4}",
            model.num_leaves(),
            accuracy(&model.predict(&x), &y)
        );
    }
    let ours = fit_exact(&to_data(&x, &y), &Params::default());
    println!(
        "  trees-rs: {} leaves, training accuracy {:.4}",
        ours.n_leaves(),
        ours.accuracy(&to_data(&x, &y))
    );

    println!("\nThe smallest case: y = x1 AND x2 on four rows, in two row orders");
    for (label, rows) in [
        (
            "rows (1,0) (1,1) (0,0) (0,1)",
            [[1.0, 0.0], [1.0, 1.0], [0.0, 0.0], [0.0, 1.0]],
        ),
        (
            "rows (0,0) (1,0) (1,1) (0,1)",
            [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]],
        ),
    ] {
        let x = Array2::from_shape_fn((4, 2), |(i, j)| rows[i][j] as f32);
        let y: Array1<usize> = x
            .rows()
            .into_iter()
            .map(|r| usize::from(r[0] > 0.5 && r[1] > 0.5))
            .collect();
        let model = linfa(&x, &y, SplitQuality::Gini, None, f32::EPSILON)?;
        println!(
            "  {label}: linfa-trees leaves {}, training accuracy {:.2}; trees-rs training accuracy {:.2}",
            model.num_leaves(),
            accuracy(&model.predict(&x), &y),
            fit_exact(&to_data(&x, &y), &Params::default()).accuracy(&to_data(&x, &y))
        );
    }
    Ok(())
}

fn small_details() -> Result<(), Box<dyn Error>> {
    println!("\nValues closer together than 1e-5: x = 0, 1e-6, 2e-6, 3e-6 with y = 0, 0, 1, 1");
    let x = Array2::from_shape_fn((4, 1), |(i, _)| i as f32 * 1e-6);
    let y = Array1::from(vec![0usize, 0, 1, 1]);
    let model = linfa(&x, &y, SplitQuality::Gini, None, f32::EPSILON)?;
    println!(
        "  linfa-trees: {} leaf, training accuracy {:.2}; trees-rs: training accuracy {:.2}",
        model.num_leaves(),
        accuracy(&model.predict(&x), &y),
        fit_exact(&to_data(&x, &y), &Params::default()).accuracy(&to_data(&x, &y))
    );

    println!("\nA point exactly on the threshold: trained on x = 0 (y = 0) and x = 1 (y = 1)");
    let x = Array2::from_shape_vec((2, 1), vec![0.0f32, 1.0])?;
    let y = Array1::from(vec![0usize, 1]);
    let model = linfa(&x, &y, SplitQuality::Gini, None, f32::EPSILON)?;
    let (_, threshold, _) = model.root_node().split();
    let on = Array2::from_shape_vec((1, 1), vec![threshold])?;
    println!(
        "  threshold {threshold}; linfa-trees predicts class {} for x = {threshold}\
         \x20(its fit sends x <= threshold left, to class 0); trees-rs predicts {}",
        model.predict(&on)[0],
        fit_exact(&to_data(&x, &y), &Params::default()).predict(&[threshold])
    );
    Ok(())
}

fn timings() -> Result<(), Box<dyn Error>> {
    let xb = std::fs::read("../python/syn_x.f32")?;
    let yb = std::fs::read("../python/syn_y.u8")?;
    let flat: Vec<f32> = xb
        .as_chunks::<4>()
        .0
        .iter()
        .map(|b| f32::from_le_bytes(*b))
        .collect();
    let x_all = Array2::from_shape_vec((1_100_000, 20), flat)?;
    let y_all: Array1<usize> = yb.iter().map(|&c| usize::from(c)).collect();
    let (x_te, y_te) = (
        x_all.slice(s![1_000_000.., ..]).to_owned(),
        y_all.slice(s![1_000_000..]).to_owned(),
    );
    println!(
        "\nlinfa-trees, Gini, synthetic data of timings.py, 100,000 test points; seconds, best of 3"
    );
    println!("  depth      n        fit   predict   leaves     acc");
    for (depth, sizes) in [
        (Some(10), &[10_000usize, 30_000, 100_000, 300_000][..]),
        (None, &[10_000, 30_000][..]),
    ] {
        for &n in sizes {
            let (x, y) = (
                x_all.slice(s![..n, ..]).to_owned(),
                y_all.slice(s![..n]).to_owned(),
            );
            let mut best = f64::INFINITY;
            let mut model = None;
            for _ in 0..3 {
                let t0 = Instant::now();
                model = Some(linfa(&x, &y, SplitQuality::Gini, depth, f32::EPSILON)?);
                best = best.min(t0.elapsed().as_secs_f64());
            }
            let m = model.expect("fitted three times");
            let mut t_pred = f64::INFINITY;
            let mut acc = 0.0;
            for _ in 0..3 {
                let t0 = Instant::now();
                let pred = m.predict(&x_te);
                t_pred = t_pred.min(t0.elapsed().as_secs_f64());
                acc = accuracy(&pred, &y_te);
            }
            let shown = depth.map_or("full".to_string(), |d| d.to_string());
            println!(
                "  {shown:>5}  {n:7}  {best:9.3}  {t_pred:8.3}  {:7}  {acc:.4}",
                m.num_leaves()
            );
        }
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    against_sklearn()?;
    ties_across_nodes()?;
    small_details()?;
    timings()?;
    Ok(())
}
```

Output (the fourth run):

```text
linfa-trees 0.9.0 against scikit-learn and trees-rs (breast cancer, fully grown)
  gini   : 17 leaves, depth 6, test accuracy 0.9123; agrees with sklearn on 168/171, with trees-rs on 168/171
  entropy: 13 leaves, depth 6, test accuracy 0.9298; agrees with sklearn on 165/171, with trees-rs on 168/171

Repeated values: digits (pixel intensities 0 to 16), fully grown trees
  linfa-trees, min_impurity_decrease 1.1920929e-7: 117 leaves, training accuracy 0.8542
  linfa-trees, min_impurity_decrease 1e-5: 117 leaves, training accuracy 0.8542
  trees-rs: 168 leaves, training accuracy 1.0000

The smallest case: y = x1 AND x2 on four rows, in two row orders
  rows (1,0) (1,1) (0,0) (0,1): linfa-trees leaves 1, training accuracy 0.75; trees-rs training accuracy 1.00
  rows (0,0) (1,0) (1,1) (0,1): linfa-trees leaves 3, training accuracy 1.00; trees-rs training accuracy 1.00

Values closer together than 1e-5: x = 0, 1e-6, 2e-6, 3e-6 with y = 0, 0, 1, 1
  linfa-trees: 1 leaf, training accuracy 0.50; trees-rs: training accuracy 1.00

A point exactly on the threshold: trained on x = 0 (y = 0) and x = 1 (y = 1)
  threshold 0.5; linfa-trees predicts class 1 for x = 0.5 (its fit sends x <= threshold left, to class 0); trees-rs predicts 0

linfa-trees, Gini, synthetic data of timings.py, 100,000 test points; seconds, best of 3
  depth      n        fit   predict   leaves     acc
     10    10000      0.194     0.005      364  0.7518
     10    30000      0.718     0.005      470  0.7669
     10   100000      3.558     0.006      664  0.7975
     10   300000     22.752     0.006      761  0.8020
   full    10000      0.635     0.009     1290  0.7285
   full    30000      5.091     0.015     3460  0.7608
```

### What the Rust runs show

- **linfa-trees misses splits on repeated values.** It sorts each feature once for the whole data set and, in every node, walks that global order, skipping rows that are not in the node. Before scoring a threshold it checks whether the next value in the global order is equal, to keep equal values on one side; but that next row may belong to another node. When the last row with a given value lies in another node, the node never scores the threshold after that value. On the digits, whose pixels take only the values 0 to 16, the fully grown tree reaches only 0.8542 training accuracy, where scikit-learn and `trees-rs` reach 1. On four rows with y = x₁ AND x₂ the result depends on the row order: one order gives a perfect tree, the other 0.75 training accuracy. Continuous data with distinct values are hardly affected: on breast cancer linfa-trees agrees with scikit-learn on 168 of 171 test tumours with Gini.
- **Values closer than 10⁻⁵ count as equal,** an absolute tolerance on the feature’s own scale: with x = 0, 10⁻⁶, 2 × 10⁻⁶, 3 × 10⁻⁶ it cannot split at all. scikit-learn’s tolerance is 10⁻⁷ (exercise 1 shows its effect).
- **Prediction and fitting disagree on the boundary.** Fitting sends x ≤ threshold left, as its documentation says; prediction sends x < threshold left, so a point exactly on a threshold goes right. With midpoint thresholds this rarely matters, but it is exactly the kind of difference that makes ported models disagree (Architecture).
- **Leaf counts are not comparable.** After fitting, linfa-trees merges subtrees whose leaves all predict the same class: harmless for predictions, but its counts (117 leaves on digits, 1 on the AND example) are not the same quantity as scikit-learn’s. Its `min_impurity_decrease` must also be at least f32’s machine epsilon, 1.19 × 10⁻⁷, so a zero-gain split is never made.
- **Every node costs a pass over all n rows.** The global order means that a node of 10 rows still scans the n entries of every feature, so the cost grows with the number of nodes times n: about n² for a fully grown tree.

I found no report of these behaviours in linfa’s issue tracker; an issue with the AND example would be a useful contribution.

Times on the synthetic data, ranges over the four runs, seconds (each cell the best of 3 calls; one thread):

| n | Depth 10: scikit-learn exact | `trees-rs` exact | linfa-trees | scikit-learn histogram | `trees-rs` binning + histogram |
| --- | --- | --- | --- | --- | --- |
| 10,000 | 0.185–0.196 | 0.058–0.096 | 0.194–0.218 | 0.049–0.081 | 0.008–0.012 + 0.019–0.032 |
| 30,000 | 0.618–0.713 | 0.184–0.318 | 0.707–0.966 | 0.095–0.139 | 0.025–0.039 + 0.029–0.045 |
| 100,000 | 2.301–2.794 | 0.676–0.998 | 3.155–3.624 | 0.241–0.336 | 0.090–0.108 + 0.058–0.098 |
| 300,000 | 7.882–9.292 | 2.218–2.813 | 19.588–22.752 | 0.638–0.742 | 0.289–0.320 + 0.108–0.111 |
| 1,000,000 | 30.183–35.769 | 8.842–9.843 | — | 1.782–1.860 | 1.205–1.236 + 0.273–0.358 |

| n | Fully grown: scikit-learn | `trees-rs` | linfa-trees |
| --- | --- | --- | --- |
| 10,000 | 0.242–0.247 | 0.082–0.148 | 0.633–0.642 |
| 30,000 | 0.927–0.999 | 0.297–0.299 | 4.736–5.243 |
| 100,000 | 3.804–4.047 | 1.179–1.468 | — |
| 300,000 | 13.521–15.535 | 4.402–4.935 | — |

- **The same algorithm, three speeds.** `trees-rs` grows exact trees 3 to 4 times faster than scikit-learn on one thread (1,000,000 rows at depth 10: 8.8–9.8 s against 30.2–35.8 s); both sort every node, so the gap is in implementation details such as sorting compact (value, label) pairs. linfa-trees is slower than both and falls further behind as n grows: at depth 10 it takes 19.6–22.8 s for 300,000 rows, 7 to 10 times `trees-rs`, and a fully grown tree on 30,000 rows takes 4.7–5.2 s, 16 to 18 times `trees-rs`. From 10,000 to 30,000 rows its fully grown fit grows by a factor of 7.4 to 8.3, close to the 9 of an n² algorithm.
- **Histograms win at scale.** With bins ready, `trees-rs` grows the depth-10 tree on a million rows in 0.27–0.36 s, 25 to 36 times faster than its own exact search; binning, which sorts each full column here, takes another 1.2 s. scikit-learn’s histogram tree, binning included, takes 1.78–1.86 s against 30.2–35.8 s exact. Accuracy is the same to within 0.002.

## [L4] Theory and proofs

Five results about what a tree can learn and what greedy growth costs; `theory.py` then tests each one.

### 1. Bias and variance

A tree is a piecewise constant function, so its error splits as in 12.5. At a point x, averaging over training sets D,

```math
\mathbb{E}_D\bigl[(y - \hat f_D(x))^2\bigr]
= \underbrace{\bigl(f(x) - \mathbb{E}_D \hat f_D(x)\bigr)^2}_{\text{bias}^2}
+ \underbrace{\mathop{\mathrm{Var}}_D \hat f_D(x)}_{\text{variance}}
+ \underbrace{\sigma^2}_{\text{noise}}
```

A shallow tree has few large boxes: the constant in a box cannot follow f inside it (bias), but it averages many points (low variance). A deep tree has small boxes that follow f closely, each the average of few points, and where each box ends depends on the noise in the particular sample (high variance). Depth is the dial between the two.

### 2. Consistency

A rule that predicts with the majority vote, or the mean, in the cell of a partition containing x converges to the best possible rule, the Bayes rule, if as n → ∞ two things happen in probability: the cell containing x shrinks to a point, so the cell is local, and the number of training points in it grows without bound, so the vote is reliable. Devroye, Györfi and Lugosi (1996, chapters 6, 20 and 21) state and prove such theorems, with extra conditions when the partition is chosen from the data, as CART’s is. A fully grown tree violates the second condition: its leaves hold one point, like 1-nearest neighbour (12.6), and its error stays above the Bayes error forever. Requiring at least k\_n points per leaf with k\_n → ∞ and k\_n/n → 0, for example k\_n = √n, satisfies both. Consistency of greedy CART itself is subtle; Scornet, Biau and Vert (2015) prove it for Breiman’s random forests in additive regression models.

### 3. Axis-aligned splits

Each split is perpendicular to one axis, so a boundary that is not, such as x₂ = x₁, can only be approximated by a staircase, and a finer staircase needs more leaves and more data. A single new feature, x₂ − x₁, makes the same problem a one-split tree. Breiman et al. (1984) already proposed splits on linear combinations of features; in practice the usual answers are feature engineering or ensembles, whose averaged staircases are smoother.

### 4. Greedy growth is myopic, and optimal trees are hard

CART chooses each split as if it were the last. If a feature is useful only together with another, as x₁ and x₂ are when y = x₁ XOR x₂, no single split on either of them improves impurity, and the root may go to whichever noise feature happens to look best in the sample. Searching for the best tree instead is expensive: Hyafil and Rivest (1976) proved that constructing a binary decision tree that minimizes the expected number of tests needed to identify an object is NP-complete. Greedy growth is therefore the standard heuristic, and optimal trees are found only for small depths (the Frontier section).

### 5. Instability, and why averaging helps

Because each split depends on which candidate scored best in the sample, a small change in the data can change a split near the root and with it the whole subtree below. That is the high variance of result 1, seen as a structure. Averaging B trees, each with variance σ² and pairwise correlation ρ, gives

```math
\mathop{\mathrm{Var}}\Bigl(\frac{1}{B}\sum_{b=1}^{B} \hat f_b(x)\Bigr) = \rho \, \sigma^2 + \frac{1 - \rho}{B} \, \sigma^2
```

without changing the bias. Bagging grows the trees on bootstrap samples; random forests also restrict each split to a random subset of features to lower ρ (12.9).

### Testing the theory: `theory.py`

```python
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
```

Output (about 9 seconds):

```text
1. Bias and variance against depth: y = sin(2 pi x1) + x2^2 + noise (sd 0.5)
   200 training sets of 300 points; error measured on 2,000 fixed test points
   depth   bias^2   variance   noise   expected test MSE
       1   0.1637     0.0266    0.25   0.4403
       2   0.0731     0.0576    0.25   0.3807
       3   0.0326     0.0732    0.25   0.3557
       4   0.0077     0.0802    0.25   0.3379
       5   0.0028     0.1002    0.25   0.3530
       6   0.0016     0.1326    0.25   0.3842
       8   0.0014     0.1980    0.25   0.4494
      10   0.0015     0.2412    0.25   0.4927
      12   0.0017     0.2603    0.25   0.5120
    None   0.0017     0.2712    0.25   0.5229
   (depth 20 in bias_variance.csv stands for the fully grown tree)

2. Consistency: P(y = 1 | x) = 1 / (1 + exp(-4 (x1 + x2 - 1))), Bayes error known
   Bayes error 0.2459; test error on 50,000 points, mean of 5 training sets
         n   fully grown   leaves of >= sqrt(n) points   leaves (sqrt rule)
       100        0.3445                        0.2753                  7.6
      1000        0.3370                        0.2592                 23.8
     10000        0.3337                        0.2500                 74.8
    100000        0.3319                        0.2476                239.4

3. Axis-aligned splits against a diagonal boundary: y = 1 when x2 > x1, no noise
         n   leaves   test error   leaves on the rotated feature x2 - x1
       100        9       0.1183   2
      1000       36       0.0275   2
     10000       94       0.0111   2
    100000      333       0.0031   2

4. Greedy is myopic: XOR of x1 and x2 plus 8 noise features, 400 points, depth 2
   trial 0: greedy root x1, leaf Gini 0.2539, training accuracy 0.8325; searched root x1, leaf Gini 0.0854
   trial 1: greedy root x9, leaf Gini 0.4715, training accuracy 0.5850; searched root x1, leaf Gini 0.1120
   trial 2: greedy root x4, leaf Gini 0.4709, training accuracy 0.5900; searched root x2, leaf Gini 0.0661
   trial 3: greedy root x6, leaf Gini 0.4621, training accuracy 0.5900; searched root x2, leaf Gini 0.1211
   trial 4: greedy root x5, leaf Gini 0.4684, training accuracy 0.5900; searched root x1, leaf Gini 0.1126
```

**Reading it.**

- **Bias and variance cross at depth 2 to 3, and the total is lowest at depth 4** (0.338, against the noise floor of 0.25). Beyond depth 5 the bias is already at its floor, about 0.002, and every extra level only adds variance: the fully grown tree has 0.271 of variance, more than the noise itself.
- **A fully grown tree is not consistent; a growing leaf size is.** The fully grown tree’s error falls only from 0.345 to 0.332 between n = 100 and 100,000 and stays far above the Bayes error, 0.246. With at least √n points per leaf it falls to 0.2476, within 0.002 of the Bayes error, while the number of leaves grows from 8 to 239: smaller cells and more points per cell at once.
- **A diagonal costs leaves.** Without noise the tree still needs 333 leaves at n = 100,000 for an error of 0.3%, and the number keeps growing with n. On the rotated feature x₂ − x₁ it needs 2 leaves at every n.
- **Greedy depth-2 trees fail on XOR.** In four of five samples the greedy root splits on a noise feature (x4, x5, x6 or x9) and the tree reaches only 59% training accuracy, with leaf Gini 0.46 to 0.47; even when it picks x1, its threshold is set by noise, and the leaves keep Gini 0.25. The best depth-2 tree, found by searching the root split, has leaf Gini 0.07 to 0.12.

![Deeper trees trade bias for variance; the expected test error is lowest at depth 4. bias_variance.csv from theory.py · 200 training sets of 300 points · 2,000 test points · depth 20 in the file stands for the fully grown tree](images/3-deeper-trees-trade-bias-for-variance.png)

*bias\_variance.csv from theory.py · 200 training sets of 300 points · 2,000 test points · depth 20 in the file stands for the fully grown tree*

## [L4] At scale and in production

Exact CART sorts each feature in every node. Histogram learners, the core of LightGBM (Ke et al., 2017), XGBoost’s `hist` method and scikit-learn’s `HistGradientBoosting`, replace the sorts with a single binning pass and per-node histograms. This section measures both on one thread, from 10,000 to 1,000,000 rows.

### Exact against histogram: `timings.py`

scikit-learn has no single histogram tree, so `timings.py` uses one iteration of `HistGradientBoostingClassifier` with learning rate 1: one histogram tree fitted to the gradient of the log loss, binning included. The data have 20 features, 4 clusters per class and 5% flipped labels.

```python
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
```

Output of the fourth run (about 6 minutes, most of it the exact trees on a million rows):

```text
1. Depth-10 trees: 20 features, 2 classes, 100,000 test points; seconds, best of 3
         n   exact: fit  predict  leaves     acc   histogram: fit  predict  leaves     acc
     10000        0.185    0.009     386  0.7512            0.049    0.009     451  0.7481
     30000        0.618    0.010     509  0.7676            0.095    0.009     547  0.7696
    100000        2.301    0.011     756  0.7975            0.257    0.009     773  0.8009
    300000        7.882    0.011     885  0.8018            0.638    0.009     897  0.8024
   1000000       30.183    0.011     969  0.8108            1.782    0.008     970  0.8128

2. Fully grown exact trees; seconds, best of 3
         n        fit   predict   leaves    depth     acc
     10000      0.244     0.014     1290       27  0.7300
     30000      0.938     0.018     3453       30  0.7618
    100000      3.804     0.023    10072       35  0.7959
    300000     14.417     0.032    26806       46  0.8247
```

Ranges over the four runs, seconds; leaves and accuracy are the same in every run:

| n | Depth 10, exact: fit | Depth 10, histogram: fit | Predict 100,000 (either) | Fully grown: fit | Fully grown: predict 100,000 | Fully grown: leaves, depth |
| --- | --- | --- | --- | --- | --- | --- |
| 10,000 | 0.185–0.196 | 0.049–0.081 | 0.009–0.012 | 0.242–0.247 | 0.013–0.014 | 1,290, 27 |
| 30,000 | 0.618–0.713 | 0.095–0.139 | 0.009–0.014 | 0.927–0.999 | 0.017–0.018 | 3,453, 30 |
| 100,000 | 2.301–2.794 | 0.241–0.336 | 0.009–0.013 | 3.804–4.047 | 0.022–0.023 | 10,072, 35 |
| 300,000 | 7.882–9.292 | 0.638–0.742 | 0.009–0.013 | 13.521–15.535 | 0.029–0.032 | 26,806, 46 |
| 1,000,000 | 30.183–35.769 | 1.782–1.860 | 0.008–0.011 | — | — | — |

![Histograms grow a depth-10 tree on a million rows in under 2 seconds. fit_times.csv from runs/fit_times.py · depth-10 trees · fastest of the four runs, each the best of 3 calls · one thread](images/4-histograms-grow-a-depth-10-tree.png)

*fit\_times.csv from runs/fit\_times.py · depth-10 trees · fastest of the four runs, each the best of 3 calls · one thread*

Reading the measurements:

- **Exact search grows a little faster than n.** From 100,000 to 1,000,000 rows the exact depth-10 fit grows 13-fold, from 2.3 to 30.2 seconds at the fastest: the n log n of the sorts, plus a deeper tree as more rows support more splits. The histogram tree grows 7-fold over the same range and stays 16 to 20 times faster at a million rows.
- **Histograms cost almost no accuracy:** 0.8128 against 0.8108 on 100,000 test points at a million rows, with 970 leaves against 969. With 256 bins per feature, the best threshold is rarely far from a bin edge, and the error it adds is small next to the tree’s own variance.
- **Prediction does not grow with n.** Predicting 100,000 points takes about 0.01 seconds for every depth-10 tree, about 0.1 microseconds per point; for fully grown trees it grows only with depth, from 27 to 46 levels, to 0.03 seconds.
- **Fully grown trees keep growing.** Leaves grow almost in proportion to n, one per 8 to 11 training points, because 5% of labels are noise that a pure-leaf rule must isolate. Accuracy still rises with n, from 0.730 to 0.825, as the noisy leaves get smaller.

### Memory

Exact CART keeps the features as float32 plus index arrays, 4 or 8 bytes per value. Histogram learners keep one byte per value after binning, a quarter of the float32 matrix, and per-node histograms of p × 256 bins. A million rows of 20 features take 80 MB as float32 and 20 MB as bin codes.

### More machines, more cores

scikit-learn grows each `DecisionTree` on one core; forests parallelize across trees with `n_jobs`, and `HistGradientBoosting` parallelizes the histogram building with OpenMP threads, which `timings.py` limits to one. Histograms also make data-parallel training simple: each worker builds histograms on its share of the rows, the histograms are summed across workers, and every worker then sees the same best split. Distributed gradient-boosting libraries are built this way.

### Serving

- **Latency.** A prediction is at most depth comparisons; a depth-10 tree answers in about 0.1 microseconds per row in batch on this machine. A single request through a Python stack is dominated by overhead, not by the tree.
- **Size.** In exercise 15, a fully grown tree on 100,000 rows generated the same way has 17,927 nodes and takes 2.0 MB in scikit-learn 1.10; pruning or a depth limit shrinks it in proportion to the leaves removed.
- **Portability.** The flat arrays of a fitted tree move easily to another language or into SQL. Test the port at thresholds, with missing values and with categorical features, which are stored as bitsets of categories rather than thresholds.

## [L5] Architecture and trade-offs

A single tree is rarely the most accurate model for a tabular problem; it is often the most useful one to have. The decision is about what the model must do besides predict.

### Where one tree fits

| Situation | Choose | Why |
| --- | --- | --- |
| A decision that people must read, check and contest (triage rules, eligibility checks) | A shallow pruned tree, depth 3 to 5, shown with leaf counts | Every prediction is a short rule; reviewers can find a rule built on three cases |
| The first look at a new tabular data set | A depth-limited tree | Shows interactions, thresholds and, often, leaks: a near-perfect first split on an ID or a timestamp is a warning, not a result |
| Highest accuracy on tabular data | Gradient boosting or a random forest (12.9) | Averaging or boosting many trees removes most of a single tree’s variance |
| Smooth trends, prediction outside the training range | A linear model or GLM (12.1, 12.3), possibly with trees on the residuals | A tree is flat beyond the data |
| Sparse, high-dimensional data such as text | A linear model (12.7) | One feature per split is too slow a way to use 40,000 words |
| Small tabular data, accuracy first | Also try a tabular foundation model (Frontier) | Strong on data sets up to about 10,000 rows |
| Images, audio, sequences | Neural networks | Their features are not meaningful one column at a time |

### Costs at a glance

|  | One tree | Random forest of B trees | Gradient boosting of B trees |
| --- | --- | --- | --- |
| Training | O(p n log n · depth) | B times one deep tree, parallel | B times one shallow tree, sequential |
| Prediction | At most depth comparisons | B paths | B paths |
| Model size | Number of nodes | B times larger | B times larger, trees smaller |
| Reading the model | Directly | Through importances and partial dependence | Through importances, SHAP values and partial dependence |

A depth-10 tree answers with at most 10 comparisons; in this chapter’s runs, predicting 100,000 rows took about a hundredth of a second. That is why trees can run inside a database as a `CASE` expression, on a microcontroller as nested `if` statements, or in a latency budget of microseconds.

### Serving a tree

scikit-learn stores a fitted tree as parallel arrays: `children_left`, `children_right`, `feature`, `threshold` and `value`, one entry per node. Any language can walk them, as `trees-rs` does with its flat `Vec<Node>`, so a tree is easy to export. Two details matter when moving a tree between systems: scikit-learn compares float32 feature values against float64 thresholds with ≤, and a value exactly on a threshold goes left. A port that uses < or float32 thresholds can send a few points the other way; the Rust section finds this in linfa-trees.

### Governing a tree that decides about people

- **Readable is not the same as fair.** A rule such as “postcode in this group” can stand in for a protected attribute. Check outcomes by group, not just the rules.
- **Leaves with few cases make rules that look precise and are not.** Set `min_samples_leaf` with the decision in mind, and publish counts with rules.
- **Retraining reshuffles the rules.** The instability shown in practice means that a monthly retrain can change the explanation people were given last month. Version the tree, compare the rules between versions, and consider constraining the structure (depth, monotonic constraints with `monotonic_cst`) so that rules change less.
- **Recourse comes free.** The path of a rejected case lists the thresholds that decided it, so “what would have changed the outcome” has a direct answer: cross the nearest threshold on the path, among the features a person can change.
- **Monitor the leaves.** The share of new cases landing in each leaf is a cheap drift monitor; a leaf that suddenly fills up deserves a look before the labels arrive.

## [L6] Frontier

Trees are old, but three lines of work keep them at the front: finding provably optimal trees, making trees differentiable, and asking why tree ensembles still beat deep learning on so much tabular data.

### Optimal trees

Greedy growth is myopic (Theory, result 4), and the exact problem is NP-hard, but depth-limited optimal trees are within reach of modern solvers. Bertsimas and Dunn (2017) wrote the search for the best tree of a given depth as a mixed-integer program. Hu, Rudin and Seltzer (2019) find optimal sparse trees, trading accuracy against the number of leaves, by branch-and-bound with bounds that prune most of the search space. MurTree (Demirović et al., 2022) combines dynamic programming with search over depth-limited trees on binarized features and is much faster than a general-purpose solver. These papers report that an optimal shallow tree is often more accurate than a greedy tree of the same depth, which matters exactly where shallow trees are used, for decisions that people read.

### Soft and differentiable trees

A hard split sends a point left or right; a soft split sends it left with probability σ(w·x + b). Hierarchical mixtures of experts (Jordan and Jacobs, 1994) are trees of soft gates trained by EM. Frosst and Hinton (2017) distilled a neural network into a soft decision tree to make its decisions easier to follow. Neural oblivious decision ensembles (Popov, Morozov and Babenko, ICLR 2020) make the splits of oblivious trees, which ask the same question at every node of a level, differentiable, and train ensembles of them end to end with gradient descent, so that trees can sit inside a neural network. The price is that soft trees lose the sparse, readable paths that made trees attractive.

### Trees against deep learning on tabular data

Grinsztajn, Oyallon and Varoquaux (NeurIPS 2022, Datasets and Benchmarks) benchmarked tree ensembles and neural networks on 45 tabular data sets of medium size, about 10,000 rows, and found the trees still ahead. Their analysis names three inductive biases that favour trees: they are robust to uninformative features, they respect the orientation of the data (each feature is meaningful on its own, which rotations destroy), and they fit irregular, step-like functions easily. Each matches a property this chapter measured: splits ignore useless columns, axis-aligned staircases (Theory, result 3), and piecewise constant fits.

The picture is changing for small data. TabPFN (Hollmann et al., Nature 2025) is a transformer pre-trained on more than 100 million synthetic tabular tasks that predicts for a new table in context, without gradient steps on it, and outperformed tuned gradient-boosted trees on data sets of up to 10,000 rows and 500 features. Whether such foundation models keep their edge on larger, messier, shifting production data is an open question that 12.9 and the deep-learning parts of this guide return to.

### Trees that explain other models

A tree can also be the explanation rather than the model: fit it to the predictions of a black-box model instead of the labels. Craven and Shavlik (1995) extracted trees from trained neural networks this way, and Breiman and Shang (1996) grew “born-again” trees from forests. Such a surrogate is only as honest as its agreement with the model it explains, which must be measured on held-out data and reported with the tree.

### Open questions

- How large and how deep can provably optimal trees get before greedy trees plus pruning are as good in practice?
- Can differentiable trees keep the sparsity and readability of hard trees while training end to end?
- On which kinds of tabular data do foundation models beat tuned tree ensembles, and why?
- How should a tree used for decisions be retrained so that its rules stay stable enough to remain explanations?

## Summary

### Key results

- A decision tree splits the feature space into boxes with yes-or-no questions on one feature at a time and predicts a constant in each box: the majority class or the mean.
- CART grows the tree greedily: in each node it tries every feature and every threshold between consecutive distinct values and keeps the split with the largest impurity decrease. Gini and entropy are strictly concave, so every split that changes the class mix lowers them; the misclassification rate is not, and stalls.
- Sorting makes the split search a running sum, O(p n log n) per level; histograms of at most 256 bins per feature remove the sorts and make a depth-10 tree on a million rows 16 to 20 times faster at almost the same accuracy.
- Size is the main control. A fully grown tree overfits; cost-complexity pruning removes branches in weakest-link order, g(t) = (R(t) − R(T\_t)) / (|leaves| − 1), giving a nested sequence of trees from which cross-validation picks one.
- Trees need no scaling, handle missing values and categories (scikit-learn 1.3 and 1.10), and are readable when small. They are unstable, piecewise constant, axis-aligned and unable to extrapolate.
- Theory: deeper trees trade bias for variance; leaves that shrink while holding more and more points give a consistent rule, while one-point leaves stall at the 1-nearest-neighbour error; finding an optimal tree is NP-complete, so greedy growth is the standard and optimal trees are a research area for small depths.
- In practice, prefer permutation importance on held-out data to impurity importance, prune or limit leaf size before trusting probabilities, and report rules with their leaf counts.
- At the frontier, optimal sparse trees, differentiable trees and tabular foundation models compete with tree ensembles, which remain strong on medium-sized tabular data.

### Numbers from this chapter

| Result | Value | Source |
| --- | --- | --- |
| Worked example root | Gini 24/49 = 0.4898; best split studied ≤ 3.5, decrease 0.2041 | `worked_example.py` |
| Pruning path of the worked example | α = 0.1071, 0.1786, 0.2041; 4 → 3 → 2 → 1 leaves | `worked_example.py` |
| CART from scratch against scikit-learn | 16 leaves each, 169/171 test predictions agree; pruning path equal to 3.5 × 10⁻¹⁸ | `cart.py` |
| Effect of `random_state` on an unpruned tree | Test accuracy 0.8947 to 0.9357 over 20 seeds | `cart.py` |
| Pruning by cross-validation, breast cancer | 0.9262 fully grown (22 leaves), 0.9456 pruned (9 leaves) | `practice.py` |
| Impurity importance of pure noise | 0.60 for a continuous noise column, against 0.20 for the real signal | `practice.py` |
| Bias and variance | Expected test MSE lowest at depth 4 (0.338); fully grown 0.523 | `theory.py` |
| Consistency | Fully grown 0.332 (1-NN limit 0.331); leaves of ≥ √n points 0.2476; Bayes 0.2459 | `theory.py`, `exercises_check.py` |
| Exact against histogram, 1,000,000 rows, depth 10 | scikit-learn 30.2–35.8 s against 1.78–1.86 s; `trees-rs` 8.8–9.8 s against 0.27–0.36 s plus 1.2 s binning | `timings.py`, `trees-rs` |
| linfa-trees on repeated values | Fully grown on the digits: training accuracy 0.8542 against 1 | `trees-ext` |

### Formula sheet

| Concept | Formula |
| --- | --- |
| Tree | f(x) = Σ\_m c\_m 1\[x ∈ R\_m\] |
| Gini impurity | G = 1 − Σ\_k p\_k² = Σ\_k p\_k(1 − p\_k); two classes: 2p(1 − p) |
| Entropy | H = −Σ\_k p\_k log₂ p\_k |
| Misclassification rate | E = 1 − max\_k p\_k |
| Regression impurity | Q = (1/n\_t) Σ (yᵢ − ȳ\_t)² |
| Impurity decrease | ΔI = I(t) − (n\_L/n\_t) I(L) − (n\_R/n\_t) I(R) |
| Two-class Gini decrease | ΔG = 2 w\_L w\_R (p\_L − p\_R)² |
| Entropy decrease | ΔH = I(Y; S), the mutual information of class and split |
| Running sums for regression | n\_L Q(L) = Σy² − (Σy)²/n\_L |
| Cost complexity | R\_α(T) = R(T) + α \|leaves\|, R(T) = Σ\_leaves (n\_t/n) I(t) |
| Weakest link | g(t) = (R(t) − R(T\_t)) / (\|leaves of T\_t\| − 1); keep the branch while α < g(t) |
| Variance of an average of B trees | ρσ² + (1 − ρ)σ²/B |
| One-point leaves, asymptotic error | E\[2η(X)(1 − η(X))\] ≤ 2R\*(1 − R\*) |
| Exact CART cost | O(p n log n) per level; about O(p n log² n) for a balanced tree |

### Glossary

| Term | Meaning |
| --- | --- |
| Node, leaf | A box of the partition; a leaf is a node with no split, holding the prediction |
| Split | A question x\_j ≤ t that sends each point to the left or right child |
| Impurity | How mixed the classes, or how spread the targets, are in a node |
| Impurity decrease | Parent impurity minus the size-weighted impurity of the children |
| CART | Classification and Regression Trees: greedy binary splits, then cost-complexity pruning |
| Depth | The number of splits on the longest path from the root to a leaf |
| Cost-complexity pruning | Cutting branches in weakest-link order as the price α of a leaf rises |
| Weakest link | The internal node whose branch buys the least impurity reduction per extra leaf |
| Impurity importance | Total weighted impurity decrease of the splits on a feature, normalized |
| Permutation importance | The drop in a score when one feature’s values are shuffled, on held-out data |
| Histogram learner | A tree learner that bins features once and scans bins instead of sorted values |
| Oblivious tree | A tree that asks the same question at every node of a level |
| Surrogate model | A simple model, often a tree, fitted to another model’s predictions to explain it |

### Cheat sheet

| Situation | What to do |
| --- | --- |
| A first model for a tabular problem | A depth-limited tree to look for structure and leaks, then gradient boosting (12.9) |
| A decision that people must read | A pruned tree of depth 3 to 5, with leaf counts; consider an optimal shallow tree |
| Choosing the size | Cross-validate `ccp_alpha` from `cost_complexity_pruning_path`, or `max_depth`, `min_samples_leaf`, `max_leaf_nodes` |
| Unordered categories | `categorical_features` (binary classification, single-output regression) or one-hot columns |
| Missing values | Let the tree handle NaN; add indicators if you impute |
| Probabilities | Larger leaves, or calibrate (12.4) |
| Which features matter | Permutation importance on held-out data |
| Millions of rows | A histogram learner |
| Trends, prediction beyond the data | A linear model first, trees on the residuals |

## Exercises

Eighteen exercises, three per level. The numbers in the answer sketches are printed by `exercises_check.py` in the [code bundle](code/).

**L1: concepts**

1. Why does a tree need no feature scaling while k-NN does? Which transformations of a feature leave a tree unchanged, and which do not? Is “unchanged” exactly true in software?
2. A fully grown classification tree usually reaches 100% training accuracy. Give two reasons it might not.
3. Why can a regression tree never predict a value above the largest target it was trained on?

**L2: computing**

4. Compute the Gini impurity and the entropy of nodes with class counts (6, 2, 0), (4, 4) and (5, 5, 5, 5).
5. Ten points have x = 1, …, 10 and labels 0, 0, 0, 1, 0, 1, 1, 1, 1, 1. Find the best Gini split by hand.
6. Six points have x = 1, …, 6 and y = 2, 4, 4, 8, 9, 10. Find the best squared-error split and the two leaf values.

**L3: deriving**

7. For two classes, show that the Gini decrease of a split is ΔG = 2 w\_L w\_R (p\_L − p\_R)², where w are the children’s shares of points and p their shares of class 1. Check it on the root split of the worked example.
8. Show that the misclassification rate gives zero decrease for any split whose two children have the same majority class as the parent.
9. Derive n\_L Q(L) = Σy² − (Σy)²/n\_L for the left child of a regression split and explain how it makes the sorted scan linear after sorting.

**L4: proving and estimating**

10. An internal node t has R(t) = 0.12; its branch has 4 leaves with R(T\_t) = 0.03. For which values of α does cost-complexity pruning keep the branch?
11. Estimate the number of comparisons spent sorting when exact CART grows a depth-10 tree on 1,000,000 rows with 20 features, and compare it with the measured time in the At scale section.
12. A tree with one training point per leaf behaves like 1-nearest neighbour. Its error tends to E\[2η(X)(1 − η(X))\], where η(x) = P(y = 1 | x). Compute this for the distribution of `theory.py` and compare it with the fully grown tree’s test error there.

**L5: designing**

13. A hospital wants triage rules from 200,000 records with 40 features: readable, at most 5 questions per patient, and audited every year. Propose a modelling and validation plan.
14. You move a scikit-learn tree into a Rust service. List the five tests you would write before trusting it.
15. Estimate the memory of a fully grown tree on 100,000 rows of this chapter’s synthetic data, and of a forest of 500 such trees.

**L6: researching**

16. Why are oblivious trees, which ask the same question at every node of a level, attractive for fast inference and for differentiable models? What do they give up?
17. Formulate the search for an optimal depth-2 classification tree as an exhaustive search. How many candidate trees are there for n points and p features, and how would dynamic programming reduce the work?
18. Fit a depth-3 tree to the predictions of a random forest instead of the labels. How would you measure whether it explains the forest, and what could make it a misleading explanation?

### Answer sketches

**1.** A split asks whether x\_j ≤ t, so any strictly increasing transformation of x\_j, with the threshold moved accordingly, gives the same partitions: logs, ranks, scaling. A non-monotone transformation such as x² on centred data changes the order and the tree. In software, values closer than a tolerance count as equal: scikit-learn uses 10⁻⁷ in float32. Multiplying all breast-cancer features by 0.001 or 10⁻⁶ still gives a perfect fit (22 and 30 leaves), but by 10⁻⁹ most features look constant and the tree has 3 leaves and 0.6608 training accuracy, against 0.6274 for the majority class.

**2.** Two training points with identical features and different labels cannot be separated; and any limit on growth (depth, leaf size, impurity decrease) stops it early. Ties within the software’s tolerance, as in exercise 1, have the same effect.

**3.** Every leaf predicts the mean of its training targets, and a mean lies between their minimum and maximum.

**4.** (6, 2, 0): Gini 1 − 0.75² − 0.25² = 0.375, entropy 0.8113 bits. (4, 4): 0.5 and 1 bit. (5, 5, 5, 5): 0.75 and 2 bits, the maxima for 2 and 4 classes, 1 − 1/K and log₂ K.

**5.** The weighted Gini after each threshold: 0.400, 0.300, 0.171, 0.317, 0.160, 0.267, 0.343, 0.400, 0.444 for x ≤ 1.5, …, 9.5. The best is x ≤ 5.5 (0.160): left 4 zeros and a one, right all ones. The second best, x ≤ 3.5 (0.171), gives a pure left child; Gini prefers the more balanced split here.

**6.** Sums of squared errors 32.0, 22.75, 4.67, 19.5, 35.2; the best is x ≤ 3.5, with leaf values 3.33 and 9.

**7.** With G(p) = 2p(1 − p) and p\_t = w\_L p\_L + w\_R p\_R, ΔG = 2\[w\_L p\_L² + w\_R p\_R² − p\_t²\] = 2 w\_L w\_R (p\_L − p\_R)², using w\_L + w\_R = 1. On 10,000 random splits the identity holds to 3.5 × 10⁻¹⁶. Worked example: 2 (5/14)(9/14)(6/9)² = 0.2041, the decrease in its table.

**8.** If class k is the majority in the parent and both children, E(t) = 1 − p\_{tk} and E(L) = 1 − p\_{Lk}, E(R) = 1 − p\_{Rk}; since p\_{tk} = w\_L p\_{Lk} + w\_R p\_{Rk}, the weighted children’s error equals the parent’s.

**10.** g(t) = (0.12 − 0.03)/(4 − 1) = 0.03: the branch is kept for α < 0.03.

**11.** Each level sorts every row once per feature: 10 × 20 sorts of n = 10⁶ values at about n log₂ n comparisons, roughly 4 × 10⁹ comparisons. At a few nanoseconds per comparison that is 10 to 20 seconds, the order of the measured 9 to 10 seconds in Rust and 30 to 36 in scikit-learn.

**12.** E\[2η(1 − η)\] = 0.3311, against a Bayes error of 0.2459 and the Cover–Hart bound 2R\*(1 − R\*) = 0.3709. The fully grown tree in `theory.py` has test error 0.3319 at n = 100,000: exactly the 1-nearest-neighbour limit.

**15.** In scikit-learn 1.10 each node is a 96-byte record plus 8 bytes per class for the values: the fully grown tree has 17,927 nodes and takes 2.01 MB, also as a pickle. A forest of 500 such trees would take up to about 1 GB, somewhat less because a bootstrap sample holds only about 63% distinct rows; forests often limit leaf size or depth for this reason too.

### Unsolved exercises

Exercises 9, 13, 14, 16, 17 and 18 have no sketch: 9 follows derivation 3, 14 the Architecture and Rust sections, and 13 and 16 to 18 are open.

## Interview questions

Typical questions by level, with the points a strong answer makes.

### L2: junior

**How does a decision tree predict, and how is it trained?** It routes a case through yes-or-no questions on single features to a leaf and returns the leaf’s majority class or mean. Training is greedy and top-down: at each node, try every feature and threshold, keep the split with the largest impurity decrease, and recurse until a stopping rule holds.

**What is Gini impurity? Compute it for a node with 6 positives and 8 negatives.** 1 − Σp\_k², the chance that two random draws from the node have different classes. Here 1 − (6/14)² − (8/14)² = 24/49 ≈ 0.49, close to the maximum 0.5 for two classes.

**Why does a fully grown tree overfit, and how do you prevent it?** It splits until leaves are pure, so it memorizes noise: training accuracy 1, poor test accuracy. Limit depth, leaf size or number of leaves, or grow fully and prune by cost complexity, choosing the setting by cross-validation.

### L3: mid-level

**Gini or entropy?** Both are strictly concave, so both reward purer children; they often pick different splits in a given node, but cross-validated accuracy rarely differs by more than the noise. Entropy is slightly slower (logarithms). Tune the tree’s size instead.

**How do trees handle categories and missing values in scikit-learn today?** Since 1.3, NaN is accepted: each split also learns which side missing values go to. Since 1.10, `categorical_features` finds the best binary grouping of up to 255 categories by sorting them by mean response, for binary classification and single-output regression. Otherwise, one-hot encode; never pass unordered codes as numbers.

**Why can impurity importance mislead?** It is computed on training data and favours features with many distinct values, which give a deep tree more ways to fit noise; correlated features split the credit. Use permutation importance on held-out data, and do not read either as causal.

**How does cost-complexity pruning work?** Minimize R(T) + α|leaves|. Raising α removes branches in weakest-link order, g(t) = (R(t) − R(T\_t)) / (|leaves of T\_t| − 1), giving a nested sequence of trees. Choose α among the breakpoints by cross-validation (`cost_complexity_pruning_path`, then `ccp_alpha`).

### L4: senior

**What does training cost, and how do histogram learners cut it?** Exact CART sorts each feature in each node: O(p n log n) per level, so roughly O(p n log² n) for a balanced tree. Histogram learners bin each feature once into at most 256 bins, then build per-node histograms in O(p n\_t) and scan bins instead of values; the larger child’s histogram is the parent’s minus the smaller child’s. In this chapter’s runs, that made one depth-10 tree on a million rows 16 to 20 times faster in scikit-learn.

**Why are single trees unstable, and how do ensembles use that?** A small change in the data can change an early split and the whole subtree below it, so trees have high variance and low bias when deep. Averaging B trees with pairwise correlation ρ cuts the variance to ρσ² + (1 − ρ)σ²/B; bagging and random features lower ρ.

**Prove that a split never increases Gini impurity.** The parent’s class shares are the size-weighted average of the children’s; Gini is concave, so by Jensen the weighted children’s impurity is at most the parent’s, with equality only if both children have the parent’s mix.

**Why do greedy trees fail on XOR, and can we find optimal trees?** Neither feature alone lowers impurity, so the root split is chosen by noise. Finding a minimal tree is NP-complete (Hyafil and Rivest, 1976), but optimal trees of small depth are found in practice by mixed-integer programming or dynamic programming with branch-and-bound.

### L5: staff and principal

**The credit team wants a glass-box model. A shallow tree, or boosting with explanations?** Compare them on the same validation data first. If a pruned or optimal shallow tree is within an acceptable margin of boosting, prefer it: its rules are the model, not an approximation of it. If not, boosting plus post-hoc explanations is a different claim, since an explanation of a model is not the model; document that difference for reviewers and give customers recourse in terms of the features they can change.

**A monthly retrain gives different rules each month, and auditors object. What do you change?** Measure stability first (bootstrap the training data and count distinct top splits). Then reduce it: larger leaves, a smaller depth, pruning, monotonic constraints, more data per retrain or less frequent retrains; pin seeds and data versions; review rule diffs before release; and publish what changed and why.

**You port a scikit-learn tree into a Rust service and a few predictions differ. Where do you look?** The comparison (≤ versus <) and the type of thresholds (scikit-learn compares float32 features with float64 thresholds); the direction learned for missing values; categorical splits, which are bitsets rather than thresholds; feature order and preprocessing; and the leaf value used for ties between classes. Test on cases exactly at thresholds and with NaN.

## Further reading

One recommendation per need, then everything else this chapter cites.

| Source | Why read it | Level |
| --- | --- | --- |
| Hastie, Tibshirani and Friedman, *The Elements of Statistical Learning*, 2nd ed., Springer, 2009, section 9.2 | Trees in a dozen pages, including the case against the misclassification rate | L2 |
| scikit-learn user guide, section 1.10 Decision Trees (scikit-learn.org) | Parameters, complexity, missing values, categorical features and pruning as implemented | L2 |
| Breiman, Friedman, Olshen and Stone, *Classification and Regression Trees*, Wadsworth, 1984 | The CART book: splitting rules, weakest-link pruning, categorical splits, consistency | L3 |
| Quinlan, *C4.5: Programs for Machine Learning*, Morgan Kaufmann, 1993 | The other classic tree learner: gain ratio, multiway splits, rules from trees | L3 |
| Strobl, Boulesteix, Zeileis and Hothorn, “Bias in random forest variable importance measures: illustrations, sources and a solution”, BMC Bioinformatics 8:25, 2007 | Why impurity importance favours features with many values | L3 |
| Louppe, *Understanding Random Forests: From Theory to Practice*, PhD thesis, University of Liège, 2014 (arXiv:1407.7502) | How scikit-learn’s trees are built, and a careful treatment of importances | L4 |
| Devroye, Györfi and Lugosi, *A Probabilistic Theory of Pattern Recognition*, Springer, 1996, chapters 6, 20 and 21 | Consistency of partitioning rules and tree classifiers, with proofs | L4 |
| Ke et al., “LightGBM: a highly efficient gradient boosting decision tree”, NIPS 30, 2017 | Histogram-based split search and its tricks at scale | L4 |
| Rudin, “Stop explaining black box machine learning models for high stakes decisions and use interpretable models instead”, Nature Machine Intelligence 1:206–215, 2019 | The argument for readable models such as shallow trees | L5 |
| Grinsztajn, Oyallon and Varoquaux, “Why do tree-based models still outperform deep learning on typical tabular data?”, NeurIPS 2022, Datasets and Benchmarks | What trees get right about tabular data | L6 |

Also cited: Fisher, “On grouping for maximum homogeneity”, Journal of the American Statistical Association 53(284):789–798, 1958; Hyafil and Rivest, “Constructing optimal binary decision trees is NP-complete”, Information Processing Letters 5(1):15–17, 1976; Scornet, Biau and Vert, “Consistency of random forests”, Annals of Statistics 43(4):1716–1741, 2015; Bertsimas and Dunn, “Optimal classification trees”, Machine Learning 106:1039–1082, 2017; Hu, Rudin and Seltzer, “Optimal sparse decision trees”, NeurIPS 32, 2019; Demirović et al., “MurTree: optimal decision trees via dynamic programming and search”, JMLR 23(26):1–47, 2022; Jordan and Jacobs, “Hierarchical mixtures of experts and the EM algorithm”, Neural Computation 6(2):181–214, 1994; Frosst and Hinton, “Distilling a neural network into a soft decision tree”, arXiv:1711.09784, 2017; Popov, Morozov and Babenko, “Neural oblivious decision ensembles for deep learning on tabular data”, ICLR 2020; Hollmann et al., “Accurate predictions on small data with a tabular foundation model”, Nature 637:319–326, 2025; Craven and Shavlik, “Extracting tree-structured representations of trained networks”, NIPS 8, 1995, pp. 24–30; Breiman and Shang, “Born again trees”, technical report, University of California, Berkeley, 1996.

**Companion code.** Every listing in this chapter is in the [code bundle](code/): the `python/` folder and two Rust crates, `trees-rs`, dependency-free, and `trees-ext`, which checks linfa-trees against it and against scikit-learn. The README gives the run order, versions and machine.

---

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.7 SVMs and kernel methods](../07-svms-and-kernel-methods/README.md) · [12.9 Ensembles →](../09-ensembles/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
