# 12.9 Ensembles

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.8 Decision trees](../08-decision-trees/README.md) · [12.10 Clustering →](../10-clustering/README.md) · [Code](code/)

An ensemble combines many trees that are weak or unstable on their own into one strong model. This chapter builds the two families that lead on tabular data: forests, which average deep trees grown on resampled data, and boosting, which adds small trees one after another, each fitted to the errors of the sum so far.

## Level map

Read up to your level, then skim the next one. Each layer assumes the ones before it.

| Level | Read | You will be able to |
| --- | --- | --- |
| L1 | The big idea | Explain why many trees together beat one, how averaging differs from boosting, and when to reach for each |
| L2 | Formal setup, worked example, Python | Define bagging, random forests, AdaBoost and gradient boosting, run a few rounds by hand, and implement a forest and a booster that match scikit-learn and XGBoost |
| L3 | Derivations, in practice, Rust | Derive the variance of an average, AdaBoost’s votes, boosting as gradient descent and XGBoost’s gain; choose splits, tree counts and category encodings that hold up on new data; build a parallel forest and a histogram booster in Rust, and serve an XGBoost model without Python |
| L4 | Theory and proofs, at scale | Prove that more trees do not make a forest overfit, bound AdaBoost’s training error, explain what a small learning rate does to bias and variance and why wrong labels can defeat boosting; estimate training time, memory and latency |
| L5 | Architecture and trade-offs | Choose between a forest, boosting, a linear model and a neural network, pick a library, and run a boosted model in production |
| L6 | Frontier | Explain where tabular foundation models beat boosted trees and where they do not yet, and what honest forests, causal forests and distributional boosting add |

**Prerequisites**

| Chapter | Used in | From level |
| --- | --- | --- |
| [12.8 Decision trees](../08-decision-trees/README.md) | The base learner: splits, leaves, impurity, histograms | L1 |
| [12.4 Evaluation and metrics](../04-evaluation-and-metrics/README.md) | Log loss, AUC, cross-validation, calibration | L2 |
| [12.3 Logistic regression and GLMs](../03-logistic-regression-and-glms/README.md) | Log-odds, the logistic loss | L2 |
| [1.4 Calculus](../../part-01-mathematical-foundations/04-calculus.md) | Derivatives, second-order Taylor expansion | L3 |
| [1.9 Optimization](../../part-01-mathematical-foundations/09-optimization.md) | Gradient descent, Newton’s method | L3 |
| [1.8 Statistics and inference](../../part-01-mathematical-foundations/08-statistics-and-inference.md) | The bootstrap, bias and variance | L3 |
| [12.2 Regularization](../02-regularization/README.md) | Shrinkage, the L2 penalty, early stopping | L3 |
| [3.5 Feature engineering](../../part-03-data/05-feature-engineering.md) | Target encoding of categories | L3 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |
| [1.7 Probability](../../part-01-mathematical-foundations/07-probability.md) | Chebyshev’s inequality, the law of large numbers | L4 |
| [12.5 Statistical learning theory](../05-statistical-learning-theory/README.md) | Margins, consistency, generalization bounds | L4 |

## [L1] The big idea

Ask one person how many sweets are in a jar and the guess may be far off. Average two hundred guesses and most of the errors cancel, as long as people do not copy each other. An **ensemble** does this with models: it combines many decision trees (12.8), each weak or unstable on its own, into one strong model. There are two ways to do it.

**Averaging: forests.** Grow many deep trees, each on a slightly different version of the data, and average their predictions. A deep tree fits well but changes a lot from sample to sample; the trees err in different directions, so averaging cancels much of the error. A **random forest** makes the trees differ even more: each split may only look at a few randomly chosen features. The trees do not depend on each other, so they can grow at the same time. In this chapter’s first example, single trees classify 91.5% of the test tumours correctly on average, averaged trees 93.0%, and a random forest 94.4%.

**Correcting: boosting.** Start with a crude model, look at its errors, train a small tree to predict them, and add a fraction of that tree to the model. Repeat a few hundred times. Each tree is too small to be good alone; the sum is not. **Gradient boosting** is the general recipe, and XGBoost, LightGBM and CatBoost are its best-known implementations. The trees must be built one after another, because each one needs the errors that the earlier ones left.

![A forest grows its trees side by side, boosting one after another. The two families of tree ensembles](images/1-a-forest-grows-its-trees-side.png)

*The two families of tree ensembles*

**Opposite problems, opposite risks.** A forest starts from trees that are too flexible and averages away their instability. Boosting starts from trees that are too simple and adds up their strengths. So adding trees never makes a forest overfit, while a boosted model starts to memorize when it runs too long and needs a validation set that says when to stop.

**What goes wrong most often.** The validation set has to look like the future. This chapter predicts which flights from New York arrive late. Split the flights at random and the model looks good: it ranks a late flight above a punctual one 79% of the time (this is the AUC of 12.4) and asks for 1,073 trees. But flights of the same hour share the same storm, and a random split puts them on both sides. Tested on days it has never seen, the same method gets 72% and stops at 103 trees. The choice of split moved the score far more than the choice of library.

**When to use them.** For data in tables (customers, transactions, sensors, claims), tree ensembles are the default: strong with little preparation, tolerant of missing values and odd scales. A random forest is the safe start; tuned boosting is often a little better. They are the wrong tool for images, sound and text, for trends that continue beyond the training data, and where a person must be able to read the whole model.

## [L2] Formal setup

**The model.** Training data are pairs (xᵢ, yᵢ), i = 1, …, n, as in 12.8. A tree ensemble predicts with a weighted sum of trees:

```math
F(x) = F_0 + \sum_{m=1}^{M} \beta_m f_m(x)
```

A forest grows its trees independently of each other and averages them: F₀ = 0 and every β is 1/M. Boosting grows each tree to improve on the sum of the ones before it.

**Bagging** (bootstrap aggregating; Breiman, 1996). For each tree, draw n rows from the training data with replacement, a **bootstrap sample**, and grow a deep tree on it. Predict with the average of the trees: of their leaf means for regression, of their class shares for classification.

**Random forest** (Breiman, 2001). Bagging with one change: at every split, the tree may only choose among m features, drawn at random anew for that split. scikit-learn’s default is m = √p for classification and m = p, which is plain bagging, for regression. Extremely randomized trees (Geurts, Ernst and Wehenkel, 2006) go one step further and also draw the thresholds at random, one per feature.

**Out-of-bag error.** A bootstrap sample misses about 37% of the rows (derivation 2). Averaging, for each row, only the trees that did not train on it gives every training row an honest prediction, and an error estimate without a validation set. Honest, that is, if the rows are independent of each other; the In practice section shows what happens when they are not.

**AdaBoost** (Freund and Schapire, 1997). Labels are yᵢ ∈ {−1, +1}, and every row has a weight wᵢ, at first 1/n. Round m fits a weak classifier h\_m to the weighted data and computes

```math
\varepsilon_m = \sum_{i:\, h_m(x_i) \ne y_i} w_i, \qquad
\alpha_m = \tfrac{1}{2} \log \frac{1 - \varepsilon_m}{\varepsilon_m}, \qquad
w_i \leftarrow \frac{w_i \, e^{-\alpha_m y_i h_m(x_i)}}{Z_m}
```

where Z\_m makes the weights sum to 1. Rows that h\_m gets wrong gain weight, the others lose it. The ensemble predicts the sign of the weighted vote Σ α\_m h\_m(x).

**Gradient boosting** (Friedman, 2001). Take any loss ℓ(y, F) that is differentiable in the prediction F, and start with the best constant F₀. In round m, compute for every row the gradient and the curvature of the loss at the current prediction,

```math
g_i = \frac{\partial \ell(y_i, F)}{\partial F}\bigg|_{F = F_{m-1}(x_i)}, \qquad
h_i = \frac{\partial^2 \ell(y_i, F)}{\partial F^2}\bigg|_{F = F_{m-1}(x_i)}
```

fit a small regression tree f\_m that points downhill, and take a short step, F\_m = F\_{m−1} + ν f\_m, where 0 < ν ≤ 1 is the **learning rate**.

| Loss | ℓ(y, F) | Gradient g | Curvature h | Start F₀ |
| --- | --- | --- | --- | --- |
| Squared error | (y − F)²/2 | F − y | 1 | the mean of y |
| Logistic: y ∈ {0, 1}, F is the log-odds, p = σ(F) | log(1 + e^F) − yF | p − y | p(1 − p) | the log-odds of the share of ones |

**The tree of one round** (Chen and Guestrin, 2016). Let G\_j and H\_j be the sums of g and h over the rows in leaf j. The tree minimizes a second-order approximation of the loss plus a price for size, over its T leaves and their values w\_j:

```math
\sum_{j=1}^{T} \Bigl[ G_j w_j + \tfrac{1}{2} (H_j + \lambda) \, w_j^2 \Bigr] + \gamma T
```

The best leaf value and the gain of a split are (derivation 5)

```math
w_j^* = -\frac{G_j}{H_j + \lambda}, \qquad
\text{gain} = \frac{1}{2} \left[ \frac{G_L^2}{H_L + \lambda} + \frac{G_R^2}{H_R + \lambda} - \frac{(G_L + G_R)^2}{H_L + H_R + \lambda} \right] - \gamma
```

For squared error with λ = γ = 0 this is the CART split and leaf mean of 12.8. XGBoost’s code drops the factor ½, so the gains it reports, and its `gamma`, are twice those of this formula.

**Stacking** (Wolpert, 1992). An ensemble need not be made of trees. Train several different models, then a small model that combines their predictions, often a logistic regression. The combiner has to learn from predictions for rows that the members were not trained on. Otherwise it trusts the member that overfits most.

**Library naming.** Defaults in parentheses, read from the installed versions.

| Idea | scikit-learn 1.10, histogram boosting | XGBoost 3.5 | LightGBM 4.7 | CatBoost 1.2 | This chapter’s code |
| --- | --- | --- | --- | --- | --- |
| Number of trees | `max_iter` (100) | `n_estimators` (100) | `n_estimators` (100) | `iterations` (1,000) | `n_trees` |
| Learning rate ν | `learning_rate` (0.1) | `learning_rate` (0.3) | `learning_rate` (0.1) | `learning_rate` (set from the data) | `learning_rate` |
| Tree size | `max_leaf_nodes` (31) | `max_depth` (6) | `num_leaves` (31) | `depth` (6), the same split across a level | `max_depth` |
| Smallest leaf | `min_samples_leaf` (20 rows) | `min_child_weight` (1, a sum of h) | `min_child_samples` (20 rows) | `min_data_in_leaf` (1 row) | both |
| Leaf penalty λ | `l2_regularization` (0) | `reg_lambda` (1) | `reg_lambda` (0) | `l2_leaf_reg` (3) | `reg_lambda` |
| Split price γ | — | `gamma` (0) | `min_split_gain` (0) | — | `gamma` |
| Share of rows per tree | — | `subsample` (1) | `subsample` (1), ignored unless `subsample_freq` > 0 | `subsample` (0.8) | `subsample` |
| Share of features | `max_features` (1), per split | `colsample_bynode`, `colsample_bylevel`, `colsample_bytree` (1) | `colsample_bytree` (1) | `rsm` (1) | `max_features` |
| Bins per feature | `max_bins` (255) | `max_bin` (256) | `max_bin` (255) | `border_count` (254) | 255 in Rust |
| Categories | category columns, grouped by gradient | category columns, one-hot splits since 3.5 | category columns, grouped by gradient | `cat_features`, ordered target statistics | — |
| Early stopping | `early_stopping`, `X_val`, `y_val` | `early_stopping_rounds`, `eval_set` | the `early_stopping` callback, `eval_X`, `eval_y` | `early_stopping_rounds`, `eval_set` | — |

The forest is `RandomForestClassifier(n_estimators=100, max_features="sqrt", min_samples_leaf=1)` in scikit-learn. XGBoost grows several trees per round with `num_parallel_tree`; its random-forest wrapper classes are deprecated since 3.4.

## [L2] Worked example

Five small calculations that a pencil can follow. `worked_example.py` in the [code bundle](code/) repeats them with exact fractions and checks steps 3 and 5 against scikit-learn and XGBoost.

**Step 1: a vote.** B classifiers are each right with probability p, independently of each other, and the majority decides. The chance that the majority is right:

| B | p = 0.51 | p = 0.60 | p = 0.70 |
| --- | --- | --- | --- |
| 1 | 0.5100 | 0.6000 | 0.7000 |
| 5 | 0.5187 | 0.6826 | 0.8369 |
| 25 | 0.5402 | 0.8462 | 0.9825 |
| 101 | 0.5799 | 0.9791 | 1.0000 |
| 1,001 | 0.7366 | 1.0000 | 1.0000 |

For B = 5 and p = 0.6, at least three must be right: 10 × 0.6³ × 0.4² + 5 × 0.6⁴ × 0.4 + 0.6⁵ = 0.6826. The catch is the word “independently”: classifiers trained on the same data make the same mistakes. Bootstrap samples and random features buy back some independence.

**Step 2: a bootstrap sample.** Draw six rows from six with replacement. A given row is missed with probability (5/6)⁶ = 0.3349, so a sample holds 66.5% of the rows on average. For 100 rows it is 63.4%, and the limit is 1 − 1/e = 63.2%.

**Step 3: three rounds of AdaBoost.** Eight points x = 1, …, 8 with labels + + − − − − + +. No single threshold separates them; the best stump makes two mistakes.

| Round | Stump | Mistakes | ε | Vote α | New weight of x = 1, 2 | of x = 3 to 6 | of x = 7, 8 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| start |  |  |  |  | 1/8 | 1/8 | 1/8 |
| 1 | + if x < 2.5 | 7, 8 | 1/4 | ½ log 3 = 0.5493 | 1/12 | 1/12 | 1/4 |
| 2 | + if x > 6.5 | 1, 2 | 1/6 | ½ log 5 = 0.8047 | 1/4 | 1/20 | 3/20 |
| 3 | always + | 3, 4, 5, 6 | 1/5 | ½ log 4 = 0.6931 | 5/32 | 1/8 | 3/32 |

After every round, the mistakes of the last stump hold exactly half of the new weight (after round 1, 2 × 1/4), so repeating that stump would be no better than a coin and the next one has to differ. The weighted votes:

| Points | Sum of votes | Prediction |
| --- | --- | --- |
| x = 1, 2 | 0.5493 − 0.8047 + 0.6931 = 0.4377 | + |
| x = 3 to 6 | −0.5493 − 0.8047 + 0.6931 = −0.6609 | − |
| x = 7, 8 | −0.5493 + 0.8047 + 0.6931 = 0.9486 | + |

Three stumps, none of them good, classify all eight points correctly. scikit-learn’s `AdaBoostClassifier` finds the same three votes and stores them doubled.

**Step 4: four rounds of gradient boosting.** The six points of 12.8, x = 1, …, 6 and y = 5, 6, 5, 10, 11, 12, with squared error, stumps and ν = ½. Start at the mean, F₀ = 49/6. For squared error the negative gradients are the residuals y − F: fit a stump to them as in 12.8, then add half of its leaf values.

| Tree | Split | Leaf values | F after the step | Sum of squared errors |
| --- | --- | --- | --- | --- |
| start |  |  | 8.17 for all | 50.83 |
| 1 | x < 3.5 | −2.8333, 2.8333 | 6.75, 6.75, 6.75, 9.58, 9.58, 9.58 | 14.71 |
| 2 | x < 3.5 | −1.4167, 1.4167 | 6.04, 6.04, 6.04, 10.29, 10.29, 10.29 | 5.68 |
| 3 | x < 4.5 | −0.6042, 1.2083 | 5.74, 5.74, 5.74, 9.99, 10.90, 10.90 | 2.39 |
| 4 | x < 5.5 | −0.2208, 1.1042 | 5.63, 5.63, 5.63, 9.88, 10.79, 11.45 | 1.29 |

The first two trees make the same split, because half of the step was left over; then attention moves to the finer structure on the right. A single stump with a full step reaches 2.67 at once (12.8). Half steps look wasteful on six clean points; on noisy data they are what keeps a sum of many trees from chasing the noise (Theory, result 4).

**Step 5: one second-order split.** The 14 students of 12.8: hours studied against passing, with the logistic loss and λ = 1. Start at p = ½, log-odds 0. A pass has g = p − 1 = −½, a fail g = p = ½, and every student has h = p(1 − p) = ¼. With 6 passes and 8 fails, G = 1 and H = 7/2. For the split studied < 3.5, the five students on the left all failed, so G\_L = 5/2 and H\_L = 5/4; on the right, G\_R = −3/2 and H\_R = 9/4:

```math
\text{gain} = \frac{1}{2} \left[ \frac{(5/2)^2}{5/4 + 1} + \frac{(3/2)^2}{9/4 + 1} - \frac{1^2}{7/2 + 1} \right]
= \frac{1}{2} \, [\, 2.7778 + 0.6923 - 0.2222 \,] = 1.6239
```

This is the best of the eight thresholds; the next, studied < 4.5, gains 1.4343. The leaf values are −(5/2)/(9/4) = −1.1111 and (3/2)/(13/4) = 0.4615, in log-odds, which is a chance of passing of 0.25 and 0.61 after a full step. The penalty matters in the small leaf: with λ = 0, five fails out of five would ask for −2. XGBoost finds the same split and the same leaves, and reports a gain of 3.2479, twice ours, because it leaves out the factor ½.

## [L2] Python

Four scripts turn the formal setup into code and check it against the libraries.

| Script | What it shows |
| --- | --- |
| `tree.py` | One regression tree on gradients and curvatures: the part that every ensemble here shares |
| `forest.py` | Bagging and random forests with their out-of-bag error, against scikit-learn |
| `gbdt.py` | Gradient boosting for two losses, against XGBoost and scikit-learn |
| `adaboost.py` | AdaBoost with stumps, its bound and its margins, against scikit-learn |

**The data.** Breast cancer (569 tumours, 30 measurements; 398 for training, 171 for testing) and diabetes (442 patients, 10 measurements, a score of disease progression), as in 12.8.

### One tree for every ensemble: `tree.py`

The tree takes a gradient g and a curvature h for every training point and maximizes the second-order gain of the formal setup. What goes in decides what comes out. With g = −y, h = 1 and λ = 0, a leaf predicts the mean of its targets: the CART tree that a forest needs. With case weights, g = −wy and h = w, it is AdaBoost’s stump. With the derivatives of a loss, it is XGBoost’s tree. As in 12.8, the scan sorts the node’s values once per feature and reads every split off running sums.

```python
"""One regression tree on gradient pairs: the building block of every ensemble in this chapter.

Each training point i carries a gradient g_i and a curvature h_i. A split is scored by the
second-order gain, and a leaf predicts -G / (H + lambda), where G and H are the leaf's sums.
With g = -y, h = 1 and lambda = 0 this is the CART regression tree of 12.8, and for labels
0 and 1 its splits are the Gini splits. Gains are compared in the precision of g, and ties are
broken as in XGBoost's exact method: the lowest feature index, then the highest threshold.
"""

from dataclasses import dataclass

import numpy as np

type Array = np.ndarray


@dataclass(frozen=True)
class Params:
    max_depth: int | None = None
    min_samples_leaf: int = 1
    min_child_weight: float = 0.0
    reg_lambda: float = 0.0
    gamma: float = 0.0
    max_features: int | None = None
    sklearn_rule: bool = False


class Tree:
    """Nodes in parallel lists; feature = -1 marks a leaf. A point goes left if x < threshold,
    with thresholds in single precision, as in XGBoost; with sklearn_rule it goes left if
    x <= threshold, with thresholds in double precision, as in scikit-learn."""

    def __init__(self, params: Params, rng: np.random.Generator | None = None) -> None:
        self.params = params
        self.rng = rng
        self.feature: list[int] = []
        self.threshold: list[float] = []
        self.left: list[int] = []
        self.right: list[int] = []
        self.value: list[float] = []
        self.gain: list[float] = []

    def fit(self, x: Array, g: Array, h: Array) -> "Tree":
        p, real = self.params, np.result_type(g, np.float32)
        x, g, h = x.astype(np.float32), g.astype(real), h.astype(real)
        stack = [(self._leaf(g, h), np.arange(len(x)), 0)]
        while stack:
            node, rows, depth = stack.pop()
            if p.max_depth is not None and depth >= p.max_depth:
                continue
            split = self._best_split(x[rows], g[rows], h[rows])
            if split is None:
                continue
            j, threshold, gain = split
            goes_left = x[rows, j] < threshold
            children = []
            for side in (rows[goes_left], rows[~goes_left]):
                children.append(self._leaf(g[side], h[side]))
                stack.append((children[-1], side, depth + 1))
            self.feature[node], self.threshold[node] = j, threshold
            self.left[node], self.right[node] = children
            self.gain[node] = gain
        return self

    def _leaf(self, g: Array, h: Array) -> int:
        big_g, big_h = g.sum(dtype=np.float64), h.sum(dtype=np.float64)
        self.feature.append(-1)
        self.threshold.append(0.0)
        self.left.append(-1)
        self.right.append(-1)
        self.value.append(float(-big_g / (big_h + self.params.reg_lambda)))
        self.gain.append(0.0)
        return len(self.feature) - 1

    def _best_split(
        self, x: Array, g: Array, h: Array
    ) -> tuple[int, float, float] | None:
        """The best split over all features, or over max_features random ones. If none of the
        drawn features can split the node, draw more, as scikit-learn does."""
        p = x.shape[1]
        if self.params.max_features is None or self.rng is None:
            return self._scan(x, g, h, np.arange(p))
        order, m = self.rng.permutation(p), self.params.max_features
        for start in range(0, p, m):
            split = self._scan(x, g, h, np.sort(order[start : start + m]))
            if split is not None:
                return split
        return None

    def _scan(
        self, x: Array, g: Array, h: Array, features: Array
    ) -> tuple[int, float, float] | None:
        """Sort each feature, then read every split off running sums from the right."""
        q, n = self.params, len(x)
        if n < 2 * q.min_samples_leaf:
            return None
        order = np.argsort(x[:, features], axis=0, kind="stable")[::-1]
        xs = np.take_along_axis(x[:, features], order, axis=0)
        g_right = np.cumsum(g[order], axis=0, dtype=np.float64)[:-1]
        h_right = np.cumsum(h[order], axis=0, dtype=np.float64)[:-1]
        big_g, big_h = g.sum(dtype=np.float64), h.sum(dtype=np.float64)
        g_left, h_left = big_g - g_right, big_h - h_right
        lam, real = q.reg_lambda, g.dtype.type
        parent = real(big_g**2 / (big_h + lam))
        with np.errstate(divide="ignore", invalid="ignore"):
            gain = g_left**2 / (h_left + lam) + g_right**2 / (h_right + lam) - parent
        n_right = np.arange(1, n)[:, None]
        allowed = (
            (xs[:-1] > xs[1:])
            & (h_left >= q.min_child_weight)
            & (h_right >= q.min_child_weight)
            & (n_right >= q.min_samples_leaf)
            & (n - n_right >= q.min_samples_leaf)
        )
        gain = np.where(allowed, gain, -np.inf).astype(real)
        rows = gain.argmax(axis=0)
        k = int(gain[rows, np.arange(len(features))].argmax())
        i, best = rows[k], float(gain[rows[k], k])
        if best <= max(2 * q.gamma, float(np.finfo(real).eps) * abs(float(parent))):
            return None
        high, low = xs[i, k], xs[i + 1, k]
        if q.sklearn_rule:
            threshold = float(low) / 2 + float(high) / 2
        else:
            middle = np.float32(0.5) * (low + high)
            threshold = float(high if middle == low else middle)
        return int(features[k]), threshold, best / 2

    def apply(self, x: Array) -> Array:
        """The leaf that each row reaches."""
        feature, threshold = np.array(self.feature), np.array(self.threshold)
        left, right = np.array(self.left), np.array(self.right)
        x, node = x.astype(np.float32), np.zeros(len(x), dtype=int)
        while (inner := np.flatnonzero(feature[node] >= 0)).size:
            at = node[inner]
            v, t = x[inner, feature[at]], threshold[at]
            goes_left = v <= t if self.params.sklearn_rule else v < t
            node[inner] = np.where(goes_left, left[at], right[at])
        return node

    def predict(self, x: Array) -> Array:
        return np.array(self.value)[self.apply(x)]

    @property
    def n_leaves(self) -> int:
        return self.feature.count(-1)
```

### Bagging and random forests: `forest.py`

A forest is a loop around the tree: draw a bootstrap sample, grow, and remember which rows the sample missed. Those rows give the out-of-bag estimate.

```python
"""Bagging and random forests from scratch on top of tree.py, checked against scikit-learn,
with the out-of-bag error as trees are added."""

from collections.abc import Iterator

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

from tree import Array, Params, Tree


class Forest:
    """Fully grown trees on bootstrap samples; each split sees max_features random features.
    With max_features equal to the number of columns this is bagging. Labels are 0 and 1."""

    def __init__(self, n_trees: int, max_features: int, seed: int) -> None:
        self.n_trees, self.max_features, self.seed = n_trees, max_features, seed

    def fit(self, x: Array, y: Array) -> "Forest":
        n, rng = len(x), np.random.default_rng(self.seed)
        params = Params(max_features=self.max_features)
        self.trees: list[Tree] = []
        self.missed: list[Array] = []  # for each tree, the rows its sample did not draw
        for _ in range(self.n_trees):
            rows = rng.integers(0, n, n)
            self.trees.append(Tree(params, rng).fit(x[rows], -y[rows], np.ones(n)))
            self.missed.append(np.setdiff1d(np.arange(n), rows))
        return self

    def predict_proba(self, x: Array) -> Array:
        """The mean of the trees' leaf shares: the forest's estimate of P(y = 1)."""
        return np.mean([tree.predict(x) for tree in self.trees], axis=0)

    def staged_out_of_bag(self, x: Array) -> Iterator[Array]:
        """After each tree, every training row's mean prediction by the trees that did not
        train on it; NaN while there is none."""
        votes, counts = np.zeros(len(x)), np.zeros(len(x))
        for tree, rows in zip(self.trees, self.missed, strict=True):
            votes[rows] += tree.predict(x[rows])
            counts[rows] += 1
            yield np.divide(
                votes, counts, out=np.full(len(x), np.nan), where=counts > 0
            )


def accuracy(score: Array, y: Array) -> float:
    """Over the rows that have a score."""
    known = ~np.isnan(score)
    return float(np.mean((score[known] > 0.5) == y[known]))


def summary(values: list[float]) -> str:
    return f"{np.mean(values):.4f} (sd {np.std(values):.4f})"


if __name__ == "__main__":
    x, y = load_breast_cancer(return_X_y=True)
    xt, xv, yt, yv = train_test_split(x, y, test_size=0.3, random_state=0, stratify=y)
    seeds, p = range(10), x.shape[1]
    print(f"breast cancer: {len(xt)} training and {len(xv)} test tumours, {p} features")

    print("\n1. The tree learner with g = -y and h = 1 is CART with Gini")
    tree = Tree(Params()).fit(xt, -yt, np.ones(len(xt)))
    sk = DecisionTreeClassifier(random_state=0).fit(xt, yt)
    print(f"   leaves: ours {tree.n_leaves}, scikit-learn {sk.get_n_leaves()}")
    print(f"   root: feature {tree.feature[0]} at {tree.threshold[0]:.2f}", end="")
    print(f", scikit-learn {sk.tree_.feature[0]} at {sk.tree_.threshold[0]:.2f}")

    print("\n2. 200 trees, 10 seeds: accuracy, mean (standard deviation)")
    print("                                        test              out of bag")
    for name, m in (("bagging, 30 features", p), ("forest, 5 features", 5)):
        results: dict[str, list[float]] = {
            "test": [],
            "oob": [],
            "sk": [],
            "sk oob": [],
        }
        for seed in seeds:
            ours = Forest(200, m, seed).fit(xt, yt)
            *_, out_of_bag = ours.staged_out_of_bag(xt)
            results["test"].append(accuracy(ours.predict_proba(xv), yv))
            results["oob"].append(accuracy(out_of_bag, yt))
            theirs = RandomForestClassifier(
                200, max_features=m, oob_score=True, random_state=seed
            ).fit(xt, yt)
            results["sk"].append(float(theirs.score(xv, yv)))
            results["sk oob"].append(float(theirs.oob_score_))
        print(f"   {name:21s} ours           {summary(results['test'])}", end="")
        print(f"   {summary(results['oob'])}")
        print(f"   {'':21s} scikit-learn   {summary(results['sk'])}", end="")
        print(f"   {summary(results['sk oob'])}")
    one = [
        DecisionTreeClassifier(random_state=s).fit(xt, yt).score(xv, yv) for s in seeds
    ]
    print(f"   {'one tree':21s} scikit-learn   {summary(one)}")

    print("\n3. Errors as trees are added (forest of part 2, seed 0)")
    print("   trees   rows never out of bag   out-of-bag error   test error")
    forest = Forest(400, 5, 0).fit(xt, yt)
    votes = np.zeros(len(xv))
    for b, out_of_bag in enumerate(forest.staged_out_of_bag(xt), 1):
        votes += forest.trees[b - 1].predict(xv)
        if b in (1, 5, 10, 25, 50, 100, 200, 400):
            print(
                f"   {b:5d}   {np.isnan(out_of_bag).sum():21d}"
                f"   {1 - accuracy(out_of_bag, yt):16.4f}   {1 - accuracy(votes / b, yv):10.4f}"
            )
```

Output (about 45 seconds, most of it the 40 forests from scratch):

```text
breast cancer: 398 training and 171 test tumours, 30 features

1. The tree learner with g = -y and h = 1 is CART with Gini
   leaves: ours 16, scikit-learn 16
   root: feature 22 at 106.10, scikit-learn 22 at 106.10

2. 200 trees, 10 seeds: accuracy, mean (standard deviation)
                                        test              out of bag
   bagging, 30 features  ours           0.9298 (sd 0.0069)   0.9482 (sd 0.0030)
                         scikit-learn   0.9281 (sd 0.0046)   0.9540 (sd 0.0028)
   forest, 5 features    ours           0.9439 (sd 0.0047)   0.9636 (sd 0.0032)
                         scikit-learn   0.9444 (sd 0.0047)   0.9646 (sd 0.0048)
   one tree              scikit-learn   0.9146 (sd 0.0099)

3. Errors as trees are added (forest of part 2, seed 0)
   trees   rows never out of bag   out-of-bag error   test error
       1                     250             0.0743       0.1053
       5                      35             0.0634       0.0760
      10                       3             0.0608       0.0585
      25                       0             0.0377       0.0585
      50                       0             0.0377       0.0526
     100                       0             0.0402       0.0643
     200                       0             0.0327       0.0643
     400                       0             0.0377       0.0643
```

**Reading it.**

- **The same tree, the same forest.** `tree.py` grows as many leaves as scikit-learn and splits the root in the same place, and the two forests agree within their spread over seeds. Out of bag, scikit-learn’s bagging is 0.006 ahead. Ties explain part of that: between equally good splits, scikit-learn picks at random and `tree.py` always takes the first feature (12.8), which leaves its bagged trees a little more alike.
- **Averaging helps, and random features help again.** One tree is right on 91.5% of the test tumours, 200 bagged trees on 93.0%, a forest with 5 features per split on 94.4%. All ten seeds share one test set of 171 tumours, though, and the last step is worth two or three of them, so read it as a hint rather than a proof.
- **The out-of-bag error needs no test set, only enough trees.** After one tree, 250 of the 398 training rows (63%) have no out-of-bag prediction, because they were in its sample. After 25 trees every row has one, and the estimate settles between 3.3% and 4.0%. The test error settles at 5.3% to 6.4%; with 171 test tumours that is about 1.3 standard errors away.

### Gradient boosting: `gbdt.py`

`Loss` holds what a loss must supply: the best constant, the derivatives, and its mean. `Booster` is the loop of the formal setup. With `newton_splits` it chooses splits by the second-order gain, as XGBoost does. Without, the gradient alone chooses them and the curvature only sets the leaf values, as in Friedman (2001) and scikit-learn’s `GradientBoosting`.

```python
"""Gradient boosting from scratch on top of tree.py. With second-order splits it reproduces
XGBoost's exact method; with first-order splits, scikit-learn's GradientBoosting."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass

import numpy as np
import xgboost as xgb
from sklearn.datasets import load_breast_cancer, load_diabetes
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.model_selection import KFold, train_test_split

from tree import Array, Params, Tree


@dataclass(frozen=True)
class Loss:
    """The best constant, the gradient and curvature in the margin f, and the mean loss."""

    start: Callable[[Array], float]
    derivatives: Callable[[Array, Array], tuple[Array, Array]]
    mean: Callable[[Array, Array], float]


def sigmoid(f: Array) -> Array:
    return 1 / (1 + np.exp(-f))


SQUARED = Loss(
    start=lambda y: float(y.mean()),
    derivatives=lambda y, f: (f - y, np.ones_like(f)),
    mean=lambda y, f: float(np.mean((y - f) ** 2) / 2),
)
LOGISTIC = Loss(
    start=lambda y: float(np.log(y.mean() / (1 - y.mean()))),
    derivatives=lambda y, f: (sigmoid(f) - y, sigmoid(f) * (1 - sigmoid(f))),
    mean=lambda y, f: float(np.mean(np.logaddexp(0, f) - y * f)),
)


class Booster:
    """F_m = F_{m-1} + learning_rate * tree_m, where tree_m is fitted to the derivatives of
    the loss at F_{m-1}. With newton_splits=False the splits use the gradient alone and only
    the leaf values use the curvature (Friedman, 2001)."""

    def __init__(
        self,
        loss: Loss,
        n_trees: int,
        learning_rate: float,
        params: Params,
        start: float | None = None,
        subsample: float = 1.0,
        newton_splits: bool = True,
        seed: int = 0,
    ) -> None:
        self.loss, self.n_trees, self.learning_rate = loss, n_trees, learning_rate
        self.params, self.start, self.subsample = params, start, subsample
        self.newton_splits, self.seed = newton_splits, seed

    def fit(self, x: Array, y: Array) -> "Booster":
        n, rng = len(x), np.random.default_rng(self.seed)
        self.base = self.loss.start(y) if self.start is None else self.start
        self.trees: list[Tree] = []
        f = np.full(n, self.base, dtype=np.float32)
        for _ in range(self.n_trees):
            g, h = self.loss.derivatives(y.astype(np.float32), f)
            rows = np.arange(n)
            if self.subsample < 1:
                rows = rng.permutation(n)[: int(self.subsample * n)]
            if self.newton_splits:
                tree = Tree(self.params, rng).fit(x[rows], g[rows], h[rows])
            else:
                tree = Tree(self.params, rng).fit(x[rows], g[rows], np.ones(len(rows)))
                leaf, size = tree.apply(x[rows]), len(tree.value)
                big_g = np.bincount(leaf, g[rows], minlength=size)
                big_h = np.bincount(leaf, h[rows], minlength=size)
                tree.value = list(
                    np.where(big_h > 0, -big_g / np.maximum(big_h, 1e-150), 0)
                )
            f = f + np.float32(self.learning_rate) * tree.predict(x).astype(np.float32)
            self.trees.append(tree)
        return self

    def staged(self, x: Array) -> Iterator[Array]:
        """The margin after 0, 1, 2, ... trees."""
        f = np.full(len(x), self.base, dtype=np.float32)
        yield f
        for tree in self.trees:
            f = f + np.float32(self.learning_rate) * tree.predict(x).astype(np.float32)
            yield f

    def predict(self, x: Array) -> Array:
        *_, f = self.staged(x)
        return f


if __name__ == "__main__":
    x, y = load_breast_cancer(return_X_y=True)
    xt, xv, yt, yv = train_test_split(x, y, test_size=0.3, random_state=0, stratify=y)
    xd, yd = load_diabetes(return_X_y=True)
    dt, dv, zt, zv = train_test_split(xd, yd, test_size=0.3, random_state=0)

    print("1. Second-order boosting against XGBoost, tree_method='exact' (100 trees)")
    print("   data            depth  rate   leaves: ours  XGBoost   largest difference")
    for depth, rate in ((3, 0.1), (6, 0.3)):
        params = Params(max_depth=depth, reg_lambda=1.0, min_child_weight=1.0)
        shared = {"n_estimators": 100, "max_depth": depth, "learning_rate": rate}
        ours = Booster(LOGISTIC, 100, rate, params, start=0.0).fit(xt, yt)
        theirs = xgb.XGBClassifier(tree_method="exact", base_score=0.5, **shared)
        margin = theirs.fit(xt, yt).predict(xv, output_margin=True)
        leaves = theirs.get_booster().trees_to_dataframe()["Feature"].eq("Leaf").sum()
        gap = np.abs(ours.predict(xv) - margin).max()
        n_leaves = sum(t.n_leaves for t in ours.trees)
        print(
            f"   breast cancer   {depth:5d}  {rate:4.1f}   {n_leaves:12d}  {leaves:7d}"
            f"   {gap:.1e} (margin)"
        )
        ours = Booster(SQUARED, 100, rate, params).fit(dt, zt)
        reg = xgb.XGBRegressor(tree_method="exact", base_score=zt.mean(), **shared)
        pred = reg.fit(dt, zt).predict(dv)
        leaves = reg.get_booster().trees_to_dataframe()["Feature"].eq("Leaf").sum()
        gap = np.abs(ours.predict(dv) - pred).max()
        n_leaves = sum(t.n_leaves for t in ours.trees)
        print(
            f"   diabetes        {depth:5d}  {rate:4.1f}   {n_leaves:12d}  {leaves:7d}"
            f"   {gap:.1e} (prediction, about 150)"
        )

    print("\n2. First-order splits against scikit-learn's GradientBoosting (100 trees)")
    sk = GradientBoostingRegressor(min_samples_leaf=10, random_state=0).fit(dt, zt)
    print(
        "   diabetes, leaves of at least 10 patients: largest difference in prediction"
    )
    for rule in (False, True):
        params = Params(max_depth=3, min_samples_leaf=10, sklearn_rule=rule)
        ours = Booster(SQUARED, 100, 0.1, params, newton_splits=False).fit(dt, zt)
        train_gap = np.abs(ours.predict(dt) - sk.predict(dt)).max()
        gap = np.abs(ours.predict(dv) - sk.predict(dv))
        name = "x <= threshold goes left" if rule else "x < threshold goes left "
        print(
            f"     {name}: training {train_gap:.1e}, test {gap.max():.1e}"
            f" ({np.sum(gap > 0.01)} of {len(zv)} patients differ)"
        )
    params = Params(max_depth=3, sklearn_rule=True)
    ours = Booster(LOGISTIC, 100, 0.1, params, newton_splits=False).fit(xt, yt)
    clf = GradientBoostingClassifier(random_state=0).fit(xt, yt)
    train_gap = np.abs(ours.predict(xt) - clf.decision_function(xt)).max()
    a, b = ours.predict(xv), clf.decision_function(xv)
    print(
        f"   breast cancer, log loss: training margins differ by at most {train_gap:.1e},"
        f"\n     test log loss {LOGISTIC.mean(yv, a):.4f} and {LOGISTIC.mean(yv, b):.4f},"
        f" same class on {np.sum((a > 0) == (b > 0))}/{len(yv)}"
    )

    print("\n3. How many trees? Diabetes, depth 3, 10-fold CV: RMSE after m trees")
    marks = (0, 10, 25, 50, 100, 200, 400)
    print("   learning rate " + "".join(f"  m={m:<4d}" for m in marks) + "   best")
    for rate in (0.3, 0.1, 0.03):
        errors = []
        for train, test in KFold(10, shuffle=True, random_state=0).split(xd):
            params = Params(max_depth=3, reg_lambda=1.0)
            fit = Booster(SQUARED, 400, rate, params).fit(xd[train], yd[train])
            errors.append([np.mean((yd[test] - f) ** 2) for f in fit.staged(xd[test])])
        rmse = np.sqrt(np.mean(errors, axis=0))
        best = int(rmse.argmin())
        cells = "".join(f"  {rmse[m]:6.2f}" for m in marks)
        print(f"   {rate:13.2f} {cells}   {rmse[best]:.2f} at m={best}")
```

Output (about 30 seconds):

```text
1. Second-order boosting against XGBoost, tree_method='exact' (100 trees)
   data            depth  rate   leaves: ours  XGBoost   largest difference
   breast cancer       3   0.1            510      510   9.5e-07 (margin)
   diabetes            3   0.1            739      739   0.0e+00 (prediction, about 150)
   breast cancer       6   0.3            316      316   2.9e-06 (margin)
   diabetes            6   0.3           3312     3312   0.0e+00 (prediction, about 150)

2. First-order splits against scikit-learn's GradientBoosting (100 trees)
   diabetes, leaves of at least 10 patients: largest difference in prediction
     x < threshold goes left : training 9.9e-05, test 3.0e+00 (5 of 133 patients differ)
     x <= threshold goes left: training 9.9e-05, test 1.2e-04 (0 of 133 patients differ)
   breast cancer, log loss: training margins differ by at most 3.7e-06,
     test log loss 0.1931 and 0.1864, same class on 169/171

3. How many trees? Diabetes, depth 3, 10-fold CV: RMSE after m trees
   learning rate   m=0     m=10    m=25    m=50    m=100   m=200   m=400    best
            0.30    77.10   57.27   57.77   60.14   62.78   65.07   66.05   57.27 at m=10
            0.10    77.10   60.34   56.98   57.12   58.35   60.32   62.71   56.83 at m=30
            0.03    77.10   69.42   62.61   58.31   56.83   57.31   58.82   56.72 at m=129
```

**Reading it.**

- **XGBoost, reproduced.** The trees have the same number of leaves in all four settings. The predictions for diabetes are identical, and the margins for breast cancer agree to the rounding of single precision.
- **A comparison sign can matter more than a formula.** Against scikit-learn, the training predictions agree to 10⁻⁴, yet five test patients differ by up to 3 points. Each has a value that lies exactly on a threshold: XGBoost’s rule, x < t, sends it right, scikit-learn’s, x ≤ t, left. With scikit-learn’s rule the difference is gone. Remember this when you move a model between systems.
- **Ties return with full depth-3 trees on breast cancer.** The training margins agree, but two of 171 test tumours change class, because scikit-learn breaks ties between features at random.
- **The learning rate sets the number of trees.** Rates of 0.3, 0.1 and 0.03 do best with 10, 30 and 129 trees, and the smaller rates end slightly lower. Past its best point every curve climbs again; after 400 trees the error is back at 66.1, 62.7 and 58.8, so a small step overfits later and more slowly.

### AdaBoost: `adaboost.py`

```python
"""AdaBoost with stumps from scratch, checked against scikit-learn: the training error, its
bound, the test error and the margins, round by round."""

import csv
from collections.abc import Iterator

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import AdaBoostClassifier
from sklearn.model_selection import train_test_split

from tree import Array, Params, Tree


class AdaBoost:
    """Labels are -1 and +1. Each round fits a stump to the weighted data, gives it the vote
    alpha = log((1 - e) / e) / 2, and multiplies the weights of its mistakes by (1 - e) / e."""

    def __init__(self, n_rounds: int) -> None:
        self.n_rounds = n_rounds

    def fit(self, x: Array, y: Array) -> "AdaBoost":
        w = np.full(len(x), 1 / len(x))
        self.stumps: list[Tree] = []
        self.errors: list[float] = []
        self.alphas: list[float] = []
        for _ in range(self.n_rounds):
            stump = Tree(Params(max_depth=1, sklearn_rule=True)).fit(x, -w * y, w)
            wrong = np.sign(stump.predict(x)) != y
            e = float(w[wrong].sum())
            self.stumps.append(stump)
            self.errors.append(e)
            self.alphas.append(float(np.log((1 - e) / e) / 2))
            w = np.where(wrong, w / (2 * e), w / (2 * (1 - e)))
        return self

    def staged(self, x: Array) -> Iterator[Array]:
        """The weighted vote after 1, 2, ... rounds, divided by the total weight: a margin
        in [-1, 1] when multiplied by the label."""
        votes, total = np.zeros(len(x)), 0.0
        for stump, alpha in zip(self.stumps, self.alphas, strict=True):
            votes, total = votes + alpha * np.sign(stump.predict(x)), total + alpha
            yield votes / total


if __name__ == "__main__":
    x, labels = load_breast_cancer(return_X_y=True)
    y = 2 * labels - 1
    xt, xv, yt, yv = train_test_split(x, y, test_size=0.3, random_state=0, stratify=y)
    rounds = 200
    model = AdaBoost(rounds).fit(xt, yt)

    sk = AdaBoostClassifier(n_estimators=rounds, random_state=0).fit(xt, yt)
    weights = np.array(sk.estimator_weights_) / 2
    same = int(np.sum(np.isclose(weights, model.alphas, atol=1e-6)))
    print(f"1. Against scikit-learn's AdaBoostClassifier, {rounds} stumps")
    print(
        f"   votes that agree to 1e-6: {same} of {rounds} (scikit-learn's are doubled)"
    )
    print(f"   first three: {', '.join(f'{a:.4f}' for a in model.alphas[:3])}")

    print(
        "\n2. Round by round: errors in %, the bound of the training error, margins y f(x)"
    )
    print(
        "   rounds   weighted   training     bound   test    smallest   10th percentile"
    )
    bound = np.cumprod(
        2 * np.sqrt(np.array(model.errors) * (1 - np.array(model.errors)))
    )
    rows = []
    stages = zip(model.staged(xt), model.staged(xv), strict=True)
    for m, (ft, fv) in enumerate(stages, 1):
        train, test = np.mean(np.sign(ft) != yt), np.mean(np.sign(fv) != yv)
        margins = yt * ft
        rows.append((m, 100 * train, 100 * min(bound[m - 1], 1.0), 100 * test))
        if m in (1, 2, 5, 10, 20, 50, 100, 200):
            print(
                f"   {m:6d}   {100 * model.errors[m - 1]:8.2f}   {100 * train:8.2f}"
                f"   {100 * bound[m - 1]:7.2g}   {100 * test:4.2f}"
                f"   {margins.min():9.3f}   {np.quantile(margins, 0.1):15.3f}"
            )
    with open("adaboost.csv", "w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["round", "training_error", "bound", "test_error"])
        writer.writerows([(m, *(round(v, 4) for v in r)) for m, *r in rows])
```

Output (about 2 seconds):

```text
1. Against scikit-learn's AdaBoostClassifier, 200 stumps
   votes that agree to 1e-6: 200 of 200 (scikit-learn's are doubled)
   first three: 1.3102, 1.0569, 0.7935

2. Round by round: errors in %, the bound of the training error, margins y f(x)
   rounds   weighted   training     bound   test    smallest   10th percentile
        1       6.78       6.78        50   11.11      -1.000             1.000
        2      10.78       6.78        31   11.11      -1.000             0.107
        5      22.57       2.76        16   7.02      -0.366             0.248
       10      25.55       2.26       8.8   5.85      -0.158             0.235
       20      28.58       0.25       4.3   6.43      -0.069             0.217
       50      34.37       0.00      0.59   5.85       0.066             0.203
      100      30.57       0.00     0.043   5.85       0.113             0.175
      200      35.52       0.00   0.00037   4.09       0.134             0.170
```

**Reading it.**

- **All 200 votes match scikit-learn’s**, which are doubled, a convention that changes no prediction.
- **Poor classifiers make a good vote.** The first stump is wrong on 6.8% of the weight, the 200th on 35.5%. The weights concentrate on the hard tumours, so each new stump does little better than a coin on them. Their vote makes its last mistake on the training data in round 31.
- **The bound falls exponentially,** from 50% after one round to 0.59% after 50, always above the training error (Theory, result 3).
- **The test error does not rise when the training error reaches zero.** It is 5.85% at round 50, the same at round 100, and 4.09% at round 200, 7 tumours instead of 10. Meanwhile the margins go on growing: the smallest one, 0.066 at round 50, has doubled by round 200.

![The training error reaches zero, and the test error keeps falling. adaboost.csv from adaboost.py · 398 training and 171 test tumours · one test tumour is 0.58%](images/2-the-training-error-reaches-zero-and.png)

*adaboost.csv from adaboost.py · 398 training and 171 test tumours · one test tumour is 0.58%*

## [L3] Derivations

Six derivations: why averaging helps and where it stops, what a bootstrap sample holds, where AdaBoost’s votes come from, why boosting is gradient descent, the gain that XGBoost maximizes, and why averaging the target by category leaks.

### 1. The variance of an average

Let f₁, …, f\_B be trees grown by the same random recipe. At a point x they have the same variance σ² and the same pairwise correlation ρ. The variance of a sum is the sum of all covariances: B variances, and B(B − 1) ordered pairs with covariance ρσ². So

```math
\mathop{\mathrm{Var}}\Bigl( \frac{1}{B} \sum_{b=1}^{B} f_b(x) \Bigr)
= \frac{B \sigma^2 + B(B-1) \rho \sigma^2}{B^2}
= \rho \sigma^2 + \frac{1 - \rho}{B} \, \sigma^2
```

The expected value of the average is that of one tree, so the bias does not change. More trees shrink only the second term; the first is a floor. Given the training set D, the trees of a forest are independent draws, so the covariance of two of them is

```math
\rho \sigma^2 = \mathop{\mathrm{Var}}_D \bigl( \mathbb{E}[f(x) \mid D] \bigr)
```

The floor is therefore the variance, over training sets, of the forest with infinitely many trees, and ρ is never negative. Offering each split only m random features lowers ρ, because two trees can no longer both start with the same strong feature. The price is a worse single tree, with more bias and more variance of its own, so m is a compromise and worth tuning.

### 2. What a bootstrap sample holds

A row escapes all n draws with probability

```math
\Bigl(1 - \frac{1}{n}\Bigr)^{n} \longrightarrow e^{-1} \approx 0.368
```

because n log(1 − 1/n) = −1 − 1/(2n) − … tends to −1. Each tree sees about 63% of the distinct rows, and each row is out of bag for about 37% of the trees. With 200 trees, the out-of-bag prediction of a row is thus the vote of about 74 trees, a smaller forest than the full one: the out-of-bag error is slightly pessimistic for few trees and fair for many. A row is never out of bag in B trees with probability 0.632^B, which is 1% for 10 trees.

### 3. AdaBoost minimizes the exponential loss

Take the loss ℓ(y, F) = e^{−yF} with y = ±1, and add one term αh, h(x) = ±1, to the current sum F. Write wᵢ for the normalized values of e^{−yᵢF(xᵢ)}. Since yᵢh(xᵢ) is 1 on correct rows and −1 on mistakes, the new loss is proportional to

```math
\sum_i w_i \, e^{-\alpha y_i h(x_i)} = (1 - \varepsilon) \, e^{-\alpha} + \varepsilon \, e^{\alpha}
```

For any α > 0 this is smallest for the classifier h with the smallest weighted error ε. Setting the derivative in α to zero gives e^{2α} = (1 − ε)/ε, that is, α = ½ log((1 − ε)/ε), and the weights of the next round are wᵢe^{−αyᵢh(xᵢ)}, renormalized. That is AdaBoost, line by line. At the optimum the sum equals 2√(ε(1 − ε)), which returns in theory result 2.

Friedman, Hastie and Tibshirani (2000) gave this reading, and with it an interpretation of the output: the exponential loss is minimized by F(x) = ½ log(P(y = 1 | x)/P(y = −1 | x)), half the log-odds. The loss also shows the weak spot. A badly misclassified point has y F far below zero and costs e^{|F|}, where the logistic loss charges only about |F|, so a few wrong labels can dominate the sum.

### 4. Boosting is gradient descent on the predictions

The training loss depends on F only through the n numbers F(x₁), …, F(xₙ). Gradient descent on these numbers would replace F(xᵢ) by F(xᵢ) − νgᵢ. That lowers the training loss but says nothing about a new x. So replace the steepest direction by the tree that comes closest to it:

```math
f_m = \arg\min_{f} \sum_{i=1}^{n} \bigl( -g_i - f(x_i) \bigr)^2, \qquad
F_m = F_{m-1} + \nu f_m
```

Boosting is gradient descent in the space of functions, with a regression tree as the projection of each step onto functions we can evaluate anywhere (Mason et al., 1999; Friedman, 2001). For squared error −g is the residual, as in step 4 of the worked example. For any other loss, only the targets change; the tree learner stays the same.

Once the tree has fixed the regions, each leaf can take its own best step: the w that minimizes the loss of its rows. That is the mean residual for squared error, the median residual for absolute error, and for the logistic loss one Newton step, Σ(yᵢ − pᵢ)/Σpᵢ(1 − pᵢ). This is Friedman’s algorithm and scikit-learn’s `GradientBoostingClassifier`.

### 5. The second-order gain

XGBoost uses the curvature to choose the splits as well. Expand the loss to second order in the new tree’s value at each row:

```math
\sum_i \ell\bigl(y_i, F(x_i) + f(x_i)\bigr) \approx
\sum_i \Bigl[ \ell\bigl(y_i, F(x_i)\bigr) + g_i f(x_i) + \tfrac{1}{2} h_i f(x_i)^2 \Bigr]
```

The first term does not depend on f. A tree gives all rows of leaf j the same value w\_j, so the sum can be taken leaf by leaf. With the penalty ½λΣw\_j² + γT, this is the objective of the formal setup, one parabola per leaf. Its derivative G\_j + (H\_j + λ)w\_j vanishes at w\_j\* = −G\_j/(H\_j + λ), where the leaf contributes −½G\_j²/(H\_j + λ). Splitting a leaf replaces one such term by two and adds one leaf to the price γT; the drop in the objective is the gain.

Two special cases explain the settings. For squared error, h = 1 and H counts rows, so with λ = 0 the gain is half the drop in the sum of squared errors: CART. For the logistic loss, h = p(1 − p) is tiny where the model is already sure, so such rows hardly count; that is why `min_child_weight` limits the curvature in a leaf rather than its rows.

The split search needs only running sums of g and h, so the sorted scan and the histograms of 12.8 carry over unchanged. Missing values cost one more scan: put their sums on the right, then on the left, and keep the better side as the split’s default direction.

### 6. Why averaging the target by category leaks

A tempting encoding replaces category c by the mean target of its n\_c training rows. Suppose the category has nothing to do with y. The encoded value of a training row still contains the row’s own label, with weight 1/n\_c, so

```math
\mathop{\mathrm{Cov}}(y_i, s_c) = \frac{\mathop{\mathrm{Var}}(y)}{n_c} \gt 0,
\qquad s_c = \frac{1}{n_c} \sum_{k:\, c_k = c} y_k
```

while for a new row the covariance is zero. In the extreme case of one row per category, the encoded column is the label itself: one split fits the training data perfectly and predicts nothing. Prokhorenkova et al. (2018) call the resulting difference between training and prediction a **prediction shift**. There are two cures.

- **Cross-fitting.** Split the training rows into folds and encode each row from the folds it is not in. New rows use the mean over all training rows.
- **Ordered target statistics**, CatBoost’s way. Put the training rows in random order and encode each one from the rows before it, with a prior P of weight a so that the first ones are defined:

```math
s_i = \frac{\sum_{k \text{ before } i,\; c_k = c_i} y_k + a P}{\#\{k \text{ before } i : c_k = c_i\} + a}
```

The row’s own label never enters. Early rows get noisy values, so CatBoost works with several random orders.

Splitting directly on groups of categories (12.8, derivation 6) has a quieter version of the same problem: the grouping is chosen from the labels of the very rows it splits, and with thousands of categories some grouping always looks good. LightGBM tempers it with smoothing and an extra penalty; XGBoost 3.5 made one-hot splits, which separate one category at a time, its default. The In practice section measures all of these on one column.

## [L3] In practice

One real question for every model: will this flight arrive at least 15 minutes late? The prediction matters less here than the method: how to split the data, which of a library’s many settings earn their time, and what to do with a category that has thousands of values.

### The data: `flights.py`

nycflights13 (CC0) holds all 336,776 departures from New York’s three airports in 2013, with the weather at departure and the aircraft’s record. 327,346 of the flights arrived, 24.5% of them 15 minutes or more after schedule. A model may use only what is known before the aircraft leaves the gate: the timetable, the route, the carrier, the weather and the aircraft. The departure delay would make the question easy, and the answer useless.

Flights of the same day share their weather and their disruptions, so they are not independent. That decides how to split the data, and it is why the standard errors below count days, not flights, as the units.

```python
"""The flights data of the In practice section: every 2013 departure from New York's three
airports (nycflights13, CC0), with the weather at departure and the aircraft's record.

The question, asked before the aircraft leaves the gate: will the flight arrive 15 minutes or
more after its scheduled time?
"""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

NUMERIC = [
    "weekday", "sched_dep", "sched_arr", "distance", "temp", "dewp", "humid", "wind_dir",
    "wind_speed", "wind_gust", "precip", "pressure", "visib", "built", "seats",
]  # fmt: skip
CATEGORICAL = ["carrier", "origin", "dest"]
FEATURES = NUMERIC + CATEGORICAL

type Array = np.ndarray
type Masks = tuple[Array, Array, Array]  # training, validation and test flights


def load() -> pd.DataFrame:
    """One row per flight that arrived, in time order. The package's own loader needs
    pkg_resources, which setuptools has dropped, so read its files directly."""
    spec = importlib.util.find_spec("nycflights13")
    if spec is None or not spec.submodule_search_locations:
        raise SystemExit("pip install nycflights13==0.0.3")
    folder = Path(spec.submodule_search_locations[0]) / "data"
    flights = pd.read_csv(folder / "flights.csv.zip")
    weather = pd.read_csv(folder / "weather.csv")
    planes = pd.read_csv(folder / "planes.csv")
    flights = flights[flights["arr_delay"].notna()]
    flights = flights.merge(
        weather.drop(columns=["year", "month", "day", "hour"]),
        on=["origin", "time_hour"],
        how="left",
    ).merge(
        planes[["tailnum", "year", "seats"]].rename(columns={"year": "built"}),
        on="tailnum",
        how="left",
    )
    date = pd.to_datetime(flights[["year", "month", "day"]])
    flights["weekday"] = date.dt.day_of_week
    flights["day"] = date.dt.day_of_year
    for name in ("sched_dep", "sched_arr"):
        clock = flights[f"{name}_time"]
        flights[name] = clock // 100 * 60 + clock % 100
    for name in CATEGORICAL:
        flights[name] = flights[name].astype("category")
    flights["late"] = (flights["arr_delay"] >= 15).astype(int)
    return flights.sort_values(
        ["time_hour", "origin"], kind="stable", ignore_index=True
    )


def by_random_rows(flights: pd.DataFrame, seed: int = 0) -> Masks:
    """60% of the flights for training, 20% for validation, 20% for testing."""
    u = np.random.default_rng(seed).random(len(flights))
    return u < 0.6, (u >= 0.6) & (u < 0.8), u >= 0.8


def by_time(flights: pd.DataFrame) -> Masks:
    """Train on January to August, validate on September and October, test on the rest."""
    month = flights["month"].to_numpy()
    return month <= 8, (month == 9) | (month == 10), month >= 11


def by_day(flights: pd.DataFrame, seed: int = 0) -> list[Masks]:
    """Five folds of whole days: each fold tests once, validates once, trains three times."""
    fold = np.random.default_rng(seed).permutation(np.arange(367) % 5)[flights["day"]]
    masks = []
    for k in range(5):
        test, valid = fold == k, fold == (k + 1) % 5
        masks.append((~test & ~valid, valid, test))
    return masks


def daily_loss(flights: pd.DataFrame, p: Array) -> Array:
    """The log loss of the predictions p, summed over the flights of each day."""
    y = flights["late"].to_numpy()
    loss = -np.where(y == 1, np.log(p), np.log1p(-p))
    return np.bincount(flights["day"], loss, minlength=367)


def mean_and_error(totals: Array, counts: Array) -> tuple[float, float]:
    """The mean per flight of daily totals, and its standard error with days, not flights,
    as the independent units."""
    n = counts.sum()
    mean = totals.sum() / n
    return float(mean), float(np.sqrt(np.sum((totals - counts * mean) ** 2)) / n)
```

### Seven questions: `practice.py`

Each question is one function. Unless it says otherwise, a model trains on three fifths of the days, stops on one fifth and is tested on the last, five times over, so that every flight is predicted once by a model that has not seen its day. The boosters keep their defaults, except a learning rate of 0.1 everywhere and early stopping after 50 rounds without progress. The forest’s leaf size of 20 is the one setting that was tuned, on an earlier split.

CatBoost has no wheels for Python 3.15 yet, so `catboost_flights.py` runs the same folds on Python 3.14 and saves its results for this script.

```python
"""Tree ensembles in practice, on 327,346 flights: how the split decides the score, seven
models on the same folds, how many trees, which knobs matter, a category with 4,037
values, weights for the rare class, and what the model uses."""

import csv
import json
import time
from collections.abc import Callable
from copy import copy
from dataclasses import dataclass
from typing import Any

import lightgbm as lgb
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.compose import make_column_transformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, roc_auc_score
from sklearn.model_selection import KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, TargetEncoder
from sklearn.tree import DecisionTreeClassifier

from flights import (
    CATEGORICAL,
    FEATURES,
    NUMERIC,
    Array,
    Masks,
    by_day,
    by_random_rows,
    by_time,
    daily_loss,
    load,
    mean_and_error,
)

type Fit = Callable[[Masks], tuple[Array, float]]  # test predictions, number of trees

flights = load()
y = flights["late"].to_numpy()
x = flights[FEATURES]
codes = x.assign(**{c: x[c].cat.codes for c in CATEGORICAL}).to_numpy(np.float32)
per_day = np.bincount(flights["day"], minlength=367)
folds = by_day(flights)


def xgboost(x: pd.DataFrame, **changes: Any) -> Fit:
    """XGBoost's defaults, but learning rate 0.1 and early stopping on validation days."""

    def fit(masks: Masks) -> tuple[Array, float]:
        train, valid, test = masks
        settings = {"n_estimators": 5000, "learning_rate": 0.1, "n_jobs": 2} | changes
        model = xgb.XGBClassifier(early_stopping_rounds=50, **settings)
        model.fit(x[train], y[train], eval_set=[(x[valid], y[valid])], verbose=False)
        return model.predict_proba(x[test])[:, 1], model.best_iteration + 1

    return fit


def lightgbm(x: pd.DataFrame) -> Fit:
    def fit(masks: Masks) -> tuple[Array, float]:
        train, valid, test = masks
        model = lgb.LGBMClassifier(n_estimators=5000, n_jobs=2, verbose=-1)
        stop = lgb.early_stopping(50, verbose=False)
        held_out = {"eval_X": x[valid], "eval_y": y[valid]}
        model.fit(x[train], y[train], callbacks=[stop], **held_out)
        return np.asarray(model.predict_proba(x[test]))[:, 1], model.best_iteration_

    return fit


def histogram_boosting(masks: Masks) -> tuple[Array, float]:
    train, valid, test = masks
    model = HistGradientBoostingClassifier(
        max_iter=5000, early_stopping=True, n_iter_no_change=50, random_state=0
    )
    model.fit(x[train], y[train], X_val=x[valid], y_val=y[valid])
    return model.predict_proba(x[test])[:, 1], model.n_iter_


def grow_forest(train: Array) -> RandomForestClassifier:
    model = RandomForestClassifier(
        200,
        min_samples_leaf=20,
        categorical_features=[name in CATEGORICAL for name in FEATURES],
        oob_score=True,
        n_jobs=2,
        random_state=0,
    )
    return model.fit(codes[train], y[train])


def forest(masks: Masks) -> tuple[Array, float]:
    return grow_forest(masks[0]).predict_proba(codes[masks[2]])[:, 1], 200


def one_tree(masks: Masks) -> tuple[Array, float]:
    model = DecisionTreeClassifier(
        min_samples_leaf=1000,
        categorical_features=[name in CATEGORICAL for name in FEATURES],
        random_state=0,
    ).fit(codes[masks[0]], y[masks[0]])
    return model.predict_proba(codes[masks[2]])[:, 1], 1


def logistic(masks: Masks) -> tuple[Array, float]:
    numbers = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler())
    groups = OneHotEncoder(handle_unknown="ignore", min_frequency=20)
    columns = make_column_transformer((numbers, NUMERIC), (groups, CATEGORICAL))
    model = make_pipeline(columns, LogisticRegression(max_iter=1000))
    model.fit(x[masks[0]], y[masks[0]])
    return model.predict_proba(x[masks[2]])[:, 1], 0


def constant(masks: Masks) -> tuple[Array, float]:
    return np.full(masks[2].sum(), y[masks[0]].mean()), 0


@dataclass
class Result:
    """Log loss summed by day, AUC, and trees and seconds per fold."""

    daily: Array
    auc: float
    trees: float
    seconds: float

    def against(self, reference: "Result") -> str:
        """The difference in mean log loss, with its standard error over days."""
        gap = np.subtract(self.daily, reference.daily)
        return "{:+.4f} ({:.4f})".format(*mean_and_error(gap, per_day))


def cross_validate(fit: Fit) -> Result:
    """Predict every flight by the fold that tests it."""
    p, trees, start = np.empty(len(y)), [], time.perf_counter()
    for masks in folds:
        p[masks[2]], n = fit(masks)
        trees.append(n)
    seconds = (time.perf_counter() - start) / len(folds)
    auc = float(roc_auc_score(y, p))
    return Result(daily_loss(flights, p), auc, float(np.mean(trees)), seconds)


def the_split_decides(bagged: RandomForestClassifier) -> None:
    print(
        "\n1. The split decides the score (XGBoost, early stopping on the validation part)"
    )
    print("   validation and test on   trees   test log loss   constant   test AUC")
    for name, masks in (
        ("random rows", by_random_rows(flights)),
        ("other days", folds[0]),
        ("later months", by_time(flights)),
    ):
        p, n = xgboost(x)(masks)
        truth = y[masks[2]]
        print(
            f"   {name:22s}   {n:5.0f}   {log_loss(truth, p):13.4f}"
            f"   {log_loss(truth, constant(masks)[0]):8.4f}   {roc_auc_score(truth, p):8.4f}"
        )
    train, _, test = folds[0]
    oob = roc_auc_score(y[train], bagged.oob_decision_function_[:, 1])
    unseen = roc_auc_score(y[test], bagged.predict_proba(codes[test])[:, 1])
    print(f"   random forest: out-of-bag AUC {oob:.4f}, AUC on other days {unseen:.4f}")


def seven_models() -> dict[str, Result]:
    print("\n2. Seven models, five folds of days; a positive difference is worse")
    print(
        "   model                    log loss   against XGBoost      AUC   trees   s/fold"
    )
    base = cross_validate(xgboost(x))
    results = {
        "XGBoost": base,
        "LightGBM": cross_validate(lightgbm(x)),
        "scikit-learn histogram": cross_validate(histogram_boosting),
        "CatBoost (own script)": catboost["18 features"],
        "random forest, leaves 20": cross_validate(forest),
        "one tree, leaves 1,000": cross_validate(one_tree),
        "logistic regression": cross_validate(logistic),
    }
    for name, r in results.items():
        print(
            f"   {name:24s}   {np.sum(r.daily) / len(y):6.4f}   {r.against(base):>16s}"
            f"   {r.auc:6.4f}   {r.trees:5.0f}   {r.seconds:6.1f}"
        )
    flat = cross_validate(constant)
    print(f"   {'the training share':24s}   {flat.daily.sum() / len(y):6.4f}", end="")
    print(f"   {flat.against(base):>16s}")
    return results


def number_of_trees(bagged: RandomForestClassifier) -> None:
    print("\n3. How many trees? Test log loss on fold 1 after m trees")
    marks = (1, 3, 10, 30, 100, 300, 1000)
    train, _, test = folds[0]
    curves: dict[str, dict[int, float]] = {}
    for rate in (0.3, 0.1, 0.03):
        model = xgb.XGBClassifier(n_estimators=1000, learning_rate=rate, n_jobs=2)
        model.fit(x[train], y[train], eval_set=[(x[test], y[test])], verbose=False)
        losses = model.evals_result()["validation_0"]["logloss"]
        curves[f"boosting, rate {rate}"] = dict(enumerate(losses, 1))
    trees = {*np.geomspace(1, 200, 25).round().astype(int).tolist(), *marks[:5]}
    curves["random forest"] = {}
    for m in sorted(trees):
        part = copy(bagged)
        part.estimators_ = bagged.estimators_[:m]
        share = part.predict_proba(codes[test])[:, 1]
        curves["random forest"][m] = float(log_loss(y[test], share))
    print(" " * 24 + "".join(f"{m:>9,}" for m in marks) + "   lowest")
    for name, curve in curves.items():
        cells = "".join(f"{curve[m]:9.4f}" if m in curve else " " * 9 for m in marks)
        lowest = min(curve, key=curve.__getitem__)
        print(f"   {name:21s}{cells}   {curve[lowest]:.4f} at {lowest}")
    steps = np.geomspace(1, 1000, 60).round().astype(int).tolist()
    with open("trees_curve.csv", "w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["trees", "model", "log_loss"])
        for name, curve in curves.items():
            kept = sorted(curve if name == "random forest" else {*steps})
            writer.writerows([(m, name, f"{curve[m]:.5f}") for m in kept])


def one_knob_at_a_time(base: Result) -> None:
    print("\n4. One knob at a time, five folds, against the XGBoost of part 2")
    knobs: tuple[dict[str, float], ...] = (
        {"learning_rate": 0.3},
        {"learning_rate": 0.03},
        {"max_depth": 3},
        {"max_depth": 10},
        {"min_child_weight": 100},
        {"reg_lambda": 100},
        {"subsample": 0.5},
        {"colsample_bynode": 0.3},
    )
    for knob in knobs:
        r = cross_validate(xgboost(x, **knob))
        name = ", ".join(f"{k}={v}" for k, v in knob.items())
        print(f"   {name:22s}   {r.against(base):>16s}   {r.trees:4.0f} trees")


def late_share(cross_fitted: bool) -> Fit:
    """XGBoost with the aircraft replaced by its share of late flights on the training
    days: from all of them, or, cross-fitted, from the four fifths that do not hold the
    flight being encoded."""

    def fit(masks: Masks) -> tuple[Array, float]:
        train, tail = masks[0], flights[["tailnum"]]
        encoder = TargetEncoder(
            smooth=1e-9, cv=KFold(5, shuffle=True, random_state=0), target_type="binary"
        )
        inside = np.asarray(encoder.fit_transform(tail[train], y[train]))[:, 0]
        share = np.asarray(encoder.transform(tail))[:, 0]
        if cross_fitted:
            share[train] = inside
        return xgboost(x.assign(tailnum=share))(masks)

    return fit


def the_aircraft(results: dict[str, Result]) -> None:
    print("\n5. Adding the aircraft, a category with 4,037 values, in seven ways;")
    print("   each against the same library without it")
    tail = flights["tailnum"].astype("category")
    wide = x.assign(tailnum=tail)
    ways: dict[str, Fit] = {
        "XGBoost, one-hot splits (default)": xgboost(wide),
        "XGBoost, partition splits": xgboost(wide, max_cat_to_onehot=2),
        "XGBoost, integer codes": xgboost(x.assign(tailnum=tail.cat.codes)),
        "XGBoost, share of late flights": late_share(cross_fitted=False),
        "XGBoost, that share, cross-fitted": late_share(cross_fitted=True),
        "LightGBM, its own grouping": lightgbm(wide),
    }
    for name, way in ways.items():
        r = cross_validate(way)
        without = results[name.split(",")[0]]
        print(f"   {name:33s}   {r.against(without):>16s}   {r.trees:4.0f} trees")
    r = catboost["and tailnum"]
    print(f"   {'CatBoost, ordered statistics':33s}", end="")
    print(f"   {r.against(catboost['18 features']):>16s}   {r.trees:4.0f} trees")


def rare_class_weights() -> None:
    print("\n6. Weighting the late flights (fold 1)")
    truth = y[folds[0][2]]
    for weight in (1.0, float((y == 0).sum() / (y == 1).sum())):
        p, n = xgboost(x, scale_pos_weight=weight)(folds[0])
        print(
            f"   scale_pos_weight {weight:.2f}: {n:3.0f} trees,"
            f" AUC {roc_auc_score(truth, p):.4f}, log loss {log_loss(truth, p):.4f},"
            f" mean prediction {p.mean():.3f} (late: {truth.mean():.3f})"
        )


def what_the_model_uses() -> None:
    print(
        "\n7. What the model uses (fold 1): share of gain, share of |SHAP|, and the rise"
    )
    print("   of the test log loss when the feature is shuffled")
    train, valid, test = folds[0]
    model = xgb.XGBClassifier(
        n_estimators=5000, learning_rate=0.1, early_stopping_rounds=50, n_jobs=2
    )
    model.fit(x[train], y[train], eval_set=[(x[valid], y[valid])], verbose=False)
    booster, sample, truth = model.get_booster(), x[test], y[test]
    shap = booster.predict(
        xgb.DMatrix(sample),
        pred_contribs=True,
        iteration_range=(0, model.best_iteration + 1),
    )
    margin = model.predict(sample, output_margin=True)
    print(
        f"   SHAP values sum to the margin within {abs(shap.sum(1) - margin).max():.1e}"
    )
    size = np.abs(shap[:, :-1]).mean(axis=0)
    gain = pd.Series(booster.get_score(importance_type="total_gain"))
    loss = log_loss(truth, model.predict_proba(sample)[:, 1])
    shuffle = np.random.default_rng(0).permutation(len(sample))
    print("   feature       gain   |SHAP|   shuffled")
    for j in np.argsort(-size)[:8]:
        name = FEATURES[j]
        mixed = sample.assign(**{name: sample[name].array[shuffle]})
        rise = log_loss(truth, model.predict_proba(mixed)[:, 1]) - loss
        print(
            f"   {name:10s}  {gain[name] / gain.sum():6.3f}   {size[j] / size.sum():6.3f}"
            f"   {rise:+8.4f}"
        )


if __name__ == "__main__":
    print(
        f"{len(y):,} flights, {y.mean():.1%} late; {len(NUMERIC)} numeric features, ",
        end="",
    )
    print(", ".join(f"{c} ({x[c].nunique()})" for c in CATEGORICAL))
    with open("catboost_flights.json") as file:
        catboost = {name: Result(**r) for name, r in json.load(file).items()}
    fold_1_forest = grow_forest(folds[0][0])
    the_split_decides(fold_1_forest)
    models = seven_models()
    number_of_trees(fold_1_forest)
    one_knob_at_a_time(models["XGBoost"])
    the_aircraft(models)
    rare_class_weights()
    what_the_model_uses()
```

Output (about 13 minutes on two cores):

```text
327,346 flights, 24.5% late; 15 numeric features, carrier (16), origin (3), dest (104)

1. The split decides the score (XGBoost, early stopping on the validation part)
   validation and test on   trees   test log loss   constant   test AUC
   random rows               1073          0.4455     0.5571     0.7861
   other days                 103          0.5038     0.5693     0.7219
   later months                88          0.5256     0.5714     0.6884
   random forest: out-of-bag AUC 0.7732, AUC on other days 0.7209

2. Seven models, five folds of days; a positive difference is worse
   model                    log loss   against XGBoost      AUC   trees   s/fold
   XGBoost                    0.4959   +0.0000 (0.0000)   0.7189     108      3.0
   LightGBM                   0.4949   -0.0010 (0.0006)   0.7207      83      2.3
   scikit-learn histogram     0.4947   -0.0012 (0.0006)   0.7223     130      2.2
   CatBoost (own script)      0.4957   -0.0002 (0.0008)   0.7178     187     25.0
   random forest, leaves 20   0.4940   -0.0020 (0.0010)   0.7228     200     43.4
   one tree, leaves 1,000     0.5162   +0.0203 (0.0019)   0.6868       1      1.3
   logistic regression        0.5109   +0.0150 (0.0025)   0.6937       0      3.5
   the training share         0.5573   +0.0613 (0.0049)

3. How many trees? Test log loss on fold 1 after m trees
                                1        3       10       30      100      300    1,000   lowest
   boosting, rate 0.3      0.5447   0.5265   0.5121   0.5081   0.5128   0.5291   0.5721   0.5074 at 42
   boosting, rate 0.1      0.5597   0.5459   0.5228   0.5086   0.5039   0.5057   0.5187   0.5034 at 120
   boosting, rate 0.03     0.5663   0.5608   0.5464   0.5260   0.5090   0.5027   0.5048   0.5019 at 474
   random forest           1.6957   0.6074   0.5201   0.5089   0.5056                     0.5052 at 200

4. One knob at a time, five folds, against the XGBoost of part 2
   learning_rate=0.3        +0.0040 (0.0007)     24 trees
   learning_rate=0.03       -0.0004 (0.0003)    379 trees
   max_depth=3              -0.0007 (0.0009)    292 trees
   max_depth=10             +0.0048 (0.0009)     48 trees
   min_child_weight=100     +0.0002 (0.0005)    100 trees
   reg_lambda=100           -0.0000 (0.0006)    182 trees
   subsample=0.5            +0.0000 (0.0006)     95 trees
   colsample_bynode=0.3     -0.0016 (0.0007)    141 trees

5. Adding the aircraft, a category with 4,037 values, in seven ways;
   each against the same library without it
   XGBoost, one-hot splits (default)   -0.0003 (0.0004)    115 trees
   XGBoost, partition splits           +0.0082 (0.0010)     40 trees
   XGBoost, integer codes              -0.0001 (0.0004)    113 trees
   XGBoost, share of late flights      +0.0099 (0.0008)     84 trees
   XGBoost, that share, cross-fitted   -0.0002 (0.0004)    122 trees
   LightGBM, its own grouping          +0.0051 (0.0007)     42 trees
   CatBoost, ordered statistics        +0.0001 (0.0005)    167 trees

6. Weighting the late flights (fold 1)
   scale_pos_weight 1.00: 103 trees, AUC 0.7219, log loss 0.5038, mean prediction 0.243 (late: 0.255)
   scale_pos_weight 3.09: 603 trees, AUC 0.7094, log loss 0.5854, mean prediction 0.415 (late: 0.255)

7. What the model uses (fold 1): share of gain, share of |SHAP|, and the rise
   of the test log loss when the feature is shuffled
   SHAP values sum to the margin within 2.6e-06
   feature       gain   |SHAP|   shuffled
   sched_dep    0.176    0.249    +0.0717
   pressure     0.142    0.121    +0.0179
   humid        0.123    0.118    +0.0149
   carrier      0.065    0.113    +0.0133
   dewp         0.107    0.075    +0.0109
   weekday      0.073    0.058    +0.0068
   temp         0.084    0.054    +0.0063
   distance     0.029    0.034    +0.0027
```

**Reading it.**

- **The split matters more than the model.** On random rows, XGBoost keeps improving for 1,073 trees and reaches an AUC of 0.786. On days it has never seen, it stops after 103 and reaches 0.722. The difference is memory: pressure, temperature and dew point together identify a day, and the model remembers how late that day ran. In service every day is new, so 0.722 is the honest number. The out-of-bag score of the forest leaks in the same way, 0.773 against 0.721. Later months are harder still, 0.688, because the season changes too.
- **The boosting libraries tie.** They lie within 0.0012 of each other in log loss, one or two standard errors. (scikit-learn’s 130 trees include the 50 rounds of patience, which it keeps; the others drop them.) The forest is 0.0020 ahead of XGBoost, about two standard errors, with the one setting that was tuned here and at 14 times the training time. Logistic regression is 0.015 behind, seven times as far, and still collects three quarters of what XGBoost gains over the constant. One tree does worse than the straight line.
- **Boosting has a best number of trees; a forest only flattens.** At rate 0.1 the loss bottoms out at 120 trees and climbs to 0.519 at 1,000. At rate 0.3, 1,000 trees give 0.572, worse than the constant (0.569). Each step down in the rate lowers and flattens the minimum a little, for about three to four times the trees. The forest passes 0.51 with 30 trees and gains 0.0004 from the second hundred. The curves use the test days to show the shape; to choose a number of trees, use validation days, as part 2 does.
- **Few knobs earn their time.** With early stopping, a rate of 0.3 and a depth of 10 hurt, by 0.004 to 0.005. Drawing 30% of the features at every split helps by 0.0016, a little over two standard errors. Everything else is within noise, and half the rows per tree (stochastic gradient boosting; Friedman, 2002) loses nothing.
- **An aircraft’s registration adds nothing, and can cost a lot.** The careful encodings all end within 0.0003 of the model without it. The plain share of late flights per aircraft costs 0.0099, a sixth of everything the model knows, because every training row contributes to its own encoding (derivation 6). XGBoost’s partition splits (+0.0082) and LightGBM’s grouping (+0.0051) leak more quietly: they choose the grouping of thousands of aircraft on the labels it then predicts.
- **Class weights broke a good model.** Weighting late flights by 3.09, the ratio of the classes, pushes the mean prediction to 0.415 when 25.5% are late. The log loss ends above that of the constant. Early stopping watches the same distorted probabilities and stops at 603 trees instead of 103, so the ranking suffers too: the AUC falls from 0.722 to 0.709. Train on the data as they are, and put the costs into the threshold (12.4).
- **Three importances, three answers.** The scheduled departure time comes first in all of them: delays build up over the day. By gain, pressure is almost as important; shuffled on new days, it matters a quarter as much. Gain counts what helped on the training days, and pressure is good at recognizing those. For the question “what helps on new days?”, only the last column is an answer.

![Boosting has a best number of trees; a forest only flattens. trees_curve.csv from practice.py · flights, fold 1 · trained on three fifths of the days, scored on days not used in training · up to 1,000 trees, forest 200](images/3-boosting-has-a-best-number-of.png)

*trees\_curve.csv from practice.py · flights, fold 1 · trained on three fifths of the days, scored on days not used in training · up to 1,000 trees, forest 200*

### Different models together: `stacking.py`

Different models make partly different mistakes, so they can be averaged as well. The script collects predictions from models that never saw the flight’s day, averages them, and then stacks them: a logistic regression on the members’ log-odds, fitted on four folds and tested on the fifth.

```python
"""Averaging and stacking different models of the flights. Every prediction comes from a model
that never saw the flight's day; the combiner learns from the predictions of the other folds."""

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from flights import Array, daily_loss, mean_and_error
from practice import (
    Fit,
    flights,
    folds,
    forest,
    histogram_boosting,
    lightgbm,
    logistic,
    per_day,
    x,
    xgboost,
    y,
)

members: dict[str, Fit] = {
    "XGBoost": xgboost(x),
    "LightGBM": lightgbm(x),
    "scikit-learn histogram": histogram_boosting,
    "random forest": forest,
    "logistic regression": logistic,
}
predictions = {name: np.empty(len(y)) for name in members}
for masks in folds:
    for name, fit in members.items():
        predictions[name][masks[2]] = fit(masks)[0]
log_odds = np.column_stack([np.log(p / (1 - p)) for p in predictions.values()])


def average(*names: str) -> Array:
    """The mean of the members' probabilities."""
    return np.mean([predictions[name] for name in names], axis=0)


def stack() -> tuple[Array, Array]:
    """A logistic regression on the members' log-odds, fitted without the test fold; its
    predictions and its mean weights."""
    combined, weights = np.empty(len(y)), []
    for _, _, test in folds:
        model = LogisticRegression().fit(log_odds[~test], y[~test])
        combined[test] = model.predict_proba(log_odds[test])[:, 1]
        weights.append(model.coef_[0])
    return combined, np.mean(weights, axis=0)


reference = daily_loss(flights, predictions["XGBoost"])


def report(name: str, p: Array) -> None:
    loss = daily_loss(flights, p)
    gap, error = mean_and_error(loss - reference, per_day)
    print(
        f"   {name:34s}   {loss.sum() / len(y):.4f}   {gap:+.4f} ({error:.4f})"
        f"   {roc_auc_score(y, p):.4f}"
    )


print(
    "1. Members and combinations, five folds of days; a negative difference is better"
)
print("   model                                log loss   against XGBoost      AUC")
for name, p in predictions.items():
    report(name, p)
report("mean of XGBoost and LightGBM", average("XGBoost", "LightGBM"))
report("mean of XGBoost and random forest", average("XGBoost", "random forest"))
report("mean of all five", average(*members))
stacked, weights = stack()
report("stacked", stacked)

print("\n2. How alike are the members? Correlation of their log-odds with XGBoost's,")
print("   and the weight that the combiner gives each of them")
for j, name in enumerate(members):
    alike = np.corrcoef(log_odds[:, 0], log_odds[:, j])[0, 1]
    print(f"   {name:22s}   {alike:.3f}   {weights[j]:+.2f}")
```

Output (about 5 minutes on two cores):

```text
1. Members and combinations, five folds of days; a negative difference is better
   model                                log loss   against XGBoost      AUC
   XGBoost                              0.4959   +0.0000 (0.0000)   0.7189
   LightGBM                             0.4949   -0.0010 (0.0006)   0.7207
   scikit-learn histogram               0.4947   -0.0012 (0.0006)   0.7223
   random forest                        0.4940   -0.0020 (0.0010)   0.7228
   logistic regression                  0.5109   +0.0150 (0.0025)   0.6937
   mean of XGBoost and LightGBM         0.4938   -0.0021 (0.0003)   0.7222
   mean of XGBoost and random forest    0.4926   -0.0033 (0.0005)   0.7246
   mean of all five                     0.4922   -0.0038 (0.0007)   0.7249
   stacked                              0.4922   -0.0037 (0.0007)   0.7253

2. How alike are the members? Correlation of their log-odds with XGBoost's,
   and the weight that the combiner gives each of them
   XGBoost                  1.000   +0.15
   LightGBM                 0.953   +0.01
   scikit-learn histogram   0.948   +0.34
   random forest            0.922   +0.43
   logistic regression      0.785   +0.11
```

**Reading it.**

- **Averaging different models beat every knob.** The mean of XGBoost and the forest improves on XGBoost by 0.0033, twice as much as the best single setting did. The mean of all five gains 0.0038, although logistic regression alone is far behind.
- **Difference counts, not only quality.** The mean of two boosters, whose log-odds correlate at 0.95, is better than either. This is the variance formula again, with models in place of trees.
- **The plain mean is as good as the stacked model.** The combiner spreads its weight over several similar members and ends at the same loss. Stacking pays when the members differ a lot in quality. The plain mean is the baseline it has to beat.
- **Count the cost.** Five models have to be trained, monitored and explained. Here they add 6% to what one model gains over the constant.

### Common mistakes

1. **Splitting rows that come in groups.** Hold out whole days, customers or machines. A random split and the forest’s out-of-bag score both overstated the AUC here, by 0.05 to 0.06.
2. **Choosing the number of trees on the test data.** Stop on a validation part, and use the test part once.
3. **Adding boosting rounds to be on the safe side.** That is safe for a forest only.
4. **Encoding a category with its own targets.** Cross-fit instead. scikit-learn’s `TargetEncoder.fit_transform` does so for the training rows; `fit` followed by `transform` on the same rows does not.
5. **Trusting native categorical splits with thousands of values.** Compare them with one-hot splits, and with the model without the column.
6. **Weighting classes when you need probabilities.** Train on the data as they are and move the threshold.
7. **Treating 0.001 as progress.** Compute the standard error over the independent units, here days, before you believe a difference.
8. **Reading gain as importance on new data.** Shuffle features on held-out groups. Correlated features hide each other: shuffle one, and its twin still carries the signal.
9. **Setting LightGBM’s `subsample` alone.** It does nothing until `subsample_freq` is above 0.
10. **Expecting a trend to continue.** An ensemble is as flat outside the training range as a single tree (12.8). Model the trend first, and boost the residuals.

## [L3–L4] Rust

Two crates. `ensembles-rs` has no dependencies: random forests grown on several threads, with an out-of-bag score, and second-order gradient boosting on histograms, which reproduces XGBoost’s exact method to the last bit when every value has its own bin. `ensembles-ext` tries two published crates against it, and reads an XGBoost model from its JSON file, so that a model trained in Python can answer from a Rust service. Both read the files that `export_for_rust.py` writes.

| Crate | Version | Role here |
| --- | --- | --- |
| `ensembles-rs` | this chapter | Forests and boosting, 6 tests, timings |
| linfa, linfa-ensemble, linfa-trees | 0.9.0 | Random forests built on linfa’s decision trees |
| perpetual | 2.6.2 | Gradient boosting with one `budget` in place of a learning rate and a number of trees |
| ndarray, rand | 0.16, 0.8 | The versions that linfa 0.9.0 needs |
| serde\_json | 1 | Reads XGBoost’s model format |

### The library

`lib.rs` holds what both ensembles share: the training matrix, stored by columns because trees read one feature at a time, the tree, and the scoring of many rows. The scoring moves 64 rows down a tree together, one level at a time. That makes the processor wait less for the next node, and it is about twice as fast as following one row at a time.

```rust
//! Tree ensembles from scratch: random forests grown in parallel (`forest`), and gradient
//! boosting with second-order gains on histograms (`boosting`). This file holds what they
//! share: the training matrix, the tree and a small random number generator.

pub mod boosting;
pub mod forest;

/// Features stored column by column, the order in which trees read them during training.
pub struct Matrix {
    pub rows: usize,
    pub cols: usize,
    values: Vec<f32>,
}

impl Matrix {
    /// From values stored row by row.
    pub fn from_rows(values: &[f32], cols: usize) -> Self {
        assert!(cols > 0 && values.len().is_multiple_of(cols));
        let columns = (0..cols).flat_map(|j| values[j..].iter().step_by(cols).copied());
        Self {
            rows: values.len() / cols,
            cols,
            values: columns.collect(),
        }
    }

    pub fn column(&self, j: usize) -> &[f32] {
        &self.values[j * self.rows..(j + 1) * self.rows]
    }
}

/// An inner node sends a row to node `left` if its value is below the threshold, and to
/// node `left + 1` otherwise. A leaf has `left == 0`, because the root is nobody's child.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Node {
    pub feature: u32,
    pub left: u32,
    pub threshold: f32,
    /// where a missing value (NaN) goes
    pub missing_left: bool,
    /// the prediction, if this is a leaf
    pub value: f32,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Tree {
    pub nodes: Vec<Node>,
}

impl Tree {
    fn single_leaf(value: f32) -> Self {
        let leaf = Node {
            value,
            ..Node::default()
        };
        Self { nodes: vec![leaf] }
    }

    /// Turn leaf k into an inner node with two new leaves; returns the index of the left one.
    fn split(&mut self, k: usize, feature: usize, threshold: f32, missing_left: bool) -> usize {
        let left = self.nodes.len();
        self.nodes.extend([Node::default(); 2]);
        self.nodes[k] = Node {
            feature: feature as u32,
            left: left as u32,
            threshold,
            missing_left,
            value: self.nodes[k].value,
        };
        left
    }

    /// The leaf value for a row whose feature j is `get(j)`.
    fn walk(&self, get: impl Fn(usize) -> f32) -> f32 {
        let mut node = &self.nodes[0];
        while node.left != 0 {
            let v = get(node.feature as usize);
            let goes_left = (v < node.threshold) | (node.missing_left & v.is_nan());
            node = &self.nodes[node.left as usize + usize::from(!goes_left)];
        }
        node.value
    }

    pub fn value(&self, row: &[f32]) -> f32 {
        self.walk(|j| row[j])
    }

    pub fn leaves(&self) -> usize {
        self.nodes.iter().filter(|node| node.left == 0).count()
    }
}

/// Add the trees' predictions for many rows to `out`. Every tree moves a block of rows down
/// one level at a time, so the processor can work on several rows at once instead of
/// waiting for the next node of a single row.
fn add_predictions(trees: &[Tree], rows: &[f32], cols: usize, out: &mut [f32]) {
    const BLOCK: usize = 64;
    for (out, rows) in out.chunks_mut(BLOCK).zip(rows.chunks(BLOCK * cols)) {
        for tree in trees {
            let mut at = [0u32; BLOCK];
            let mut moving = true;
            while moving {
                moving = false;
                for (at, row) in at.iter_mut().zip(rows.chunks_exact(cols)) {
                    let node = &tree.nodes[*at as usize];
                    let v = row[node.feature as usize];
                    let goes_left = (v < node.threshold) | (node.missing_left & v.is_nan());
                    let next = node.left + u32::from(!goes_left);
                    *at = if node.left == 0 { *at } else { next };
                    moving |= node.left != 0;
                }
            }
            for (f, at) in out.iter_mut().zip(at) {
                *f += tree.nodes[at as usize].value;
            }
        }
    }
}

/// A threshold between two neighbouring values: their midpoint, unless rounding puts it on
/// the lower one, which has to go left.
fn between(low: f32, high: f32) -> f32 {
    let middle = 0.5 * (low + high);
    if middle == low { high } else { middle }
}

/// SplitMix64 (Steele, Lea and Flood, 2014).
struct Rng(u64);

impl Rng {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    /// An integer below n (Lemire's multiply-shift; its bias is negligible for n < 2^32).
    fn below(&mut self, n: usize) -> usize {
        ((u128::from(self.next()) * n as u128) >> 64) as usize
    }
}
```

`forest.rs` grows Gini trees on bootstrap samples. The threads take tree numbers from a shared counter, and every tree derives its random numbers from its own number, so the result does not depend on how many threads there are. After the join, each tree votes on the rows it never saw.

```rust
//! Random forests for two classes (Breiman, 2001): fully grown Gini trees on bootstrap
//! samples, a few random features per split, and one thread per core.

use crate::{Matrix, Rng, Tree, add_predictions, between};
use std::sync::atomic::{AtomicUsize, Ordering};

#[derive(Clone, Copy, Debug)]
pub struct Params {
    pub trees: usize,
    /// features tried per split, drawn at random; all of them is bagging
    pub features: usize,
    pub min_leaf: usize,
    pub seed: u64,
    pub threads: usize,
}

pub struct Forest {
    pub trees: Vec<Tree>,
    /// for each training row, the mean prediction of the trees whose sample missed it
    pub out_of_bag: Vec<Option<f32>>,
}

impl Forest {
    /// Threads take the next tree from a shared counter. Every tree has its own seed, so
    /// the forest does not depend on how many threads grow it.
    pub fn fit(x: &Matrix, y: &[bool], p: &Params) -> Self {
        assert_eq!(x.rows, y.len());
        let counter = AtomicUsize::new(0);
        let work = || {
            let mut grown = Vec::new();
            loop {
                let t = counter.fetch_add(1, Ordering::Relaxed);
                if t >= p.trees {
                    return grown;
                }
                grown.push((t, Grower::grow_tree(x, y, p, t)));
            }
        };
        let mut grown = std::thread::scope(|scope| {
            let workers: Vec<_> = (0..p.threads).map(|_| scope.spawn(work)).collect();
            let results = workers
                .into_iter()
                .map(|w| w.join().expect("a worker failed"));
            results.flatten().collect::<Vec<_>>()
        });
        grown.sort_unstable_by_key(|(t, _)| *t);

        let mut votes = vec![(0.0f32, 0u32); x.rows];
        let mut trees = Vec::with_capacity(p.trees);
        for (_, (tree, missed)) in grown {
            for i in missed {
                votes[i].0 += tree.walk(|j| x.column(j)[i]);
                votes[i].1 += 1;
            }
            trees.push(tree);
        }
        let mean = |(sum, n): (f32, u32)| (n > 0).then(|| sum / n as f32);
        Self {
            trees,
            out_of_bag: votes.into_iter().map(mean).collect(),
        }
    }

    /// The mean of the trees' leaf shares: an estimate of P(y = true).
    pub fn probability(&self, row: &[f32]) -> f32 {
        self.trees.iter().map(|t| t.value(row)).sum::<f32>() / self.trees.len() as f32
    }

    /// The probabilities of many rows, stored one after the other.
    pub fn probabilities(&self, rows: &[f32], cols: usize) -> Vec<f32> {
        let mut out = vec![0.0; rows.len() / cols];
        add_predictions(&self.trees, rows, cols, &mut out);
        out.iter_mut().for_each(|p| *p /= self.trees.len() as f32);
        out
    }
}

struct Grower<'a> {
    x: &'a Matrix,
    y: &'a [bool],
    p: &'a Params,
    rng: Rng,
    tree: Tree,
    features: Vec<usize>,
    pairs: Vec<(f32, bool)>,
}

impl<'a> Grower<'a> {
    /// Tree number t and the rows that its bootstrap sample missed.
    fn grow_tree(x: &'a Matrix, y: &'a [bool], p: &'a Params, t: usize) -> (Tree, Vec<usize>) {
        let mut rng = Rng(p.seed.wrapping_add((t as u64) << 32));
        let mut rows: Vec<u32> = (0..x.rows).map(|_| rng.below(x.rows) as u32).collect();
        let mut seen = vec![false; x.rows];
        rows.iter().for_each(|&i| seen[i as usize] = true);
        let mut grower = Self {
            x,
            y,
            p,
            rng,
            tree: Tree::single_leaf(0.0),
            features: (0..x.cols).collect(),
            pairs: Vec::with_capacity(x.rows),
        };
        grower.grow(0, &mut rows);
        (grower.tree, (0..x.rows).filter(|&i| !seen[i]).collect())
    }

    fn grow(&mut self, k: usize, rows: &mut [u32]) {
        let positive = rows.iter().filter(|&&i| self.y[i as usize]).count();
        self.tree.nodes[k].value = positive as f32 / rows.len() as f32;
        if positive == 0 || positive == rows.len() || rows.len() < 2 * self.p.min_leaf {
            return;
        }
        let Some((feature, threshold)) = self.best_split(rows, positive) else {
            return;
        };
        let column = self.x.column(feature);
        let mut n_left = 0;
        for t in 0..rows.len() {
            if column[rows[t] as usize] < threshold {
                rows.swap(n_left, t);
                n_left += 1;
            }
        }
        let left = self.tree.split(k, feature, threshold, false);
        let (a, b) = rows.split_at_mut(n_left);
        self.grow(left, a);
        self.grow(left + 1, b);
    }

    /// The split with the lowest weighted Gini impurity, which is the one with the largest
    /// sum of (positives)^2 / (rows) over the two sides. Draws features at random until
    /// `features` of them have been tried and at least one could split the node.
    fn best_split(&mut self, rows: &[u32], positive: usize) -> Option<(usize, f32)> {
        let (n, cols) = (rows.len(), self.x.cols);
        let square = |positive: usize, rows: usize| (positive * positive) as f64 / rows as f64;
        let mut best = (f64::NEG_INFINITY, None);
        for tried in 0..cols {
            if tried >= self.p.features && best.1.is_some() {
                break;
            }
            let pick = tried + self.rng.below(cols - tried);
            self.features.swap(tried, pick);
            let feature = self.features[tried];
            let column = self.x.column(feature);
            self.pairs.clear();
            let pairs = rows
                .iter()
                .map(|&i| (column[i as usize], self.y[i as usize]));
            self.pairs.extend(pairs);
            self.pairs.sort_unstable_by(|a, b| a.0.total_cmp(&b.0));
            let mut left = 0;
            for k in 1..n {
                left += usize::from(self.pairs[k - 1].1);
                let (low, high) = (self.pairs[k - 1].0, self.pairs[k].0);
                if low == high || k < self.p.min_leaf || n - k < self.p.min_leaf {
                    continue;
                }
                let score = square(left, k) + square(positive - left, n - k);
                if score > best.0 {
                    best = (score, Some((feature, between(low, high))));
                }
            }
        }
        best.1
    }
}
```

`boosting.rs` is the core of a modern library in under 400 lines. Three ideas carry most of its speed. Every value becomes one byte, the number of its bin. A node’s histogram holds the sums of g and h and the number of rows per bin, and the larger child gets its histogram by subtracting the smaller child’s from the parent’s. And the rows travel with their derivatives when a node splits, so every node reads its rows from consecutive memory.

```rust
//! Gradient boosting with second-order gains (Chen and Guestrin, 2016) on histograms: each
//! feature is cut into at most 255 bins once, a node's histogram holds the sums of the
//! gradients and curvatures in every bin, and the larger child's histogram is the parent's
//! minus the smaller child's. Missing values (NaN) go to the side that gains more.

use crate::{Matrix, Tree, add_predictions, between};
use std::ops::{Add, Range, Sub};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Loss {
    Squared,
    Logistic,
}

impl Loss {
    /// The best constant margin.
    fn start(self, y: &[f32]) -> f32 {
        let mean = y.iter().map(|&v| f64::from(v)).sum::<f64>() / y.len() as f64;
        match self {
            Loss::Squared => mean as f32,
            Loss::Logistic => (mean / (1.0 - mean)).ln() as f32,
        }
    }

    /// The gradient and the curvature of the loss at margin f.
    fn derivatives(self, y: f32, f: f32) -> (f32, f32) {
        match self {
            Loss::Squared => (f - y, 1.0),
            Loss::Logistic => {
                let p = 1.0 / (1.0 + (-f).exp());
                (p - y, (p * (1.0 - p)).max(1e-16))
            }
        }
    }
}

#[derive(Clone, Copy, Debug)]
pub struct Params {
    pub loss: Loss,
    pub trees: usize,
    pub learning_rate: f32,
    pub max_depth: usize,
    pub lambda: f64,
    pub gamma: f64,
    pub min_child_weight: f64,
    /// the starting margin; `None` for the best constant
    pub start: Option<f32>,
}

const MISSING: usize = 255;
const WIDTH: usize = 256;
const SAMPLE: usize = 200_000;

/// The training matrix as one byte per value, feature by feature.
pub struct Bins {
    rows: usize,
    codes: Vec<u8>,
    columns: Vec<Column>,
}

struct Column {
    /// the smallest and the largest sampled value of every bin
    ranges: Vec<(f32, f32)>,
    has_missing: bool,
}

impl Bins {
    /// One bin per value if a feature has at most 255, else bins with about equally many
    /// values, both judged on an evenly spaced sample of at most 200,000 rows.
    pub fn new(x: &Matrix) -> Self {
        let mut codes = vec![MISSING as u8; x.rows * x.cols];
        let mut columns = Vec::with_capacity(x.cols);
        for (j, codes) in codes.chunks_exact_mut(x.rows).enumerate() {
            let step = x.rows.div_ceil(SAMPLE);
            let mut sample: Vec<f32> = x.column(j).iter().step_by(step).copied().collect();
            sample.retain(|v| !v.is_nan());
            sample.sort_unstable_by(f32::total_cmp);
            let distinct = sample.windows(2).filter(|w| w[0] < w[1]).count() + 1;
            let mut bins: Vec<(f32, f32)> = Vec::new();
            let mut rest = &sample[..];
            while let Some(&low) = rest.first() {
                let share = rest.len().div_ceil(MISSING - bins.len());
                let mut n = if distinct <= MISSING { 1 } else { share };
                n += rest[n..].iter().take_while(|&&v| v == rest[n - 1]).count();
                bins.push((low, rest[n - 1]));
                rest = &rest[n..];
            }
            let edges: Vec<f32> = bins.windows(2).map(|w| between(w[0].1, w[1].0)).collect();
            for (code, &v) in codes.iter_mut().zip(x.column(j)) {
                if !v.is_nan() {
                    *code = edges.partition_point(|&edge| edge <= v) as u8;
                }
            }
            columns.push(Column {
                ranges: bins,
                has_missing: codes.contains(&(MISSING as u8)),
            });
        }
        Self {
            rows: x.rows,
            codes,
            columns,
        }
    }
}

/// Sums over a set of rows: gradients, curvatures and the number of rows.
#[derive(Clone, Copy, Debug, Default)]
struct Sums {
    g: f64,
    h: f64,
    n: u32,
}

impl Add for Sums {
    type Output = Self;
    fn add(self, b: Self) -> Self {
        Self {
            g: self.g + b.g,
            h: self.h + b.h,
            n: self.n + b.n,
        }
    }
}

impl Sub for Sums {
    type Output = Self;
    fn sub(self, b: Self) -> Self {
        Self {
            g: self.g - b.g,
            h: self.h - b.h,
            n: self.n - b.n,
        }
    }
}

/// A row with its derivatives, moved along when nodes split so that a node reads its rows
/// from consecutive memory.
#[derive(Clone, Copy)]
struct Row {
    i: u32,
    g: f32,
    h: f32,
}

struct Split {
    feature: usize,
    threshold: f32,
    /// codes below this bin go left
    bin: usize,
    missing_left: bool,
}

/// A leaf that may still split: its rows and their histograms.
struct Open {
    node: usize,
    rows: Range<usize>,
    total: Sums,
    histogram: Vec<Sums>,
}

pub struct Booster {
    pub start: f32,
    pub trees: Vec<Tree>,
}

impl Booster {
    pub fn fit(bins: &Bins, y: &[f32], p: &Params) -> Self {
        assert_eq!(bins.rows, y.len());
        let start = p.start.unwrap_or_else(|| p.loss.start(y));
        let mut margins = vec![start; y.len()];
        let mut rows = Vec::with_capacity(y.len());
        let mut buffer = Vec::with_capacity(y.len());
        let mut trees = Vec::with_capacity(p.trees);
        for _ in 0..p.trees {
            rows.clear();
            rows.extend(margins.iter().zip(y).enumerate().map(|(i, (&f, &y))| {
                let (g, h) = p.loss.derivatives(y, f);
                Row { i: i as u32, g, h }
            }));
            trees.push(grow(bins, &mut rows, &mut buffer, &mut margins, p));
        }
        Self { start, trees }
    }

    /// The prediction for squared error, the log-odds for the logistic loss.
    pub fn margin(&self, row: &[f32]) -> f32 {
        self.trees
            .iter()
            .fold(self.start, |f, tree| f + tree.value(row))
    }

    /// The margins of many rows, stored one after the other.
    pub fn margins(&self, rows: &[f32], cols: usize) -> Vec<f32> {
        let mut out = vec![self.start; rows.len() / cols];
        add_predictions(&self.trees, rows, cols, &mut out);
        out
    }
}

/// Grow one tree level by level and add its predictions to the margins.
fn grow(
    bins: &Bins,
    rows: &mut [Row],
    buffer: &mut Vec<Row>,
    margins: &mut [f32],
    p: &Params,
) -> Tree {
    let mut tree = Tree::single_leaf(0.0);
    let total = rows
        .iter()
        .fold(Sums::default(), |sum, r| sum + row_sums(r));
    let mut level = vec![Open {
        node: 0,
        rows: 0..rows.len(),
        total,
        histogram: histogram(bins, rows),
    }];
    for depth in 0..=p.max_depth {
        let mut next = Vec::new();
        for open in level {
            let split = (depth < p.max_depth)
                .then(|| best_split(bins, &open, p))
                .flatten();
            let Some(split) = split else {
                let weight = -open.total.g / (open.total.h + p.lambda);
                let value = weight as f32 * p.learning_rate;
                tree.nodes[open.node].value = value;
                for row in &rows[open.rows] {
                    margins[row.i as usize] += value;
                }
                continue;
            };
            let codes = &bins.codes[split.feature * bins.rows..][..bins.rows];
            let part = &mut rows[open.rows.clone()];
            let n_left = partition(part, buffer, |row| {
                let code = codes[row.i as usize] as usize;
                code < split.bin || (code == MISSING && split.missing_left)
            });
            let left = tree.split(
                open.node,
                split.feature,
                split.threshold,
                split.missing_left,
            );
            let (a, b) = part.split_at(n_left);
            let small = if a.len() <= b.len() { a } else { b };
            let sums = small
                .iter()
                .fold(Sums::default(), |sum, r| sum + row_sums(r));
            let (mut small_histogram, mut large_histogram) = (Vec::new(), Vec::new());
            if depth + 1 < p.max_depth {
                small_histogram = histogram(bins, small);
                large_histogram = open.histogram;
                for (large, small) in large_histogram.iter_mut().zip(&small_histogram) {
                    *large = *large - *small;
                }
            }
            let mut children = [
                (sums, small_histogram),
                (open.total - sums, large_histogram),
            ];
            if a.len() > b.len() {
                children.reverse();
            }
            let middle = open.rows.start + n_left;
            let ranges = [open.rows.start..middle, middle..open.rows.end];
            for (k, (range, (total, histogram))) in ranges.into_iter().zip(children).enumerate() {
                next.push(Open {
                    node: left + k,
                    rows: range,
                    total,
                    histogram,
                });
            }
        }
        level = next;
    }
    tree
}

fn row_sums(row: &Row) -> Sums {
    Sums {
        g: f64::from(row.g),
        h: f64::from(row.h),
        n: 1,
    }
}

/// `WIDTH` sums for each feature; missing values are counted in bin `MISSING`.
fn histogram(bins: &Bins, rows: &[Row]) -> Vec<Sums> {
    let mut histogram = vec![Sums::default(); bins.columns.len() * WIDTH];
    let codes = bins.codes.chunks_exact(bins.rows);
    for (sums, codes) in histogram.as_chunks_mut::<WIDTH>().0.iter_mut().zip(codes) {
        for row in rows {
            let bin = &mut sums[codes[row.i as usize] as usize];
            bin.g += f64::from(row.g);
            bin.h += f64::from(row.h);
            bin.n += 1;
        }
    }
    histogram
}

/// Move the rows that go left to the front, keeping the order on both sides.
fn partition(rows: &mut [Row], buffer: &mut Vec<Row>, left: impl Fn(&Row) -> bool) -> usize {
    buffer.clear();
    let mut n = 0;
    for t in 0..rows.len() {
        let row = rows[t];
        if left(&row) {
            rows[n] = row;
            n += 1;
        } else {
            buffer.push(row);
        }
    }
    rows[n..].copy_from_slice(buffer);
    n
}

/// Try every split of the node, feature by feature. A column with missing values is scanned
/// from the left with the missing on the right, then from the right with the missing on the
/// left; other columns only from the right. The first of equally good splits wins. This is
/// the order of XGBoost's exact method, and so are the thresholds: midpoints between the
/// nearest values of the node, or a point beyond them all to part missing from present.
fn best_split(bins: &Bins, open: &Open, p: &Params) -> Option<Split> {
    let score = |s: Sums| s.g * s.g / (s.h + p.lambda);
    let parent = score(open.total) as f32;
    let mut least = (2.0 * p.gamma as f32).max(f32::EPSILON * parent);
    let mut best = None;
    for (feature, sums) in open.histogram.as_chunks::<WIDTH>().0.iter().enumerate() {
        let column = &bins.columns[feature];
        let filled: Vec<usize> = (0..column.ranges.len())
            .filter(|&b| sums[b].n > 0)
            .collect();
        let directions: &[bool] = if column.has_missing {
            &[false, true]
        } else {
            &[true]
        };
        for &missing_left in directions {
            let mut scanned = Sums::default();
            for k in 0..filled.len() {
                let k = if missing_left {
                    filled.len() - 1 - k
                } else {
                    k
                };
                scanned = scanned + sums[filled[k]];
                let rest = open.total - scanned;
                // the first bin on the right-hand side, and the threshold below it
                let (bin, threshold) = if missing_left {
                    let low = column.ranges[filled[k]].0;
                    let below = k.checked_sub(1).map(|k| column.ranges[filled[k]].1);
                    let beyond = low - (low.abs() + 1e-6);
                    (filled[k], below.map_or(beyond, |below| between(below, low)))
                } else {
                    let high = column.ranges[filled[k]].1;
                    let above = filled.get(k + 1).map(|&b| column.ranges[b].0);
                    let beyond = high + (high.abs() + 1e-6);
                    (
                        filled[k] + 1,
                        above.map_or(beyond, |above| between(high, above)),
                    )
                };
                if scanned.h.min(rest.h) < p.min_child_weight || rest.n == 0 {
                    continue;
                }
                let gain = (score(scanned) + score(rest) - f64::from(parent)) as f32;
                if gain > least {
                    least = gain;
                    best = Some(Split {
                        feature,
                        threshold,
                        bin,
                        missing_left,
                    });
                }
            }
        }
    }
    best
}
```

### Tests

Six tests check the library against hand computation, brute force and invariants. The second-order split of the worked example comes out as by hand. On 200 random data sets with missing values, the histogram scan finds the same best gain as trying every split. The training loss falls in every round, missing values go to the side that gains more, and a forest does not depend on the number of threads. Output of `cargo test --release`, without the empty test runs:

```text
running 6 tests
test a_bootstrap_sample_misses_about_a_share_1_over_e_of_the_rows ... ok
test a_forest_does_not_depend_on_the_number_of_threads ... ok
test missing_values_follow_the_side_that_gains_more ... ok
test every_boosting_round_lowers_the_training_loss ... ok
test the_second_order_split_comes_out_as_by_hand ... ok
test the_histogram_scan_finds_the_brute_force_best_split ... ok

test result: ok. 6 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.04s
```

### The program

`main.rs`, in the bundle, compares the booster with XGBoost on the digits, repeats the forests of `forest.py`, and times both ensembles on the data of `timings.py`. Output of `cargo run --release` (the fourth of the four runs):

```text
Boosting against XGBoost's exact method: is the digit even? 100 trees, depth 6
  complete             : 1565 leaves, largest gap in the margins of 899 test images 0.0e0, accuracy 0.9711
  20% of pixels missing: 2000 leaves, largest gap in the margins of 899 test images 0.0e0, accuracy 0.9399

Forests of 200 trees on breast cancer, 10 seeds: accuracy (compare forest.py)
  bagging, 30 features  test 0.9263 (sd 0.0047)   out of bag 0.9545 (sd 0.0029)
  forest, 5 features    test 0.9462 (sd 0.0068)   out of bag 0.9646 (sd 0.0031)

100 trees on the synthetic data of timings.py, one thread; seconds, best of 3
           boosting, depth 6                  random forest, 4 features per split
        n     bin     fit   score     acc       fit   score     acc
    10000   0.007   0.313   0.218  0.8341     1.679   1.275  0.8388
    30000   0.032   0.703   0.214  0.8542     6.773   1.330  0.8734
   100000   0.097   1.131   0.228  0.8593    25.919   3.775  0.8968
           (row by row, boosting scores in 5.46 microseconds per row; the forest grows in 14.312 s on 2 threads)
   300000   0.222   3.230   0.224  0.8682
  1000000   0.345  11.609   0.213  0.8670
```

### Two published crates

`ensembles-ext` first tries two crates. linfa-ensemble builds forests from linfa’s decision trees:

```rust
RandomForestParams::new_fixed_rng(DecisionTree::params(), SmallRng::seed_from_u64(seed))
    .ensemble_size(trees)
    .feature_proportion(features as f64 / 30.0)
    .fit(&train)
```

perpetual is a gradient-boosting library with one main setting, a budget. It finds the step size of every tree itself and stops on its own:

```rust
let mut model = PerpetualBooster::default()
    .set_objective(Objective::LogLoss)
    .set_budget(budget)
    .set_num_threads(Some(1));
model.fit(&Columns::new(&train, n, 20), &y[..n], None, None)?;
```

### An XGBoost model without Python

XGBoost writes a model as open JSON: for every tree, parallel arrays with the children, features, thresholds and default directions, and the categories of its categorical splits in a separate list. About 100 lines of Rust read it. Three details decide whether the predictions match. A value goes left if it is below the threshold, a category goes left if it is not in the stored set, and the base score is stored as a probability that has to become log-odds.

```rust
/// What a node of an XGBoost tree does with a value.
enum Rule {
    Leaf(f32),
    /// left if the value is below the threshold
    Below(f32),
    /// left unless the category is in the set
    NotIn(Vec<bool>),
}

struct Node {
    rule: Rule,
    feature: usize,
    /// the left child; the right child is the next node
    left: usize,
    missing_left: bool,
}

/// A binary classifier read from XGBoost's JSON model format.
struct Model {
    base: f32,
    trees: Vec<Vec<Node>>,
}

impl Model {
    fn load(path: &str) -> Result<Self, Box<dyn Error>> {
        let json: Value = serde_json::from_str(&std::fs::read_to_string(path)?)?;
        let learner = &json["learner"];
        let base = learner["learner_model_param"]["base_score"].as_str();
        let base: f32 = base
            .ok_or("no base_score")?
            .trim_matches(['[', ']'])
            .parse()?;
        let trees = learner["gradient_booster"]["model"]["trees"].as_array();
        let trees = trees.ok_or("no trees")?.iter().map(Self::tree).collect();
        Ok(Self {
            base: (base / (1.0 - base)).ln(), // stored as a probability
            trees,
        })
    }

    fn tree(tree: &Value) -> Vec<Node> {
        let numbers = |key: &str| -> Vec<f64> {
            let values = tree[key].as_array().into_iter().flatten();
            values.filter_map(Value::as_f64).collect()
        };
        let (left, feature) = (numbers("left_children"), numbers("split_indices"));
        let (split, missing_left) = (numbers("split_conditions"), numbers("default_left"));
        let categories = numbers("categories");
        let mut nodes: Vec<Node> = (0..left.len())
            .map(|k| Node {
                rule: match left[k] {
                    -1.0 => Rule::Leaf(split[k] as f32),
                    _ => Rule::Below(split[k] as f32),
                },
                feature: feature[k] as usize,
                left: left[k].max(0.0) as usize,
                missing_left: missing_left[k] == 1.0,
            })
            .collect();
        let sets = numbers("categories_segments")
            .into_iter()
            .zip(numbers("categories_sizes"));
        for (node, (start, size)) in numbers("categories_nodes").into_iter().zip(sets) {
            let mut set = Vec::new();
            for &category in &categories[start as usize..(start + size) as usize] {
                set.resize(set.len().max(category as usize + 1), false);
                set[category as usize] = true;
            }
            nodes[node as usize].rule = Rule::NotIn(set);
        }
        nodes
    }

    fn margin(&self, row: &[f32]) -> f32 {
        let leaf = |tree: &Vec<Node>| {
            let mut node = &tree[0];
            loop {
                let v = row[node.feature];
                let left = match &node.rule {
                    Rule::Leaf(value) => return *value,
                    _ if v.is_nan() => node.missing_left,
                    Rule::Below(threshold) => v < *threshold,
                    Rule::NotIn(set) => !set.get(v as usize).is_some_and(|&inside| inside),
                };
                node = &tree[node.left + usize::from(!left)];
            }
        };
        self.trees
            .iter()
            .fold(self.base, |sum, tree| sum + leaf(tree))
    }
}
```

Output of `ensembles-ext` (the fourth run):

```text
linfa-ensemble 0.9.0 on breast cancer, 201 trees, 10 seeds: test accuracy
  linfa,  5 features drawn per tree   0.9404 (sd 0.0044)
  linfa, 15 features drawn per tree   0.9427 (sd 0.0063)
  linfa, 30 features drawn per tree   0.9304 (sd 0.0080)
  ensembles-rs, 5 features per split   0.9456 (sd 0.0064)
  one linfa forest of 10 trees, asked 100 more times: 3 of 171 predictions changed

perpetual 2.6.2 on the synthetic data of timings.py, one thread
        n   budget   trees        fit     acc
    10000      0.5     184     21.619  0.8729
    10000      1.0     431     56.575  0.8789
   100000      0.5     247    127.285  0.9240

The XGBoost model of the flights, read from JSON and served from Rust
  103 trees, 11329 nodes, 680 splits on categories, loaded in 5 ms
  9310 flights: largest gap in the margin 0.0e0, 6.53 microseconds per flight
```

### What the Rust runs show

- **The booster is XGBoost’s exact method, bit for bit.** On the digits every value has its own bin, and all margins are equal to the last bit, also with 20% of the pixels missing. That took XGBoost’s order of scanning, its rule for ties and its rounding in the same places; the formula alone gives a model that is as good and not the same.
- **It keeps up with the libraries.** On one thread, 100 trees on a million rows take 9.8 to 15.2 seconds with binning, against 11.9 to 12.4 for XGBoost, at the same accuracy (0.867 and 0.865). Its forest takes about half as long as scikit-learn’s.
- **linfa-ensemble grows a different forest.** Version 0.9.0 draws the features once per tree, with replacement, where Breiman draws them anew at every split. On these data that costs little: 0.940 to 0.943 against 0.946, within the spread over seeds. Its majority vote is the bigger surprise. Ties are broken by the iteration order of a hash map, so one fitted forest of 10 trees changed 3 of 171 answers when it was asked again. Use an odd number of trees.
- **perpetual trades time for tuning.** With a budget of 0.5 on 100,000 rows it stops after 247 trees at an accuracy of 0.924, without a learning rate or validation data. LightGBM with early stopping reached 0.914. It also took about two minutes, where LightGBM took 8 to 15 seconds.
- **A model can leave Python in about 100 lines.** The reader loads the flights model in 5 to 7 milliseconds and reproduces XGBoost’s margins to the last bit on 9,310 flights, with 680 splits on categories and 6.4% missing values, in 7 microseconds per flight.

## [L4] Theory and proofs

Six results: why a forest may have as many trees as you like, what limits it, why boosting drives the training error to zero, why it then has to be stopped, when both reach the best possible rule, and what wrong labels do. `theory.py` then tests the ones that can be measured.

### 1. More trees cannot make a forest overfit

Fix the training data. The trees are independent draws from one distribution over trees, so by the strong law of large numbers their average converges at every x, and the error of the forest converges to that of a forest with infinitely many trees (Breiman, 2001, Theorem 1.2). More trees remove noise and do nothing else. There is no turning point as in boosting, and the best number of trees is as many as you can afford.

The limit itself can still be a poor model. If the trees are too deep for the noise in the data, so is the infinite forest, and the leaf size and the number of random features need tuning.

### 2. Strength and correlation

Breiman (2001) bounds the error of the infinite forest by two numbers. The **margin** of a case is the share of votes for its true class minus the largest share for another class; the forest errs where the margin is not positive. Its mean s is the **strength** of the trees. If s > 0, Chebyshev’s inequality gives

```math
P(\text{margin} \le 0) \;\le\; P\bigl( |\text{margin} - s| \ge s \bigr)
\;\le\; \frac{\mathop{\mathrm{Var}}(\text{margin})}{s^2}
\;\le\; \frac{\bar\rho \, (1 - s^2)}{s^2}
```

where ρ̄ is an average correlation between two trees. The bound is loose, but it names the two ways to a better forest: stronger trees, and trees that are less alike.

### 3. AdaBoost’s training error falls exponentially

Unroll the weight update. After M rounds wᵢ = e^{−yᵢF(xᵢ)}/(n Z₁⋯Z\_M), and the weights sum to 1, so the average of e^{−yᵢF(xᵢ)} is the product of the Z\_m. Every mistake contributes at least 1 to that sum. With Z\_m = 2√(ε\_m(1 − ε\_m)) from derivation 3 and the **edge** γ\_m = ½ − ε\_m,

```math
\text{training error} \;\le\; \prod_{m=1}^{M} 2 \sqrt{\varepsilon_m (1 - \varepsilon_m)}
= \prod_{m=1}^{M} \sqrt{1 - 4 \gamma_m^2}
\;\le\; \exp\Bigl( -2 \sum_{m=1}^{M} \gamma_m^2 \Bigr)
```

If every weak classifier beats a coin by at least γ, the training error is zero after more than log(n)/(2γ²) rounds (Freund and Schapire, 1997).

That says nothing about new data. Schapire et al. (1998) explain why the test error can keep falling afterwards. With high probability, for every θ > 0,

```math
P\bigl( y f(x) \le 0 \bigr) \;\le\; \hat P\bigl( y f(x) \le \theta \bigr)
+ \tilde O\biggl( \sqrt{\frac{d}{n \theta^2}} \biggr)
```

where f is the vote scaled to \[−1, 1\] and d the VC dimension of the weak classifiers. The number of rounds does not appear. AdaBoost goes on raising the margins after the last training mistake, as the table in the Python section shows, and that lowers the first term.

### 4. Every round of boosting shrinks the residual, so boosting must be stopped

For squared error, let r be the vector of residuals and f the fitted values of the next tree. In every leaf f is the mean of r, so f is an orthogonal projection of r and ⟨f, r⟩ = |f|². With θ the angle between the two,

```math
|r - \nu f|^2 = |r|^2 - \nu (2 - \nu) |f|^2
= \bigl( 1 - \nu (2 - \nu) \cos^2 \theta \bigr) \, |r|^2
```

For 0 < ν < 2 the training error falls in every round that finds a split, and it goes to zero if the trees can tell all training points apart, noise included. The number of rounds is therefore a measure of complexity, like 1/λ in ridge regression (12.2): few rounds leave bias, many add variance. Bühlmann and Yu (2003) work this out for linear base learners. The bias falls exponentially with the rounds, while the variance grows by smaller and smaller amounts, so boosting overfits, but slowly.

### 5. Consistency

Both families reach the best possible rule as n grows, under conditions. Boosting has to stop in time: AdaBoost after n^{1−ε} rounds, for any ε between 0 and 1 (Bartlett and Traskin, 2007), and general convex losses under an early stopping rule (Zhang and Yu, 2005). Breiman’s random forests, with trees grown on subsamples, are consistent in additive regression models (Scornet, Biau and Vert, 2015). Stopping and subsampling do here what growing leaves do for a single tree (12.8): they keep the model from following every point.

### 6. Random label noise defeats convex boosting of weak classifiers

Long and Servedio (2010) consider every booster that minimizes a convex loss of the margin over a fixed set of base classifiers; AdaBoost and logistic boosting on stumps are examples. For any rate of random label flips above zero they build a simple data set that such a booster learns perfectly from clean labels, and learns no better than a coin once labels are flipped. Early stopping and a bound on the size of the votes do not help. A convex loss charges at least proportionally for being far on the wrong side, so the booster keeps paying for the flipped labels with bad votes elsewhere.

The theorem needs base classifiers that are weak and fixed in advance. Deep trees can isolate what a vote of stumps cannot, and a forest does not minimize a loss at all, so neither is covered by it.

### Testing the theory: `theory.py`

Friedman’s function, sin(πx₁x₂) scaled by 10 plus 20(x₃ − ½)² + 10x₄ + 5x₅, is known, so bias and variance can be measured over many training sets. Five more features are noise.

```python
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
```

Output (about 5 minutes):

```text
1. The variance of an average: 200 training sets of 200 points, 50 trees on each
   features   one tree               floor     mean of 10 trees    50 trees
   per split    bias^2  variance   rho   rho*var   formula  measured     MSE
          10     3.712    10.946  0.11     1.220     2.193     2.186   5.120
           5     4.055    12.977  0.06     0.842     2.055     2.057   5.134
           3     4.966    15.514  0.04     0.661     2.146     2.138   5.919
           1     9.071    20.754  0.03     0.521     2.544     2.502   9.992

2. Out-of-bag against test error: MSE, 100 training sets of 200 points, noise 1
   trees   out of bag    test
      50        7.758   7.208
     200        7.139   7.007
     800        6.978   6.942

3. Chebyshev's bound on a forest's error, digits, 500 trees
   features per split   strength   variance of margin    bound   test error
                    1      0.478               0.0590    0.259        0.033
                    8      0.631               0.0737    0.185        0.030
                   64      0.697               0.1154    0.237        0.057

4. L2 boosting shrinks the residual by 1 - v(2 - v)cos^2 per tree (v = 0.1)
   tree   cos^2(tree, residual)   predicted ratio   measured ratio   training MSE
      1                  0.6678          0.873109         0.873109         25.407
      2                  0.6292          0.880448         0.880448         22.369
     10                  0.4964          0.905676         0.905676          9.436
    100                  0.1321          0.974896         0.974896          0.255

5. Boosting against rounds: 100 training sets of 200 points, depth-3 trees
                     trees        1       3      10      30     100     300   1,000
   rate 1.0, bias^2           6.305   2.340   1.574   1.474   1.472   1.472   1.472
   rate 1.0, variance         4.968   6.811   8.037   8.576   8.598   8.598   8.598
   rate 1.0, sum             11.273   9.151   9.611  10.051  10.070  10.070  10.070
   rate 0.1, bias^2          20.505  16.379   8.969   3.533   1.687   1.482   1.465
   rate 0.1, variance         0.177   0.331   0.822   1.231   1.414   1.492   1.504
   rate 0.1, sum             20.682  16.710   9.791   4.764   3.101   2.974   2.969

6. Label noise on Long and Servedio's data: error on clean test labels, %
   labels    majority   AdaBoost,   logistic boosting,   logistic boosting,   random
   flipped    of 21      stumps          stumps               depth 6         forest
       0%        0.0         0.0                  0.0                  0.2      0.5
       5%        0.0        37.2                 20.5                  1.0      1.4
      10%        0.0        32.8                 28.2                  2.0      2.0
      20%        0.0        30.0                 29.2                  6.6      7.1
```

**Reading it.**

- **The variance formula holds.** With ρ and σ² estimated from the trees, it gives the variance of averages of 10 trees to within 2%. Fewer features per split push the correlation from 0.11 down to 0.03 and the floor from 1.22 to 0.52. The price is bias, which grows from 3.7 to 9.1. Here bagging and 5 features tie at an error of 5.1, and a single random feature per split is far too few.
- **The out-of-bag error is pessimistic for small forests.** With 50 trees each row is judged by about 18 of them, and the estimate is 8% too high; with 800 trees the difference is 0.5%.
- **Breiman’s bound is loose but points the right way.** It allows an error of 0.19 to 0.26 where the forests make 0.03 to 0.06. It picks the best of the three, 8 features per split. Trees with one feature are weak (0.48) but varied; trees with all 64 are strong (0.70) and too alike.
- **The residual shrinks exactly as computed,** to six digits. The angle widens as the easy structure is used up: the first tree removes 12.7% of the squared error, the hundredth 2.5%.
- **Small steps buy the same bias for a sixth of the variance.** With ν = 1 the variance climbs to 8.6, and the best stopping point is after 3 trees. With ν = 0.1 the bias ends at the same 1.47 but the variance at 1.5, and 1,000 trees are still best. How early to stop depends on the noise: here it is a small part of y, while the flights, mostly noise, needed about 120 trees at the same rate.
- **A few wrong labels ruin a vote of stumps.** Flipping 5% of the labels takes AdaBoost from no errors to 37%, and logistic boosting to 21%, although the plain majority of the 21 features is always right. The same booster with depth-6 trees makes 1%, a forest 1.4%.

![Random features: more variance in one tree, less in the average. variance.csv from theory.py · Friedman's function, 200 training sets of 200 points, 50 trees on each · mean over 1,000 test points](images/4-random-features-more-variance-in-one.png)

*variance.csv from theory.py · Friedman's function, 200 training sets of 200 points, 50 trees on each · mean over 1,000 test points*

## [L4] At scale and in production

The boosting libraries owe their speed to one idea, the histograms of 12.8, and to a handful of refinements. This section explains them, measures four libraries on one thread, and then turns to serving.

### What makes boosting fast

- **Histograms.** Before training, every value becomes the number of its bin, one byte. A node then needs one pass over its rows per feature to sum g and h, and a scan of at most 256 bins to find the best split. On a million rows, 12.8 measured one tree 16 to 20 times faster this way than with sorting.
- **Subtraction.** The larger child’s histogram is the parent’s minus the smaller child’s, so below the root at least half of the counting disappears.
- **Best leaf first** (LightGBM, scikit-learn). The next split goes to the leaf where the loss falls most, not to every leaf of a level. The same number of leaves then fits the training data better. On small data that means deep, narrow branches that overfit, so limit the leaf size.
- **Sampling by gradient** (GOSS; Ke et al., 2017). Keep the rows with large gradients, sample the others and weight them up. LightGBM offers it as `data_sample_strategy="goss"`. CatBoost sampled the flights in a similar spirit by default (minimal variance sampling, 80% of the rows).
- **Bundling features** (EFB; Ke et al., 2017). Sparse columns that are rarely non-zero together, such as one-hot columns, can share one histogram. LightGBM does this by default.
- **Symmetric trees** (CatBoost). If every node of a level asks the same question, a tree of depth 6 is six comparisons and a look-up in a table of 64 values, which the processor can do for many rows at once. Each tree is weaker, and scoring is very fast.
- **GPUs and many machines.** Histograms are sums, so parts of them can be computed anywhere and added up. In distributed training each machine keeps its own rows, and only histograms travel: for every node, features × bins × 2 numbers.
- **Data larger than memory.** XGBoost’s `ExtMemQuantileDMatrix` keeps the binned data on disk or in main memory and streams them in batches.

### Four libraries on one thread: `timings.py`

Every model fits 100 trees of its library’s default size; the boosters use a learning rate of 0.1. The data have 20 features, 4 clusters per class and 5% flipped labels, as in 12.8.

```python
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
```

Output of the fourth run (about 5 minutes):

```text
1. Fitting 100 trees, one thread; seconds, best of 3
                               10,000     30,000    100,000    300,000  1,000,000
   scikit-learn histogram       0.309      0.552      1.237      4.080     14.810
   XGBoost                      0.373      0.613      1.360      3.632     12.439
   LightGBM                     0.351      0.627      1.509      3.660     14.615
   random forest                3.275     13.439     56.442

2. Accuracy on 100,000 test rows
                               10,000     30,000    100,000    300,000  1,000,000
   scikit-learn histogram      0.8394     0.8543     0.8633     0.8664     0.8680
   XGBoost                     0.8318     0.8534     0.8634     0.8654     0.8645
   LightGBM                    0.8415     0.8566     0.8655     0.8673     0.8678
   random forest               0.8418     0.8738     0.8970

3. Scoring with the models of 100,000 rows
                             100,000 rows, s   one row, microseconds (median of 1,000)
   scikit-learn histogram              0.365                     673
   XGBoost                             0.100                     167
   LightGBM                            0.592                     364
   random forest                       2.024                    4678

4. LightGBM until 50 rounds bring no gain on the last fifth of the rows
        rows   leaves   trees   seconds   accuracy
      10,000       31     329      1.15   0.8548
      10,000      127      93      1.32   0.8651
     100,000       31    1626     13.89   0.9122
     100,000      127     533      9.30   0.9136
```

The same run with CatBoost, on Python 3.14 (about 1 minute):

```text
1. Fitting 100 trees, one thread; seconds, best of 3
                               10,000     30,000    100,000    300,000  1,000,000
   CatBoost                     0.542      1.092      2.601      7.345     27.169

2. Accuracy on 100,000 test rows
                               10,000     30,000    100,000    300,000  1,000,000
   CatBoost                    0.8442     0.8549     0.8590     0.8602     0.8607

3. Scoring with the models of 100,000 rows
                             100,000 rows, s   one row, microseconds (median of 1,000)
   CatBoost                            0.021                     140
```

Ranges over the four runs, with this chapter’s Rust code beside the libraries. Fitting and batch scoring in seconds, a single row in microseconds; the accuracies are the same in every run:

| Learner | 10,000 rows | 30,000 | 100,000 | 300,000 | 1,000,000 | 100,000 rows scored at once | One row alone |
| --- | --- | --- | --- | --- | --- | --- | --- |
| scikit-learn histogram | 0.31–0.45 | 0.50–0.60 | 1.18–1.53 | 3.06–4.08 | 10.5–14.8 | 0.35–0.37 | 628–1,205 |
| XGBoost | 0.37–0.57 | 0.60–0.68 | 1.31–1.44 | 3.36–4.37 | 11.9–12.4 | 0.099–0.117 | 74–225 |
| LightGBM | 0.26–0.37 | 0.49–0.66 | 1.29–1.51 | 3.36–4.37 | 10.2–14.6 | 0.54–0.68 | 328–364 |
| CatBoost | 0.53–0.54 | 0.96–1.09 | 2.50–2.67 | 7.01–7.65 | 22.8–30.1 | 0.016–0.021 | 87–163 |
| `ensembles-rs`, with binning | 0.27–0.32 | 0.47–0.74 | 1.12–1.34 | 2.88–3.87 | 9.8–15.2 | 0.21–0.33 | 5.1–5.5 |
| Random forest, scikit-learn | 3.1–3.3 | 11.0–13.4 | 45–57 | — | — | 1.9–2.2 | 4,472–4,678 |
| Random forest, `ensembles-rs` | 1.5–1.9 | 5.4–6.8 | 22–32 | — | — | 2.3–3.8 | — |

![Forests cost more than boosting, and the gap widens with the data. fit_times.csv from runs/fit_times.py · fastest of the four runs, each the best of up to three calls · ensembles-rs includes binning](images/5-forests-cost-more-than-boosting-and.png)

*fit\_times.csv from runs/fit\_times.py · fastest of the four runs, each the best of up to three calls · ensembles-rs includes binning*

**Reading it.**

- **Four histogram learners run level.** On one thread, 100 trees on a million rows take 10 to 15 seconds in scikit-learn, XGBoost, LightGBM and this chapter’s Rust. The noise between runs on this shared machine is larger than the differences between them. CatBoost takes about twice as long.
- **At first, time grows more slowly than the data.** From 10,000 to 100,000 rows the boosters take 4 to 5 times as long, from there to a million 8 to 9 times. Every node pays for the same scan of its 256 bins, however few rows it holds, and that scan dominates on small data.
- **Deep trees are the expensive part of a forest.** scikit-learn sorts in every node, and ten times the rows take about 15 times as long. In return a forest is trivially parallel: a second thread cuts the Rust forest from 22–32 to 12–16 seconds.
- **Equal numbers of trees are not a fair race.** After 100 trees the forest leads with an accuracy of 0.897 at 100,000 rows, because the boosters have only just started. Let LightGBM run until it stops, and it needs 533 trees with 127 leaves and reaches 0.914.
- **More rows help less and less.** With 100 trees of the default size, ten times the data, from 100,000 to a million rows, adds 0.005 or less to the accuracy. Plot a learning curve before you pay for a cluster.
- **A single row is expensive from Python.** In a batch, a row costs 0.2 microseconds in CatBoost, 1 in XGBoost and 4 to 7 in scikit-learn and LightGBM. Alone it costs between 74 microseconds and 1.2 milliseconds, nearly all of it the overhead of the call. The Rust code needs 5 microseconds.

### Serving

- **Latency.** Score in batches where you can. For single rows, leave the Python call out: the reader in the Rust section answers from an XGBoost file with 103 trees in 7 microseconds, categories and missing values included.
- **Size.** The booster of the flights has 11,329 nodes and takes 0.7 MB as JSON. The forest has 1.7 million nodes and takes 199 MB. If a forest has to ship, limit its leaves first.
- **Memory in training.** Binned data take one byte per value, and the derivatives eight bytes per row. 100 million rows with 20 features need 2 GB and 0.8 GB, which still fits one ordinary machine.
- **Reproducibility.** Fix the seed, the number of threads and the library version. A sum of floating-point numbers depends on its order, so a GPU or a different number of threads can turn a close split the other way. Compare predictions within a tolerance, not bit by bit.

## [L5] Architecture and trade-offs

For tabular data a tree ensemble is the default. The interesting decisions lie around it: what counts as a test, what the model may learn, what one prediction may cost, and what happens when the library or the world changes.

### Which ensemble, if any?

| Situation | Choose | Why |
| --- | --- | --- |
| A strong baseline by this afternoon | Random forest, leaves of 5 to 20 rows | No learning rate and no stopping rule; on the flights it matched the boosters |
| Medium to large tables, frequent retraining | Histogram gradient boosting with early stopping | The same accuracy for a fraction of the time and size |
| Up to about 50,000 independent rows | Also a tabular foundation model, perhaps averaged with boosting | Benchmarks put them ahead there (Frontier) |
| A trend, or predictions outside the training range | A linear model first, boosting on its residuals | Trees are flat beyond the data (12.8) |
| People must read, check and contest each decision | One pruned tree (12.8) or a linear model | An explanation of 100 trees is not the 100 trees |
| Many wrong labels | A forest, or boosting with deeper trees; clean a sample of labels first | A vote of stumps can fail badly (Theory, result 6) |
| Text, images, audio | Neural networks | A single column carries no meaning |

A forest and a booster can agree in accuracy and still be very different things to own. These two were trained on the same 195,230 flights:

|  | Random forest, leaves of 20 | XGBoost, early stopping |
| --- | --- | --- |
| AUC and log loss, five folds of days | 0.723, 0.4940 | 0.719, 0.4959 |
| Trees and nodes (fold 1) | 200 trees, 1,747,678 nodes | 103 trees, 11,329 nodes |
| Model file | 199 MB (pickle) | 0.5 MB (binary JSON) |
| Fitting and predicting one fold, two threads | 43 s | 3 s |
| Work per prediction | 200 deep paths | 103 paths of at most 6 steps |
| More trees | Never worse, only slower | Worse after the best point |

### Which library?

Accuracy does not decide. On the flights the four boosting libraries lie within 0.0012 of each other in log loss, a twelfth of the distance to logistic regression and a fiftieth of what the choice of split changes. These things do:

|  | scikit-learn 1.10 | XGBoost 3.5 | LightGBM 4.7 | CatBoost 1.2 |
| --- | --- | --- | --- | --- |
| Tree growth | Best leaf first | Level by level; best leaf first on request | Best leaf first | The same split across a level |
| GPU training | — | Yes | Yes | Yes |
| Several machines | — | Dask, Spark | Dask, MPI | Spark |
| Monotone constraints | Yes | Yes | Yes | Yes |
| Interaction constraints | Yes | Yes | Yes | — |
| Ranking losses | — | Yes | Yes | Yes |
| A category it has never seen | Treated as missing | An error | Treated as missing | Gets the prior of its statistics |
| A good reason to pick it | Already in your pipeline, no new dependency | Open JSON models, data larger than memory | Wide and sparse data | Many categorical columns, fast scoring |

### Decisions around the model

- **Settle the split before the model.** Ask what will be new at prediction time: days, customers, machines, sites. Hold out whole units of it. On the flights this moved the AUC from 0.79 to 0.72 and the number of trees from 1,073 to 103, so it also decides which model you ship.
- **Write domain knowledge down as constraints.** If a higher price may never raise the predicted demand, say so with a monotone constraint. The model can then no longer learn a quirk of the sample that nobody could defend, and a reviewer can check the rule by sweeping one feature.
- **Keep the probabilities honest.** Class weights, undersampling and oversampling all shift them. Train on the data as they are, choose the threshold from the costs (12.4), and calibrate if a reliability curve on held-out data asks for it.
- **Decide what happens to the validation data.** Ship the model that stopped early, which is simple and has been tested, or refit on all rows with the same number of trees, which uses more data but has no test of its own.
- **Do not let a test set choose among near ties.** Differences of 0.001 are one or two standard errors here, and the more models you compare on the same test days, the better the winner looks by luck alone.

### Running it

- **A model file is a contract.** Ship it with the features and their types, the category names in training order, the encoding of missing values, the library version, and a few hundred rows with their expected outputs. The Rust reader in this chapter is tested against XGBoost in this way.
- **Never load a model file from a stranger.** A pickle file can run any code while it is loaded. Other formats are safer, but not perfect: LightGBM up to version 4.7.0 has a known problem (CVE-2026-92786), by which a prepared model file can write outside its memory while SHAP values are computed.
- **A library upgrade is a model change.** XGBoost 3.5 made one-hot splits the default for categories and changed the curvature of its multiclass loss, and its release notes ask you to revisit the number of rounds and the regularization. Pin versions, and compare old and new on the same folds before you switch.
- **New categories will arrive.** A carrier that starts flying next month stops an XGBoost service with an error and passes silently through the others. Decide in the service what should happen, and test it.
- **Expect the advantage to fade.** Trained on January to August and tested on November and December, XGBoost improved on the constant by 0.046 in log loss. On days drawn from the whole year it was 0.066. Log predictions and outcomes, watch that difference, and retrain when it shrinks rather than by the calendar.
- **Explain the model, not the world.** SHAP values add up to the prediction exactly, and still say nothing about what would happen if a feature were changed.

## [L6] Frontier

Boosted trees have led tabular prediction for most of two decades. Four lines of work now test that lead, explain it, or take the method beyond a single predicted number.

### Trees and tabular foundation models

Whether neural networks beat trees on tables (12.8) is now studied on larger benchmarks, with a new kind of challenger. McElfresh et al. (NeurIPS 2023) compared 19 algorithms on 176 data sets. On many of them, light tuning of a boosted-tree model mattered more than the choice between trees and networks, and boosting kept an edge on larger data and on skewed or heavy-tailed features. TabArena (Erickson et al., NeurIPS 2025), a benchmark that is kept up to date as models appear, found boosted trees still strong, foundation models ahead on smaller data, and ensembles that mix model families ahead of both.

A tabular foundation model is a transformer trained once, mostly on synthetic tables; it reads the training rows as context and predicts new rows without being fitted to them. TabPFN-2.5 (2025) accepts up to 50,000 rows and 2,000 features; TabICLv2 (Qu et al., 2026) and TabPFN-3.5 (2026) followed. Most benchmark tables, though, have independent rows. BeyondArena (Purucker et al., NeurIPS 2026) collected 142 data sets that include grouped, temporal, large and high-dimensional ones. Foundation models excel on the tiny to medium independent tables; elsewhere trees and tuned networks still lead. The report on TabPFN-3.5 claims the best overall score on that benchmark, and still finds tuned networks ahead on grouped, temporal and large data. The flights of this chapter are all three.

### Why models that fit their training data perfectly can predict well

A forest of fully grown trees fits its training data almost perfectly, AdaBoost after enough rounds exactly, and both predict well. Wyner et al. (2017) call them interpolating classifiers. A wrong label spoils the prediction only in a tiny neighbourhood of its own point, and averaging many such fits smooths the spikes away. They conclude that boosting should be used like a forest, with large trees and without early stopping.

This chapter’s runs show where that advice ends. The error rate of AdaBoost did not suffer after the training error reached zero (the Python section). The log loss of gradient boosting on the flights did: more trees pushed the probabilities towards 0 and 1 long after the decisions had settled (In practice, part 3). A second line of work links boosting to kernel methods: Ustimenko, Beliakov and Prokhorenkova (2022) show that boosting with randomized symmetric trees converges to a kernel ridge regression, and so to the posterior mean of a Gaussian process.

### From a number to a distribution, and to a cause

- **Quantile regression forests** (Meinshausen, 2006) keep the training targets in every leaf instead of their mean. The forest then gives each new case a weighted sample of similar cases, from which any quantile can be read.
- **NGBoost** (Duan et al., 2020) boosts all parameters of a predicted distribution at once, using natural gradients. XGBoost 3.5 added an objective in the same spirit, `reg:normal`, which fits a mean and a variance.
- **Causal forests** (Wager and Athey, 2018) and **generalized random forests** (Athey, Tibshirani and Wager, 2019) use the forest to decide which training cases count as similar, and estimate from them how the effect of a treatment varies with x, with confidence intervals. Their trees are honest: one part of the sample chooses the splits, another estimates the leaves.

### Explaining an ensemble

TreeSHAP (Lundberg et al., 2020) computes exact Shapley values for tree ensembles in polynomial time, and XGBoost, LightGBM and CatBoost each include a version of it. XGBoost has since replaced its implementation with one based on numerical quadrature, which its release notes describe as faster and more accurate. What the values mean is a separate question. They depend on how a feature is “removed”, and correlated features share credit by convention. They describe the model, not the world the model learned from.

### Open questions

- Will foundation models overtake boosted trees on tables whose rows are grouped, drift over time or run into the millions?
- Is there a boosting method that withstands label noise in theory and is as fast and accurate as the convex ones in practice?
- How should a model treat a category with thousands of values that keep changing, such as customers or aircraft?
- Can one ensemble deliver calibrated probabilities, honest intervals and the best ranking at once, without spending data on validation?

## Summary

### Key results

- A tree ensemble predicts with a sum of trees. A forest averages deep trees that grow independently on bootstrap samples with random features. Boosting adds small trees one after another, each fitted to the gradient of the loss so far.
- Averaging brings the variance down to ρσ² + (1 − ρ)σ²/B and leaves the bias alone. Random features lower ρ. More trees cannot make a forest overfit.
- Boosting is gradient descent on the predictions. It lowers the bias, and it needs small steps and a stopping rule. XGBoost also uses the curvature, for the leaf values and for the splits.
- AdaBoost is boosting with the exponential loss. Its training error falls exponentially as long as every weak classifier beats a coin, and its margins grow even after that. A few wrong labels can ruin a vote of stumps.
- The split decides more than the model. On 327,346 flights random rows promised an AUC of 0.79, and new days gave 0.72. A forest’s out-of-bag score leaks in the same way.
- The four boosting libraries tie with near-default settings. The learning rate with early stopping, the size of the trees and column sampling are the knobs worth turning, and averaging different models gained more than any of them.
- A category with thousands of values needs a cross-fitted or ordered encoding, or no place in the model. Class weights break the probabilities.
- With histograms, 100 trees on a million rows take 10 to 15 seconds on one thread. A small Rust reader answers from an XGBoost model in 7 microseconds per row.
- Foundation models lead on small tables with independent rows. On grouped, temporal and large tables, trees and tuned networks still do.

### Numbers from this chapter

| Result | Value | Source |
| --- | --- | --- |
| Majority of 25 independent voters, each right 60% of the time | Right 84.6% of the time | `worked_example.py` |
| One tree, bagging, random forest on breast cancer | 91.5%, 93.0%, 94.4% correct | `forest.py` |
| Boosting from scratch against XGBoost’s exact method | The same trees; margins within 3 × 10⁻⁶ in Python, identical in Rust | `gbdt.py`, `ensembles-rs` |
| AdaBoost on breast cancer | Last training mistake in round 31; test error 4.1% after 200 rounds | `adaboost.py` |
| Flights, AUC by kind of split | Random rows 0.786, other days 0.722, later months 0.688 | `practice.py` |
| Flights, log loss on five folds of days | Boosting 0.4947 to 0.4959, forest 0.4940, logistic regression 0.5109, constant 0.5573 | `practice.py` |
| Best number of trees on the flights | 42, 120 and 474 for learning rates of 0.3, 0.1 and 0.03 | `practice.py` |
| Aircraft (4,037 values) encoded by its share of late flights | Log loss +0.0099; cross-fitted −0.0002 | `practice.py` |
| Learning rate 0.1 instead of 1 | The same bias, a variance of 1.5 instead of 8.6 | `theory.py` |
| 5% of the labels flipped | Errors: AdaBoost with stumps 37%, boosting with depth 6 1.0%, forest 1.4% | `theory.py` |
| 100 boosted trees, 1,000,000 rows, one thread | 10–15 s in scikit-learn, XGBoost, LightGBM and `ensembles-rs`; 23–30 s in CatBoost | `timings.py`, `ensembles-rs` |
| One prediction with about 100 boosted trees | 7 µs from Rust; 74–225 µs for a call to XGBoost from Python | `ensembles-ext`, `timings.py` |

### Formula sheet

| Concept | Formula |
| --- | --- |
| Tree ensemble | F(x) = F₀ + Σ\_m β\_m f\_m(x) |
| Variance of an average of B trees | ρσ² + (1 − ρ)σ²/B |
| Share of rows a bootstrap sample misses | (1 − 1/n)ⁿ → 1/e ≈ 0.368 |
| AdaBoost’s vote | α = ½ log((1 − ε)/ε) |
| AdaBoost’s new weights | w/(2ε) for mistakes, w/(2(1 − ε)) for the others |
| AdaBoost’s training bound | ∏\_m 2√(ε\_m(1 − ε\_m)) ≤ exp(−2Σ\_m γ\_m²), γ = ½ − ε |
| Squared error | g = F − y, h = 1 |
| Logistic loss | g = p − y, h = p(1 − p) |
| Best leaf value | w\* = −G/(H + λ) |
| Gain of a split | ½\[G\_L²/(H\_L + λ) + G\_R²/(H\_R + λ) − G²/(H + λ)\] − γ |
| Boosting step | F\_m = F\_{m−1} + ν f\_m |
| L2 boosting shrinks the residual | \|r − νf\|² = (1 − ν(2 − ν)cos²θ) \|r\|² |
| Breiman’s bound for a forest | error ≤ ρ̄(1 − s²)/s² |
| Ordered target statistic | (sum of y over earlier rows of the category + aP)/(their number + a) |

### Glossary

| Term | Meaning |
| --- | --- |
| Bootstrap sample | n rows drawn with replacement from n rows |
| Bagging | Averaging models trained on bootstrap samples |
| Out-of-bag | Said of a row that a tree’s bootstrap sample missed; its predictions give a free validation score |
| Random forest | Bagged trees that see a few random features at every split |
| Weak classifier | One that does a little better than chance on weighted data |
| Edge | How much better than ½ a weak classifier’s weighted error is |
| Margin | In voting, the lead of the right class; in boosting libraries, the raw sum of the trees before it becomes a probability |
| Learning rate, shrinkage | The factor ν < 1 on every boosting step |
| Early stopping | Stopping when the loss on validation data has not improved for a number of rounds, the patience |
| Histogram, bins | Values cut into at most 256 ranges, with sums of g and h per range |
| Best leaf first, leaf-wise | Splitting the leaf with the largest gain next, whatever its level |
| Symmetric, oblivious tree | A tree that asks the same question at every node of a level |
| GOSS, EFB | LightGBM’s sampling of rows by gradient, and its bundling of sparse features |
| Target encoding | Replacing a category by a statistic of the target |
| Cross-fitting | Computing that statistic for a row without the row’s own fold |
| Prediction shift | Training predictions that differ in distribution from new ones, because a row’s label leaked into them |
| SHAP values | Contributions of the features that add up to one prediction |
| Stacking | Training a model on the predictions of other models |

### Cheat sheet

| Situation | What to do |
| --- | --- |
| A first model for a table | Logistic regression and a random forest with leaves of 5 to 20 rows, then boosting |
| First settings for boosting | Learning rate 0.1, the library’s tree size, early stopping with 50 rounds of patience |
| Worth tuning after that | Tree size, the share of features per split or tree, then a rate of 0.03 |
| Rows in groups, or ordered in time | Hold out whole groups or the latest period, for early stopping as well as for the test |
| A category with few values | The library’s categorical support |
| A category with thousands of values | Compare leaving it out, a cross-fitted statistic and CatBoost |
| A rare class | No weights; log loss and precision–recall; a threshold from the costs |
| Missing values | Leave them in; every split learns a side for them |
| Doubtful labels | A forest or deeper trees, fewer rounds, and a clean sample to check |
| Which features matter | Shuffle them on held-out groups; use SHAP values for single predictions |
| Microseconds per prediction | Fewer trees, and a compiled reader of the model file |
| A small table with independent rows | Also try a tabular foundation model |

## Exercises

Eighteen exercises, three per level. The numbers in the answer sketches are printed by `exercises_check.py` in the [code bundle](code/), unless they come from an output shown in the chapter.

**L1: concepts**

1. Ten friends guess whether a stock will rise, each right 60% of the time. When does it help to ask them all and take the majority, and when not? What do bootstrap samples and random features change about the friends?
2. Why does a forest use deep trees and boosting shallow ones? Predict what happens if you swap them.
3. You add 1,900 trees to a finished ensemble of 100. What happens to the training error and the test error of a random forest, and of gradient boosting?

**L2: computing**

4. A bootstrap sample is drawn from n = 4 rows. With what probability does it miss a given row, and how many distinct rows does it hold on average?
5. One round of AdaBoost on ten points with equal weights: the weak classifier makes three mistakes. Compute its vote, the new weights, and the factor by which the bound on the training error shrinks.
6. In a round of boosting with the logistic loss, a leaf holds three positives and one negative, all predicted p = ½ so far. Compute the leaf value for λ = 0 and λ = 1, and the new p with a learning rate of 0.3.

**L3: deriving**

7. Show that the best constant F₀ is the mean for squared error, the median for absolute error, and the log-odds of the share of ones for the logistic loss.
8. Derive g, h and the leaf value for the Poisson loss ℓ = e^F − yF. A leaf holds the counts 0, 2, 3 and 1 and starts from F = 0. How many Newton steps does it take to reach the best constant to six digits?
9. Show that the squared error of an average equals the mean squared error of its members minus their spread around the average. What does that say about choosing the members of an ensemble?

**L4: proving and estimating**

10. Every weak classifier has an edge of at least γ = 0.1 on n = 398 points. After how many rounds must AdaBoost’s training error be zero? Compare with the run of `adaboost.py`.
11. Estimate the number of histogram updates for 100 trees of depth 6 on 1,000,000 rows with 20 features, with and without the subtraction trick, and the time per update that the measured fit implies.
12. Use ρ and σ² from part 1 of `theory.py`: how many trees bring the variance of a forest within 5% of its floor? Why does a forest with fewer features per split need more trees?

**L5: designing**

13. A bank wants to predict default on 2 million loans made over 8 years, 2% of which defaulted, for decisions that a customer can contest. Design the split, the model, its constraints, the treatment of the rare class and the monitoring.
14. A recommendation service scores 200 candidates for each of 5,000 requests per second with 1,000 trees of depth 6. Estimate the number of cores from this chapter’s measurements, and name four ways to need fewer.
15. Estimate the number of nodes of a forest of 200 trees with leaves of at least 20 rows, trained on 195,000 flights, and of a booster with 103 trees of depth 6. Which is larger, and by how much?

**L6: researching**

16. Design a benchmark that would show whether a tabular foundation model beats your boosted trees on your own data. Which split, which tuning budget, which metrics, and how many data sets?
17. Long and Servedio’s theorem needs weak classifiers that are fixed in advance. Which of its assumptions do depth-6 trees break? Would a non-convex loss rescue stumps, and at what price?
18. “Boosting should be used like a random forest: large trees, no early stopping” (after Wyner et al., 2017). Test the claim on data with clean and with noisy labels, once with the error rate and once with the log loss.

### Answer sketches

**1.** If they judge independently, the majority beats every one of them: 68% for five friends, 85% for 25 (worked example, step 1). If they all read the same newspaper, the majority is one friend, 60%. Bootstrap samples and random features give every tree a slightly different newspaper, and make each tree slightly less well informed.

**2.** Averaging leaves the bias as it is, so a forest needs trees with little bias: deep ones. Boosting removes the bias itself, round by round, and deep trees leave it nothing to fit but noise. On Friedman’s data with 200 trees (the noise alone gives an error of 1), stumps, depth-3 trees and full trees give test errors of 18.1, 10.5 and 5.1 in a forest, and of 3.7, 2.6 and 9.9 in boosting.

**3.** The forest hardly moves: on the same data the training error goes from 0.75 to 0.68 and the test error from 5.17 to 5.03. In boosting the training error goes to zero (0.61 to 0.00), and the test error may go either way: here, with little noise, down from 2.83 to 2.61; on the flights, up.

**4.** (3/4)⁴ = 81/256 = 0.316, and 4 (1 − 81/256) = 2.73 distinct rows.

**5.** ε = 0.3 gives the vote ½ log(7/3) = 0.4236. The mistakes get 0.1/(2 × 0.3) = 1/6 each, the others 0.1/(2 × 0.7) = 1/14 each, so each group holds half of the weight. The factor is 2√(0.3 × 0.7) = 0.917.

**6.** G = 3 × (−½) + ½ = −1 and H = 4 × ¼ = 1. The leaf value is 1 for λ = 0 and ½ for λ = 1; the new p is σ(0.3) = 0.574 or σ(0.15) = 0.537, on the way to the leaf’s share of 0.75.

**7.** Set the derivative of Σ ℓ(yᵢ, c) to zero. Squared error: Σ(c − yᵢ) = 0, the mean. Absolute error: the number of targets below c must equal the number above it, the median. Logistic: Σ(σ(c) − yᵢ) = 0, so σ(c) is the share of ones.

**8.** g = e^F − y and h = e^F, so with λ = 0 the leaf value is w = (ȳ − μ)/μ, where μ = e^F. From F = 0 the steps reach 0.5, 0.409796, 0.405474 and 0.405465 = log(3/2): four steps. A boosting round takes only the first one, times the learning rate.

**9.** Expand (f\_b − y)² around the average: the cross term sums to zero, so the mean over b is (average − y)² plus the spread. On diabetes, 100 trees have a mean squared error of 6,849 and a spread of 3,413; the difference, 3,437, is the forest’s error. The average is never worse than its members are on average, and it gains most from members that are accurate and disagree.

**10.** log(398)/(2 × 0.1²) = 299.3, so after 300 rounds. In the run the smallest edge is 0.059, but most are far larger: the bound falls below 1/398 in round 67, and the last training mistake is in round 31.

**11.** Every level visits every row once per feature: 100 × 6 × 10⁶ × 20 = 1.2 × 10¹⁰ updates. With subtraction, the root level is counted in full and at most half of each level below it: 100 × 3.5 × 2 × 10⁷ = 7 × 10⁹. `ensembles-rs` needs 9.5 to 14.7 seconds for the fit, so 1.4 to 2.1 nanoseconds per update, everything else included.

**12.** (1 − ρ)σ²/B ≤ 0.05 ρσ² gives B ≥ 20(1 − ρ)/ρ: 160, 289, 450 and 778 trees for 10, 5, 3 and 1 features per split. The less alike the trees, the lower the floor and the larger the part of the variance that only averaging removes.

**14.** 5,000 × 200 × 1,000 = 10⁹ tree evaluations per second. In the batch timings one evaluation takes about 2 nanoseconds in CatBoost, 10 to 12 in XGBoost and 21 to 33 in `ensembles-rs`, so 2, 12 or 33 cores. To need fewer: a higher learning rate with early stopping, symmetric trees, a small first model that cuts 200 candidates to 20, and a cache for popular items.

**15.** A bootstrap sample holds about 123,000 distinct flights. With 28 of them per leaf on average, a tree has about 4,400 leaves and 8,700 nodes, and the forest 1,747,678. A tree of depth 6 has at most 127 nodes, and the 103 trees of the booster have 11,329 in all: 150 times fewer.

### Unsolved exercises

Exercises 13 and 16 to 18 have no sketch: they are open. The Architecture section holds most of what 13 needs, and `theory.py`, part 6, is a starting point for 17 and 18.

## Interview questions

Typical questions by level, with the points a strong answer makes.

### L2: junior

**What is the difference between bagging and boosting?** Bagging grows deep trees independently on bootstrap samples and averages them, which lowers the variance and leaves the bias alone. Boosting grows small trees one after another, each fitted to the errors (the gradient) of the sum so far, which lowers the bias; a small learning rate keeps the variance in check. Bagging runs in parallel and does not get worse with more trees. Boosting is sequential and needs a stopping rule.

**What is the out-of-bag error?** A bootstrap sample misses about 37% of the rows. Predict every row with the trees that did not see it, and you have a validation score without a validation set, as long as the rows are independent. Grouped rows leak: on this chapter’s flights it promised an AUC of 0.77, and new days gave 0.72.

**How do you choose the learning rate and the number of trees?** Together. Fix a small rate, 0.1 or less, and let early stopping find the number of trees on validation data that look like deployment. A rate three times smaller needs three to four times as many trees and usually ends slightly better.

### L3: mid-level

**Why does a random forest draw random features at every split?** The variance of an average of B trees is ρσ² + (1 − ρ)σ²/B, and more trees remove only the second term. Random features lower ρ, because the trees can no longer all start with the same strong feature. The price is weaker single trees.

**How does XGBoost choose a split and a leaf value?** It expands the loss to second order. With G and H the sums of gradients and curvatures, a leaf predicts −G/(H + λ), and a split gains ½\[G\_L²/(H\_L + λ) + G\_R²/(H\_R + λ) − G²/(H + λ)\] − γ. Missing values are tried on both sides, and the better side becomes the default.

**A categorical feature has 4,000 values. What do you do?** Check on held-out groups whether it helps at all. If it does, use a cross-fitted or ordered target statistic, or one-hot splits. Never use the mean target of the training rows themselves, because each row’s own label leaks into its encoding. Native grouping of so many categories leaks too, more quietly. On the flights both made the model clearly worse than leaving the column out.

**One class is rare. Do you weight it?** Not if you need probabilities. Weights shift them, and in this chapter they also misled early stopping. Train on the data as they are, evaluate with the log loss and a precision–recall curve, and set the threshold from the costs (12.4). If training is too slow, sample the common class and correct the intercept.

### L4: senior

**Can a random forest overfit? Can boosting?** More trees cannot make a forest overfit, because its error converges to that of the infinite forest. The infinite forest can still be too flexible for the noise, so tune the leaf size. Boosting drives the training loss towards zero, and the test loss usually passes through a minimum. On the flights it lay at 120 trees for a rate of 0.1; with a rate of 0.3 and 1,000 trees the model was worse than a constant.

**Prove that AdaBoost’s training error goes to zero.** The average of e^{−yF} over the training points is at least the training error and equals the product of the normalizers Z\_m = 2√(ε\_m(1 − ε\_m)) ≤ e^{−2γ\_m²}. If every edge γ\_m is at least γ > 0, the product is at most e^{−2γ²M}, which falls below 1/n after log(n)/(2γ²) rounds.

**Why do wrong labels hurt boosting with a convex loss?** The loss charges at least proportionally for being far on the wrong side, so a few flipped labels keep pulling the vote. Long and Servedio (2010) show that for any noise rate there is a simple data set on which convex boosting of weak classifiers does no better than a coin. Deeper trees, a forest and cleaner labels all help.

**Where does the training time go, and what do LightGBM’s tricks save?** Into building histograms: rows times features for every level. Subtraction saves at least half below the root, sampling by gradient cuts the rows, bundling cuts the features, and growing the best leaf first spends the splits where they pay.

### L5: staff and principal

**The offline AUC is 0.79, and in production it is 0.72. Where do you look?** First at the split. Random rows from the same days, customers or machines let the model recognize the group; on this chapter’s flights that alone explains exactly this gap. Then at features that are only known after the event, at differences between training and serving (category codes, units, missing values, a < in place of a ≤), and last at drift.

**Should a tabular foundation model replace your boosted trees?** Ask your own data, with your own split. Benchmarks favour foundation models on tables with up to tens of thousands of independent rows, and trees or tuned networks on grouped, temporal and large ones. Then weigh latency, the cost of GPUs, the licence, and what it takes to explain and reproduce a prediction. Averaging the two can beat both.

**You must score a million rows per second with 1,000 trees of depth 6. How many cores, and what would you change?** That is a billion tree evaluations per second. In this chapter’s measurements one tree costs about 2 nanoseconds per row in CatBoost, 10 to 12 in XGBoost and 21 to 33 in our own Rust code, so between 2 and 33 cores. To need fewer, use fewer trees (a higher rate with early stopping), symmetric trees, scoring in blocks of rows, and a cheap first model that discards most rows before the large one sees them.

## Further reading

One recommendation per need, then everything else this chapter cites.

| Source | Why read it | Level |
| --- | --- | --- |
| scikit-learn user guide, section 1.11 Ensembles (scikit-learn.org) | Forests, histogram boosting, stacking and voting as implemented, with the parameters that matter | L2 |
| XGBoost documentation, “Introduction to Boosted Trees” (xgboost.readthedocs.io) | The second-order objective in two pages, by its authors | L2 |
| Hastie, Tibshirani and Friedman, *The Elements of Statistical Learning*, 2nd ed., Springer, 2009, chapters 10 and 15 | Boosting and random forests in depth; the reference treatment | L3 |
| Breiman, “Random forests”, Machine Learning 45(1):5–32, 2001 | The original: strength, correlation and out-of-bag estimates | L4 |
| Friedman, “Greedy function approximation: a gradient boosting machine”, Annals of Statistics 29(5):1189–1232, 2001 | Boosting as gradient descent in function space, with shrinkage | L4 |
| Chen and Guestrin, “XGBoost: a scalable tree boosting system”, KDD 2016 | The second-order gain, missing values and the engineering behind the speed | L4 |
| Ke et al., “LightGBM: a highly efficient gradient boosting decision tree”, NIPS 30, 2017 | Histograms, leaf-wise growth, sampling by gradient, feature bundling | L4 |
| Prokhorenkova et al., “CatBoost: unbiased boosting with categorical features”, NeurIPS 31, 2018 | Target leakage in encodings and in boosting itself, and the ordered cure | L4 |
| McElfresh et al., “When do neural nets outperform boosted trees on tabular data?”, NeurIPS 2023, Datasets and Benchmarks | When the choice of model matters, and when tuning matters more | L5 |
| Purucker et al., “Beyond IID: how general are tabular foundation models, really?”, NeurIPS 2026 (arXiv:2606.30410) | Foundation models against trees on grouped, temporal and large tables | L6 |

Also cited: Wolpert, “Stacked generalization”, Neural Networks 5(2):241–259, 1992; Breiman, “Bagging predictors”, Machine Learning 24(2):123–140, 1996; Freund and Schapire, “A decision-theoretic generalization of on-line learning and an application to boosting”, Journal of Computer and System Sciences 55(1):119–139, 1997; Friedman, Hastie and Tibshirani, “Additive logistic regression: a statistical view of boosting”, Annals of Statistics 28(2):337–374, 2000; Mason, Baxter, Bartlett and Frean, “Boosting algorithms as gradient descent”, NIPS 12, 1999, pp. 512–518; Friedman, “Stochastic gradient boosting”, Computational Statistics & Data Analysis 38(4):367–378, 2002; Schapire, Freund, Bartlett and Lee, “Boosting the margin: a new explanation for the effectiveness of voting methods”, Annals of Statistics 26(5):1651–1686, 1998; Bühlmann and Yu, “Boosting with the L2 loss: regression and classification”, Journal of the American Statistical Association 98(462):324–339, 2003; Zhang and Yu, “Boosting with early stopping: convergence and consistency”, Annals of Statistics 33(4):1538–1579, 2005; Bartlett and Traskin, “AdaBoost is consistent”, JMLR 8:2347–2368, 2007; Long and Servedio, “Random classification noise defeats all convex potential boosters”, Machine Learning 78(3):287–304, 2010; Scornet, Biau and Vert, “Consistency of random forests”, Annals of Statistics 43(4):1716–1741, 2015; Geurts, Ernst and Wehenkel, “Extremely randomized trees”, Machine Learning 63(1):3–42, 2006; Meinshausen, “Quantile regression forests”, JMLR 7:983–999, 2006; Wyner, Olson, Bleich and Mease, “Explaining the success of AdaBoost and random forests as interpolating classifiers”, JMLR 18(48):1–33, 2017; Wager and Athey, “Estimation and inference of heterogeneous treatment effects using random forests”, Journal of the American Statistical Association 113(523), 2018; Athey, Tibshirani and Wager, “Generalized random forests”, Annals of Statistics 47(2), 2019; Lundberg et al., “From local explanations to global understanding with explainable AI for trees”, Nature Machine Intelligence 2, 2020; Duan et al., “NGBoost: natural gradient boosting for probabilistic prediction”, ICML 2020; Ustimenko, Beliakov and Prokhorenkova, “Gradient boosting performs Gaussian process inference”, arXiv:2206.05608, 2022; Erickson et al., “TabArena: a living benchmark for machine learning on tabular data”, NeurIPS 2025, Datasets and Benchmarks (arXiv:2506.16791); TabPFN-2.5, arXiv:2511.08667, 2025; Qu, Holzmüller, Varoquaux and Le Morvan, TabICLv2, arXiv:2602.11139, 2026; TabPFN-3.5, arXiv:2609.17895, 2026.

**Companion code.** Every listing in this chapter is in the [code bundle](code/): the `python/` folder and two Rust crates, `ensembles-rs`, dependency-free, and `ensembles-ext`, which tests linfa-ensemble and perpetual and reads XGBoost models. The README gives the run order, versions and machine.

---

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.8 Decision trees](../08-decision-trees/README.md) · [12.10 Clustering →](../10-clustering/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
