# 12.6 k-NN and naive Bayes

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.5 Statistical learning theory](../05-statistical-learning-theory/README.md) · [12.7 SVMs and kernel methods →](../07-svms-and-kernel-methods/README.md) · [Code](code/)

Two of the oldest classifiers still in use answer the same question in opposite ways. k-nearest neighbours keeps every training example and labels a new point by the examples closest to it. Naive Bayes keeps only a few counts per class and labels a new point by which class would most likely have produced it. This chapter builds both from scratch, measures where each wins, and uses them to explain the difference between instance-based and model-based learning, and between generative and discriminative models.

## Level map

Read up to your level, then skim the next one. Each layer assumes the ones before it.

| Level | Read | You will be able to |
| --- | --- | --- |
| L1 | The big idea | Explain how k-NN and naive Bayes classify, why k-NN needs scaled features and naive Bayes needs smoothing, and when to reach for each |
| L2 | Formal setup, worked example, Python | Write the k-NN rule and the naive Bayes factorization, compute both by hand, and implement both from scratch so that they match scikit-learn |
| L3 | Derivations, in practice, Rust | Derive the naive Bayes estimates and its linear decision rule, choose k, scaling and smoothing inside cross-validation, calibrate naive Bayes, and build a k-d tree in Rust |
| L4 | Theory and proofs, at scale | State the Cover–Hart bound and Stone’s consistency theorem, explain the curse of dimensionality and the Ng–Jordan comparison, and choose between brute force, trees and approximate indexes |
| L5 | Architecture and trade-offs | Decide when an instance-based, a generative or a discriminative model fits a product, and design a nearest-neighbour service around an index |
| L6 | Frontier | Explain retrieval-based language models, billion-scale vector search, hubness, and where generative classifiers stand today |

**Prerequisites**

| Chapter | Used in | From level |
| --- | --- | --- |
| [12.3 Logistic regression and GLMs](../03-logistic-regression-and-glms/README.md) | The discriminative partner of naive Bayes; log-odds | L2 |
| [12.4 Evaluation and metrics](../04-evaluation-and-metrics/README.md) | Cross-validation, log loss, calibration | L2 |
| [12.5 Statistical learning theory](../05-statistical-learning-theory/README.md) | Bayes error, bias and variance, learning curves | L2 |
| [1.7 Probability](../../part-01-mathematical-foundations/07-probability.md) and [1.8 Statistics and inference](../../part-01-mathematical-foundations/08-statistics-and-inference.md) | Bayes’ rule, the normal distribution, maximum likelihood | L2 |
| [1.2 Vectors and matrices](../../part-01-mathematical-foundations/02-vectors-and-matrices.md) | Distances and dot products | L2 |
| [2.3 NumPy and vectorization](../../part-02-programming-and-tools/03-numpy-and-vectorization.md) | Python | L2 |
| [1.11 High-dimensional geometry](../../part-01-mathematical-foundations/11-high-dimensional-geometry.md) | Concentration of distances | L4 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |

## [L1] The big idea

There are two natural ways to guess the label of something new. You can find the labelled examples that look most like it and copy their answer. Or you can learn, for each label, what its examples tend to look like, and ask which label best explains the new one. The first is k-nearest neighbours; the second, in its simplest form, is naive Bayes.

**k-nearest neighbours (k-NN).** Keep every training example. To classify a new point, measure its distance to all of them, take the k closest, and let them vote. There is no training step at all: the data is the model. With k = 1 the classifier copies its single nearest neighbour, so it gets every training example right and is thrown off by every noisy one. With a large k it averages over a wide region and blurs real boundaries. k is the knob between overfitting and underfitting, exactly as in 12.5.

**Distance is a choice.** “Closest” depends on how features are measured. In the worked example below, a fruit’s width in centimetres and its weight in grams go into the same distance. Weights differ by tens of grams, while the whole gap between an apple’s width and a pear’s is about one centimetre, so the weight decides the distance and the more useful width is ignored. Putting each feature on the same scale changes the answer. For k-NN, scaling is not a detail; it is part of the model.

**Naive Bayes.** For each class, learn a simple description of each feature on its own: how often the word “free” appears in spam, the typical width of an apple. Then, for a new example, multiply the class’s base rate by the probability of each of its features under that class, and pick the class with the largest product. The “naive” part is the assumption that, within a class, features are independent of each other. They rarely are, yet the classifier often works well anyway, because it only needs the right class to come out on top, not the right probability.

**Two failure modes of naive Bayes.** A word that never appeared in a class’s training messages gets probability zero there, and one zero wipes out the whole product, whatever the other words say. Adding a small pseudo-count to every word (smoothing) fixes that. And because correlated features are counted as if they were independent pieces of evidence, naive Bayes is overconfident: it says 0.9999 where 0.9 would be honest. Its ranking of classes is usually better than its probabilities.

**Instance-based against model-based.** k-NN is *lazy*: training costs nothing and every prediction searches the stored data, so memory and prediction time grow with the data set. Naive Bayes is *eager*: one pass over the data turns it into a few counts or means per class, and prediction costs the same whatever the training set’s size.

**Generative against discriminative.** Naive Bayes models how each class *generates* its features, p(x | y), and turns that around with Bayes’ rule. Logistic regression (12.3) models the answer directly, p(y | x). The generative model makes stronger assumptions; when they are roughly right it needs less data, and when they are wrong it settles at a worse error. This chapter measures both effects.

**Where they are used today.** Naive Bayes remains a fast, strong baseline for text: spam filtering, routing tickets, tagging documents. Nearest-neighbour search is everywhere: recommendations, duplicate detection, anomaly detection, and above all the retrieval step that feeds documents to language models (17.3 and 17.4). The hard part there is not the vote but finding the neighbours among billions of vectors fast, which is what the scale layer is about.

## [L2] Formal setup

**Data.** Training examples (x₁, y₁), …, (xₙ, yₙ) with xᵢ ∈ ℝᵈ and labels yᵢ ∈ {1, …, C}. A new point is x.

**Distances.** The Minkowski distance of order p covers the usual choices: p = 2 is Euclidean, p = 1 is Manhattan. For text and embeddings the cosine distance 1 − cos(x, x′) compares directions and ignores lengths.

```math
d_p(x, x') = \Big(\sum_{j=1}^{d} |x_j - x'_j|^p\Big)^{1/p}, \qquad d_{\cos}(x, x') = 1 - \frac{x^\top x'}{\|x\|\,\|x'\|}
```

**The k-NN rule.** Let N\_k(x) be the indices of the k training points closest to x. Each neighbour casts a vote with weight wᵢ: wᵢ = 1 (uniform) or wᵢ = 1/d(x, xᵢ) (distance weighting). The votes, normalized, are the k-NN estimate of the class probabilities, and the prediction is the class with the most votes. Ties in the vote go to the smallest label in scikit-learn; ties in distance at the k-th place are broken by the order of the search.

```math
\hat p(c \mid x) = \frac{\sum_{i \in N_k(x)} w_i\, \mathbb{1}[y_i = c]}{\sum_{i \in N_k(x)} w_i}, \qquad \hat y(x) = \arg\max_c \hat p(c \mid x)
```

For regression, the prediction is the (weighted) mean of the neighbours’ targets.

**The Bayes classifier.** If the true class probabilities η\_c(x) = P(y = c | x) were known, predicting the most probable class would give the smallest possible error, the Bayes error R\*. Every classifier in this chapter is a way of estimating η.

```math
h^*(x) = \arg\max_c \eta_c(x), \qquad R^* = \mathbb{E}\big[1 - \max_c \eta_c(X)\big]
```

**Bayes’ rule and the naive Bayes assumption.** With class priors π\_c = P(y = c) and class-conditional densities p(x | c), Bayes’ rule gives the posterior. Naive Bayes assumes that the features are independent given the class, so the class-conditional density is a product of one-dimensional densities, and the decision is a sum of logs.

```math
P(c \mid x) = \frac{\pi_c\, p(x \mid c)}{\sum_{c'} \pi_{c'}\, p(x \mid c')}, \qquad p(x \mid c) = \prod_{j=1}^{d} p(x_j \mid c), \qquad \hat y = \arg\max_c \Big[\log \pi_c + \sum_{j=1}^{d} \log p(x_j \mid c)\Big]
```

**Three event models.** What p(xⱼ | c) is depends on the features.

| Model | Features | p(xⱼ \| c) | Estimate |
| --- | --- | --- | --- |
| Gaussian | Real numbers | Normal with mean μ\_cj and variance σ²\_cj | Class mean and maximum-likelihood variance, plus a small ε |
| Bernoulli | Present or absent (0/1) | θ\_cj if xⱼ = 1, 1 − θ\_cj if xⱼ = 0 | (n\_cj + α) / (n\_c + 2α) |
| Multinomial | Counts (words, pixels) | θ\_cj for each occurrence, so θ\_cj^{xⱼ} | (N\_cj + α) / (N\_c + αd) |

Here n\_c is the number of training examples in class c, n\_cj the number of them with feature j present, N\_cj the total count of feature j in class c and N\_c = Σⱼ N\_cj. The prior is π̂\_c = n\_c / n. α > 0 is additive smoothing: α = 1 is Laplace’s rule, smaller values are Lidstone smoothing. The Bernoulli model also counts the absent features, which the multinomial model ignores.

**Normalizing in logs.** A product of hundreds of probabilities underflows to zero in floating point, so implementations keep the joint log-likelihoods a\_c = log π\_c + log p(x | c) and normalize with log-sum-exp, subtracting the largest one first:

```math
\log P(c \mid x) = a_c - \Big(m + \log \sum_{c'} e^{a_{c'} - m}\Big), \qquad m = \max_{c'} a_{c'}
```

**Generative and discriminative.** A generative classifier estimates p(x, y) = p(y) p(x | y) and classifies with Bayes’ rule; naive Bayes and Gaussian discriminant analysis are generative. A discriminative classifier estimates p(y | x), or the decision boundary itself, directly; logistic regression is discriminative. Naive Bayes with Bernoulli features, or with Gaussian features whose variances are shared by the classes, has a linear log-odds, the same form as logistic regression: the two are a *generative–discriminative pair* that differ only in how they fit the weights. k-NN is neither: it estimates η(x) locally, without a model of either kind.

**Library naming.**

| Concept | This chapter | scikit-learn 1.10 | Rust |
| --- | --- | --- | --- |
| Number of neighbours | k | `n_neighbors` | `k` in `k_nearest` (linfa-nn) |
| Vote weighting | uniform, 1/d | `weights="uniform" \| "distance"` | written by hand |
| Distance | d\_p, cosine | `metric`, `p` | `L2Dist` and others (linfa-nn) |
| Search method | brute force, k-d tree, ball tree | `algorithm="brute" \| "kd_tree" \| "ball_tree"`, `leaf_size` | `LinearSearch`, `KdTree`, `BallTree` (linfa-nn) |
| Gaussian naive Bayes | μ, σ², ε | `GaussianNB(var_smoothing=1e-9)` | `GaussianNb` (linfa-bayes) |
| Multinomial naive Bayes | θ, α | `MultinomialNB(alpha=1.0)` | `MultinomialNb` (linfa-bayes) |
| Bernoulli naive Bayes | θ, α, threshold | `BernoulliNB(alpha=1.0, binarize=0.0)` | `BernoulliNb` (linfa-bayes) |
| Joint log-likelihood | a\_c | `predict_joint_log_proba` | `joint_log_likelihood` (linfa-bayes) |

## [L2] Worked example

Six fruits and five short messages, small enough to do with a calculator. `worked_example.py` in the [code bundle](code/) repeats every step; the numbers below are its output.

**Step 1: k-NN on the raw features.** Three apples and three pears, each with a width in cm and a weight in g. The new fruit is 6.9 cm wide and weighs 168 g.

| Fruit | Class | Width (cm) | Weight (g) | Distance to the new fruit |
| --- | --- | --- | --- | --- |
| A1 | apple | 7.0 | 150 | 18.000 |
| A2 | apple | 7.4 | 170 | 2.062 |
| A3 | apple | 6.8 | 140 | 28.000 |
| P1 | pear | 6.0 | 175 | 7.058 |
| P2 | pear | 6.2 | 190 | 22.011 |
| P3 | pear | 5.8 | 165 | 3.195 |

For A2 the distance is √(0.5² + 2²) = 2.062: the weight difference of 2 g outweighs the width difference of 0.5 cm. The nearest fruit is A2, so 1-NN says apple. The three nearest are A2, P3 and P1, so 3-NN votes two to one for pear.

**Step 2: the same after standardizing.** Subtract each feature’s mean (6.5333 cm, 165.0 g) and divide by its standard deviation (0.5735 cm, 16.3299 g). Width differences are now divided by 0.5735 and weight differences by 16.3299, so width counts 28.5 times more, relative to weight, than before. The distances become A2 0.880, A1 1.116, P1 1.627, A3 1.723, P2 1.818, P3 1.927, and 3-NN votes two to one for apple. Width separates the classes cleanly (every apple is at least 6.8 cm wide, every pear at most 6.2 cm), and only on a common scale can it be heard.

**Step 3: Gaussian naive Bayes on the raw features.** Fit one normal distribution per class and feature, with the maximum-likelihood variance, and equal priors of 1/2.

| Class | Mean width | Variance | log p(width \| c) | Mean weight | Variance | log p(weight \| c) | log ½ + sum |
| --- | --- | --- | --- | --- | --- | --- | --- |
| apple | 7.0667 | 0.062222 | 0.2464 | 153.3333 | 155.5556 | −4.1339 | −4.5806 |
| pear | 6.0000 | 0.026667 | −14.2943 | 176.6667 | 105.5556 | −3.6043 | −18.5918 |

A width of 6.9 cm is 0.67 apple standard deviations from the apple mean but 5.5 pear standard deviations from the pear mean: log p(width | pear) is −14.29 against +0.25 for the apple, a gap of 14.5 nats that the weight, 0.53 nats in the pear’s favour, cannot close. The posterior is P(apple | x) = 1 / (1 + e^(−4.5806 + 18.5918)) = 1 − 8.2 × 10⁻⁷. Naive Bayes needed no scaling: each feature is judged against its own class variance, so its units cancel. A density can exceed 1, which is why log p(width | apple) is positive.

**Step 4: multinomial naive Bayes on text.** Five training messages over an 8-word vocabulary (free, lunch, meeting, money, now, prize, tomorrow, win):

| Class | Messages | Word counts | Total |
| --- | --- | --- | --- |
| spam | “win money now”, “free money free prize” | free 2, money 2, now 1, prize 1, win 1 | 7 |
| ham | “lunch tomorrow now”, “meeting tomorrow”, “free lunch meeting” | free 1, lunch 2, meeting 2, now 1, tomorrow 2 | 8 |

Classify “free money now” with Laplace smoothing, α = 1, so each word’s probability is (count + 1) / (total + 8):

```math
\begin{aligned}
\text{spam}: &\ \tfrac{2}{5}\cdot\tfrac{3}{15}\cdot\tfrac{3}{15}\cdot\tfrac{2}{15} = \tfrac{4}{1875} = 2.133\times10^{-3} \\
\text{ham}: &\ \tfrac{3}{5}\cdot\tfrac{2}{16}\cdot\tfrac{1}{16}\cdot\tfrac{2}{16} = \tfrac{3}{5120} = 5.859\times10^{-4} \\
P(\text{spam} \mid x) &= \frac{4/1875}{4/1875 + 3/5120} = 0.7845
\end{aligned}
```

Without smoothing (α = 0), “money” never occurs in ham, so the ham product is exactly 0 and P(spam) = 1 whatever the other words say. The message “free lunch now” shows the same problem from the other side: with α = 1 it is ham with probability 0.7120; with α = 0 the unseen “lunch” sets spam to 0.

**Step 5: why software works in logs.** A 1,000-word document multiplies 1,000 word probabilities. Even at 0.3 each the product is 10^−523, below the smallest positive double (about 4.9 × 10^−324): Python prints `0.3 ** 1000` as 0.0. Its logarithm, 1000 · ln 0.3 = −1203.9728, is an ordinary number.

## [L2] Python

Two scripts build both classifiers from NumPy alone and check them against scikit-learn 1.10. Every listing is followed by its saved output.

| Script | What it shows |
| --- | --- |
| `knn.py` | k-NN from scratch on three data sets; the effect of k on a problem whose Bayes error is known; the effect of feature scaling |
| `naive_bayes.py` | Gaussian, multinomial and Bernoulli naive Bayes from scratch; smoothing; what rescaling does to Gaussian naive Bayes |

**The data.** Three data sets that ship with scikit-learn, so nothing needs downloading: breast cancer (569 tumours, 30 measurements, 2 classes), wine (178 wines, 13 chemical measurements, 3 classes) and digits (1,797 handwritten digits as 8 × 8 images, pixel values 0 to 16, 10 classes). The k sweep uses simulated data: class 0 is a standard normal in two dimensions and class 1 a normal three times as wide, so the Bayes rule is a circle and the Bayes error can be computed exactly.

### k-NN from scratch: `knn.py`

The distance matrix comes from the identity ‖a − b‖² = ‖a‖² + ‖b‖² − 2aᵀb, which turns the work into one matrix product. `np.argpartition` finds the k smallest distances in each row in linear time; only those k are sorted.

```python
"""k-nearest neighbours from scratch: checked against scikit-learn, the effect of k on a
problem with a known Bayes error, and the effect of feature scaling."""

import csv
from math import exp, log

import numpy as np
from numpy.typing import NDArray
from sklearn.datasets import load_breast_cancer, load_digits, load_wine
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import MinMaxScaler, StandardScaler

Array = NDArray[np.float64]


def squared_distances(a: Array, b: Array) -> Array:
    """All squared Euclidean distances between rows of a and rows of b."""
    d = (a * a).sum(axis=1)[:, None] + (b * b).sum(axis=1)[None, :] - 2.0 * a @ b.T
    return np.maximum(d, 0.0)  # rounding can make tiny distances negative


class KNN:
    def __init__(self, k: int, weights: str = "uniform") -> None:
        self.k, self.weights = k, weights

    def fit(self, x: Array, y: NDArray[np.int64]) -> "KNN":
        self.x = x
        self.classes, self.y = np.unique(y, return_inverse=True)
        return self

    def kneighbors(self, q: Array) -> tuple[Array, NDArray[np.intp]]:
        d = squared_distances(q, self.x)
        # the k smallest distances in each row, in no particular order
        idx = np.argpartition(d, self.k - 1, axis=1)[:, : self.k]
        order = np.take_along_axis(d, idx, axis=1).argsort(axis=1, kind="stable")
        idx = np.take_along_axis(idx, order, axis=1)
        return np.sqrt(np.take_along_axis(d, idx, axis=1)), idx

    def predict_proba(self, q: Array) -> Array:
        dist, idx = self.kneighbors(q)
        if self.weights == "uniform":
            w = np.ones_like(dist)
        else:  # inverse distance; an exact match takes all the weight
            with np.errstate(divide="ignore"):
                w = 1.0 / dist
            exact = np.isinf(w).any(axis=1)
            w[exact] = np.isinf(w[exact]).astype(float)
        votes = np.zeros((len(q), len(self.classes)))
        rows = np.repeat(np.arange(len(q)), self.k)
        np.add.at(votes, (rows, self.y[idx].ravel()), w.ravel())
        return votes / votes.sum(axis=1, keepdims=True)

    def predict(self, q: Array) -> NDArray[np.int64]:
        # argmax returns the first maximum, so ties go to the smallest label, as in sklearn
        return self.classes[self.predict_proba(q).argmax(axis=1)]


print("1. From scratch against scikit-learn (70/30 split, brute-force search)")
print("   data            k  weights   accuracy  agree  max |proba diff|")
datasets = {
    "breast cancer": (load_breast_cancer(return_X_y=True), True),
    "wine": (load_wine(return_X_y=True), True),
    "digits": (load_digits(return_X_y=True), False),
}
for name, ((x_all, y_all), scale) in datasets.items():
    x_tr, x_te, y_tr, y_te = train_test_split(
        x_all, y_all, test_size=0.3, stratify=y_all, random_state=0
    )
    if scale:
        scaler = StandardScaler().fit(x_tr)
        x_tr, x_te = scaler.transform(x_tr), scaler.transform(x_te)
    for k in (1, 5, 15):
        for weights in ("uniform", "distance"):
            mine = KNN(k, weights).fit(x_tr, y_tr)
            ref = KNeighborsClassifier(
                n_neighbors=k, weights=weights, algorithm="brute"
            )
            ref.fit(x_tr, y_tr)
            pred = mine.predict(x_te)
            agree = (pred == ref.predict(x_te)).mean()
            diff = np.abs(mine.predict_proba(x_te) - ref.predict_proba(x_te)).max()
            acc = (pred == y_te).mean()
            if diff > 1e-12:  # which test points differ, and why
                gap = np.abs(mine.predict_proba(x_te) - ref.predict_proba(x_te))
                differ = gap.max(axis=1) > 1e-12
                d_sorted = np.sort(squared_distances(x_te, x_tr), axis=1)
                tied = d_sorted[:, k - 1] == d_sorted[:, k]
                ties_note = (
                    f"  <- {differ.sum()} test points differ, all with a distance tie at "
                    f"the k-th neighbour: {bool(np.all(tied[differ]))}"
                )
            else:
                ties_note = ""
            print(
                f"   {name:14} {k:2}  {weights:8}  {acc:8.4f}  {agree:5.3f}  {diff:.1e}"
                + ties_note
            )

print("\n2. The effect of k: two classes in 2-D, N(0, I) and N(0, 9I), equal priors")
SCALE = 3.0
t = 2 * SCALE**2 * log(SCALE**2) / (SCALE**2 - 1)  # Bayes boundary: |x|^2 = t
bayes = 0.5 * (exp(-t / 2) + 1 - exp(-t / (2 * SCALE**2)))  # |x|^2 / s^2 is chi^2_2
print(f"   Bayes rule: class 1 when |x|^2 > {t:.4f}; Bayes error {bayes:.4f}")
rng = np.random.default_rng(0)
N_TRAIN, N_TEST, REPS = 200, 20_000, 20
ks = [1, 3, 5, 7, 9, 15, 21, 31, 41, 51, 71, 101, 151, 199]


def sample(n: int) -> tuple[Array, NDArray[np.int64]]:
    y = np.repeat([0, 1], n // 2)
    x = rng.normal(size=(n, 2))
    x[y == 1] *= SCALE
    return x, y


x_test, y_test = sample(N_TEST)
train_err = np.zeros((REPS, len(ks)))
cv_err = np.zeros((REPS, len(ks)))
test_err = np.zeros((REPS, len(ks)))
folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
for r in range(REPS):
    x_tr, y_tr = sample(N_TRAIN)
    for j, k in enumerate(ks):
        model = KNN(k).fit(x_tr, y_tr)
        train_err[r, j] = (model.predict(x_tr) != y_tr).mean()
        test_err[r, j] = (model.predict(x_test) != y_test).mean()
        errs = []
        for a, b in folds.split(x_tr, y_tr):
            if k <= len(a):
                m = KNN(k).fit(x_tr[a], y_tr[a])
                errs.append((m.predict(x_tr[b]) != y_tr[b]).mean())
        cv_err[r, j] = np.mean(errs) if errs else np.nan
print(f"   {N_TRAIN} training points, {N_TEST:,} test points, {REPS} training sets")
print("     k   train    5-fold CV   test")
rows: list[list[str]] = []
for j, k in enumerate(ks):
    tr, te = train_err[:, j].mean(), test_err[:, j].mean()
    cv_mean = cv_err[:, j].mean()  # nan where k exceeds the training folds
    has_cv = not np.isnan(cv_mean)
    cv_txt = f"{cv_mean:9.4f}" if has_cv else "        -"
    print(f"   {k:3}  {tr:6.4f}  {cv_txt}  {te:7.4f}")
    rows.append([str(k), f"{tr:.5f}", f"{cv_mean:.5f}" if has_cv else "", f"{te:.5f}"])
best = int(np.argmin(test_err.mean(axis=0)))
best_cv = np.nanargmin(cv_err, axis=1)
print(f"   lowest mean test error at k = {ks[best]}: {test_err.mean(axis=0)[best]:.4f}")
picked = np.array([test_err[r, best_cv[r]] for r in range(REPS)])
chosen = [ks[i] for i in best_cv]
tally = ", ".join(f"k={k} x{chosen.count(k)}" for k in ks if chosen.count(k))
print(f"   k chosen by 5-fold CV on each training set: {tally}")
print(f"   mean test error with the CV choice: {picked.mean():.4f}")
with open("knn_k.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["k", "train_error", "cv_error", "test_error"])
    w.writerows(rows)

print(
    "\n3. Scaling: wine data, 13 features on different scales, 5-NN, 5-fold CV accuracy"
)
wine = load_wine()
x_w, y_w = wine.data, wine.target
ranges = np.ptp(x_w, axis=0)
lo, hi = int(ranges.argmin()), int(ranges.argmax())
print(
    f"   feature ranges: smallest {ranges[lo]:.2f} ({wine.feature_names[lo]}), "
    f"largest {ranges[hi]:.0f} ({wine.feature_names[hi]})"
)
folds5 = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
for label, model in [
    ("raw features", KNeighborsClassifier(5)),
    ("min-max scaled", make_pipeline(MinMaxScaler(), KNeighborsClassifier(5))),
    ("standardized", make_pipeline(StandardScaler(), KNeighborsClassifier(5))),
]:
    s = cross_val_score(model, x_w, y_w, cv=folds5)
    print(f"   {label:15} {s.mean():.4f} (folds {s.min():.3f}-{s.max():.3f})")
```

Output:

```text
1. From scratch against scikit-learn (70/30 split, brute-force search)
   data            k  weights   accuracy  agree  max |proba diff|
   breast cancer   1  uniform     0.9474  1.000  0.0e+00
   breast cancer   1  distance    0.9474  1.000  0.0e+00
   breast cancer   5  uniform     0.9474  1.000  0.0e+00
   breast cancer   5  distance    0.9474  1.000  2.2e-16
   breast cancer  15  uniform     0.9415  1.000  0.0e+00
   breast cancer  15  distance    0.9415  1.000  1.7e-16
   wine            1  uniform     1.0000  1.000  0.0e+00
   wine            1  distance    1.0000  1.000  0.0e+00
   wine            5  uniform     0.9630  1.000  0.0e+00
   wine            5  distance    0.9630  1.000  1.1e-16
   wine           15  uniform     0.9815  1.000  0.0e+00
   wine           15  distance    0.9815  1.000  1.1e-16
   digits          1  uniform     0.9833  1.000  0.0e+00
   digits          1  distance    0.9833  1.000  0.0e+00
   digits          5  uniform     0.9796  1.000  0.0e+00
   digits          5  distance    0.9815  1.000  0.0e+00
   digits         15  uniform     0.9741  1.000  6.7e-02  <- 2 test points differ, all with a distance tie at the k-th neighbour: True
   digits         15  distance    0.9778  1.000  5.8e-02  <- 2 test points differ, all with a distance tie at the k-th neighbour: True

2. The effect of k: two classes in 2-D, N(0, I) and N(0, 9I), equal priors
   Bayes rule: class 1 when |x|^2 > 4.9438; Bayes error 0.1623
   200 training points, 20,000 test points, 20 training sets
     k   train    5-fold CV   test
     1  0.0000     0.2270   0.2344
     3  0.1185     0.1975   0.1999
     5  0.1398     0.1935   0.1886
     7  0.1450     0.1913   0.1844
     9  0.1550     0.1913   0.1845
    15  0.1640     0.1978   0.1887
    21  0.1785     0.2120   0.1986
    31  0.2080     0.2480   0.2243
    41  0.2417     0.3018   0.2591
    51  0.2885     0.3608   0.3048
    71  0.3880     0.4647   0.4086
   101  0.4865     0.4978   0.4902
   151  0.5000     0.5000   0.5000
   199  0.5000          -   0.5000
   lowest mean test error at k = 7: 0.1844
   k chosen by 5-fold CV on each training set: k=1 x2, k=3 x5, k=5 x3, k=7 x4, k=9 x6
   mean test error with the CV choice: 0.1933

3. Scaling: wine data, 13 features on different scales, 5-NN, 5-fold CV accuracy
   feature ranges: smallest 0.53 (nonflavanoid_phenols), largest 1402 (proline)
   raw features    0.6633 (folds 0.611-0.714)
   min-max scaled  0.9719 (folds 0.944-1.000)
   standardized    0.9608 (folds 0.944-0.972)
```

**Reading it.**

- The from-scratch classifier makes the same predictions as scikit-learn in all 18 settings, and the same probabilities to 2 × 10⁻¹⁶, with one exception. On the digits with k = 15, two test points have their 15th and 16th nearest neighbours at exactly the same distance (pixel values are small integers, so ties are common), and the two implementations keep different ones. The rule “the k nearest” is not defined when the k-th place is tied; every implementation has to choose.
- With k = 1 the training error is zero, because every training point is its own nearest neighbour, yet the test error is the worst of the small k, 0.2344. The test error falls to 0.1844 at k = 7, 0.022 above the Bayes error, and climbs again as k grows: at k = 151 of 200 points every prediction is close to a majority vote of the whole training set, and the error is 0.5. From k = 31 on, the training error tracks the test error from below: the model underfits.
- Five-fold cross-validation finds the bottom of the curve without seeing the test set: on the 20 training sets it picked k between 1 and 9, and its choice cost 0.1933 on average, 0.009 more than the best k in hindsight.
- On the wine data, proline ranges over 1,402 units and the smallest feature over 0.53, so on raw features proline alone decides the distance and 5-NN is right on 0.6633 of the wines. Min-max scaling raises that to 0.9719 and standardizing to 0.9608.

### Naive Bayes from scratch: `naive_bayes.py`

The three models share their prediction code; each fills in only its joint log-likelihood, a\_c(x) from the formal setup, and `scipy.special.logsumexp` normalizes it.

```python
"""Gaussian, multinomial and Bernoulli naive Bayes from scratch, checked against
scikit-learn, with the smoothing parameter and the effect of rescaling features."""

from typing import Any

import numpy as np
from numpy.typing import NDArray
from scipy.special import logsumexp
from sklearn.datasets import load_breast_cancer, load_digits, load_wine
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import BernoulliNB, GaussianNB, MultinomialNB
from sklearn.preprocessing import StandardScaler

Array = NDArray[np.float64]


class NaiveBayes:
    """Shared prediction code: subclasses fill in the joint log-likelihood."""

    classes: NDArray[np.int64]
    log_prior: Array

    def _set_classes(self, y: NDArray[np.int64]) -> NDArray[np.intp]:
        self.classes, idx = np.unique(y, return_inverse=True)
        self.log_prior = np.log(np.bincount(idx) / len(y))
        return idx

    def joint_log_likelihood(self, x: Array) -> Array:
        raise NotImplementedError

    def predict_log_proba(self, x: Array) -> Array:
        jll = self.joint_log_likelihood(x)
        return jll - logsumexp(jll, axis=1, keepdims=True)  # normalize in log space

    def predict(self, x: Array) -> NDArray[np.int64]:
        return self.classes[self.joint_log_likelihood(x).argmax(axis=1)]


class Gaussian(NaiveBayes):
    def __init__(self, var_smoothing: float = 1e-9) -> None:
        self.var_smoothing = var_smoothing

    def fit(self, x: Array, y: NDArray[np.int64]) -> "Gaussian":
        idx = self._set_classes(y)
        eps = self.var_smoothing * x.var(axis=0).max()  # keeps variances above zero
        self.mean = np.array(
            [x[idx == c].mean(axis=0) for c in range(len(self.classes))]
        )
        self.var = np.array([x[idx == c].var(axis=0) for c in range(len(self.classes))])
        self.var += eps
        return self

    def joint_log_likelihood(self, x: Array) -> Array:
        out = []
        for c in range(len(self.classes)):
            ll = -0.5 * np.log(2 * np.pi * self.var[c]).sum()
            ll = ll - 0.5 * (((x - self.mean[c]) ** 2) / self.var[c]).sum(axis=1)
            out.append(self.log_prior[c] + ll)
        return np.column_stack(out)


class Multinomial(NaiveBayes):
    def __init__(self, alpha: float = 1.0) -> None:
        self.alpha = alpha

    def fit(self, x: Array, y: NDArray[np.int64]) -> "Multinomial":
        idx = self._set_classes(y)
        counts = np.array([x[idx == c].sum(axis=0) for c in range(len(self.classes))])
        smoothed = counts + self.alpha
        self.log_p = np.log(smoothed / smoothed.sum(axis=1, keepdims=True))
        return self

    def joint_log_likelihood(self, x: Array) -> Array:
        return x @ self.log_p.T + self.log_prior


class Bernoulli(NaiveBayes):
    def __init__(self, alpha: float = 1.0, threshold: float = 0.0) -> None:
        self.alpha, self.threshold = alpha, threshold

    def fit(self, x: Array, y: NDArray[np.int64]) -> "Bernoulli":
        idx = self._set_classes(y)
        b = (x > self.threshold).astype(float)
        k = len(self.classes)
        on = np.array([b[idx == c].sum(axis=0) for c in range(k)])
        n = np.bincount(idx).astype(float)[:, None]
        p = (on + self.alpha) / (n + 2 * self.alpha)
        self.log_p, self.log_q = np.log(p), np.log1p(-p)
        return self

    def joint_log_likelihood(self, x: Array) -> Array:
        b = (x > self.threshold).astype(float)
        return b @ self.log_p.T + (1 - b) @ self.log_q.T + self.log_prior


def compare(
    name: str,
    mine: NaiveBayes,
    ref: Any,  # a scikit-learn naive Bayes estimator
    x_tr: Array,
    y_tr: NDArray[np.int64],
    x_te: Array,
    y_te: NDArray[np.int64],
) -> None:
    ref.fit(x_tr, y_tr)
    pred = mine.predict(x_te)
    ref_pred = ref.predict(x_te)
    diff = np.abs(mine.predict_log_proba(x_te) - ref.predict_log_proba(x_te)).max()
    print(
        f"   {name:30} accuracy {(pred == y_te).mean():.4f}  "
        f"agree {(pred == ref_pred).mean():.3f}  max |log-proba diff| {diff:.1e}"
    )


def split(
    x: Array, y: NDArray[np.int64]
) -> tuple[Array, Array, NDArray[np.int64], NDArray[np.int64]]:
    a, b, c, d = train_test_split(x, y, test_size=0.3, stratify=y, random_state=0)
    return a, b, c, d


print("1. Gaussian naive Bayes, from scratch against sklearn.naive_bayes.GaussianNB")
for name, loader in (("breast cancer", load_breast_cancer), ("wine", load_wine)):
    x_tr, x_te, y_tr, y_te = split(*loader(return_X_y=True))
    g = Gaussian().fit(x_tr, y_tr)
    compare(name, g, GaussianNB(), x_tr, y_tr, x_te, y_te)
    scaler = StandardScaler().fit(x_tr)
    g_std = Gaussian().fit(scaler.transform(x_tr), y_tr)
    same = (g_std.predict(scaler.transform(x_te)) == g.predict(x_te)).mean()
    lp_diff = np.abs(
        g_std.predict_log_proba(scaler.transform(x_te)) - g.predict_log_proba(x_te)
    ).max()
    print(
        f"   {'':30} standardized first: accuracy "
        f"{(g_std.predict(scaler.transform(x_te)) == y_te).mean():.4f}, same predictions "
        f"{same:.3f}, max |log-proba change| {lp_diff:.1e}"
    )
    eps = 1e-9 * x_tr.var(axis=0).max()
    print(
        f"   {'':30} var_smoothing adds {eps:.1e} to every variance; "
        f"smallest per-class variance {(g.var - eps).min():.1e}"
    )
    g0 = Gaussian(var_smoothing=0.0).fit(x_tr, y_tr)
    g0_std = Gaussian(var_smoothing=0.0).fit(scaler.transform(x_tr), y_tr)
    lp0 = np.abs(
        g0_std.predict_log_proba(scaler.transform(x_te)) - g0.predict_log_proba(x_te)
    ).max()
    print(f"   {'':30} with var_smoothing 0: max |log-proba change| {lp0:.1e}")
    top = np.exp(g.predict_log_proba(x_te)).max(axis=1)
    print(
        f"   {'':30} test points with top probability > 0.999: {(top > 0.999).mean():.3f}"
    )


print("\n2. Multinomial and Bernoulli naive Bayes on the digits (pixel values 0-16)")
x_tr, x_te, y_tr, y_te = split(*load_digits(return_X_y=True))
compare(
    "multinomial, alpha 1",
    Multinomial(1.0).fit(x_tr, y_tr),
    MultinomialNB(alpha=1.0),
    x_tr,
    y_tr,
    x_te,
    y_te,
)
compare(
    "Bernoulli (pixel > 0), alpha 1",
    Bernoulli(1.0).fit(x_tr, y_tr),
    BernoulliNB(alpha=1.0),
    x_tr,
    y_tr,
    x_te,
    y_te,
)
compare(
    "Bernoulli (pixel > 7), alpha 1",
    Bernoulli(1.0, 7.0).fit(x_tr, y_tr),
    BernoulliNB(alpha=1.0, binarize=7.0),
    x_tr,
    y_tr,
    x_te,
    y_te,
)
compare("Gaussian", Gaussian().fit(x_tr, y_tr), GaussianNB(), x_tr, y_tr, x_te, y_te)

print("\n3. Smoothing: test accuracy on the digits against alpha")
print("      alpha  multinomial  Bernoulli (>7)")
for alpha in (1e-10, 1e-3, 0.1, 1.0, 10.0, 100.0):
    m = (Multinomial(alpha).fit(x_tr, y_tr).predict(x_te) == y_te).mean()
    b = (Bernoulli(alpha, 7.0).fit(x_tr, y_tr).predict(x_te) == y_te).mean()
    print(f"   {alpha:8.0e}  {m:11.4f}  {b:14.4f}")

print("\n4. What the Gaussian model sees: per-class variance of two digit pixels")
g = Gaussian().fit(x_tr, y_tr)
for pixel in (0, 36):
    v = g.var[:, pixel]
    print(f"   pixel {pixel:2}: variances from {v.min():.2e} to {v.max():.2e}")
```

Output:

```text
1. Gaussian naive Bayes, from scratch against sklearn.naive_bayes.GaussianNB
   breast cancer                  accuracy 0.9240  agree 1.000  max |log-proba diff| 0.0e+00
                                  standardized first: accuracy 0.9123, same predictions 0.988, max |log-proba change| 6.3e+01
                                  var_smoothing adds 3.3e-04 to every variance; smallest per-class variance 4.3e-06
                                  with var_smoothing 0: max |log-proba change| 3.4e-13
                                  test points with top probability > 0.999: 0.930
   wine                           accuracy 0.9630  agree 1.000  max |log-proba diff| 0.0e+00
                                  standardized first: accuracy 0.9630, same predictions 1.000, max |log-proba change| 2.8e-01
                                  var_smoothing adds 1.1e-04 to every variance; smallest per-class variance 5.4e-03
                                  with var_smoothing 0: max |log-proba change| 8.5e-14
                                  test points with top probability > 0.999: 0.870

2. Multinomial and Bernoulli naive Bayes on the digits (pixel values 0-16)
   multinomial, alpha 1           accuracy 0.8963  agree 1.000  max |log-proba diff| 1.1e-12
   Bernoulli (pixel > 0), alpha 1 accuracy 0.8611  agree 1.000  max |log-proba diff| 4.5e-13
   Bernoulli (pixel > 7), alpha 1 accuracy 0.8963  agree 1.000  max |log-proba diff| 1.1e-13
   Gaussian                       accuracy 0.8481  agree 1.000  max |log-proba diff| 0.0e+00

3. Smoothing: test accuracy on the digits against alpha
      alpha  multinomial  Bernoulli (>7)
      1e-10       0.8944          0.8907
      1e-03       0.8944          0.8907
      1e-01       0.8944          0.8944
      1e+00       0.8963          0.8963
      1e+01       0.9000          0.8889
      1e+02       0.8981          0.8852

4. What the Gaussian model sees: per-class variance of two digit pixels
   pixel  0: variances from 4.23e-08 to 4.23e-08
   pixel 36: variances from 7.96e-02 to 3.45e+01
```

**Reading it.**

- All three models reproduce scikit-learn: the Gaussian log-probabilities to the last bit, the multinomial and Bernoulli ones to 10⁻¹².
- Gaussian naive Bayes should not care about units: rescaling a feature rescales its mean and standard deviation in every class alike. With `var_smoothing = 0` that holds to 3.4 × 10⁻¹³. With the default it does not, because scikit-learn adds 10⁻⁹ times the *largest* feature variance to every variance. On the raw breast-cancer data that is 3.3 × 10⁻⁴, about 77 times the smallest per-class variance (4.3 × 10⁻⁶), so the small-scale features are flattened and count for little. Standardizing first removes the effect and changes 1.2% of the predictions; here accuracy went from 0.9240 to 0.9123, so the accidental flattening happened to help. The default is meant to stop a variance from being zero, as for pixel 0 of the digits, which is blank in every image and whose variance is the smoothing term alone, 4.23 × 10⁻⁸.
- Naive Bayes is confident far beyond its accuracy: 93% of the breast-cancer test tumours get a top probability above 0.999, from a model that is right on 92.4% of them. The breast-cancer features include radius, perimeter and area of the same nucleus, and the independence assumption counts that evidence three times. The in-practice layer measures and repairs this.
- On the digits, the multinomial model (0.8963) and the Bernoulli model with a threshold of 7 (0.8963) beat the Gaussian one (0.8481); a threshold of 0 marks every faint pixel as ink and costs 3.5 points.
- Smoothing hardly matters here, 0.8944 to 0.9000 over seven orders of magnitude of α, because every pixel has large counts in every class. On text, with tens of thousands of rare words, it matters a great deal (in practice).

The k sweep from section 2, as a picture:

![One neighbour memorizes the training set; about seven generalize best. knn_k.csv from knn.py · k = 1 to 151 (5-fold CV needs k below 160) · 20 training sets of 200 points, 20,000 test points](images/1-one-neighbour-memorizes-the-training-set.png)

*knn\_k.csv from knn.py · k = 1 to 151 (5-fold CV needs k below 160) · 20 training sets of 200 points, 20,000 test points*

## [L3] Derivations

Six derivations: where the naive Bayes estimates come from, why smoothing is a prior, why naive Bayes draws a straight line, why it is overconfident, how k trades bias for variance, and where the 1-NN error ends up.

### 1. The naive Bayes estimates are maximum likelihood

For the multinomial model the log-likelihood of the training set splits into a part for the priors and a part for each class:

```math
\ell = \sum_c n_c \log \pi_c + \sum_c \sum_j N_{cj} \log \theta_{cj} + \text{const}, \qquad \sum_c \pi_c = 1, \quad \sum_j \theta_{cj} = 1
```

Each constraint gets a Lagrange multiplier. For one class, setting the derivative of Σⱼ N\_cj log θ\_cj − λ(Σⱼ θ\_cj − 1) to zero gives N\_cj / θ\_cj = λ, so θ\_cj is proportional to N\_cj, and the constraint fixes the constant: θ̂\_cj = N\_cj / N\_c. The same argument gives π̂\_c = n\_c / n. For the Gaussian model the per-class, per-feature log-likelihood is that of a single normal sample, so the estimates are the class mean and the variance with divisor n\_c (not n\_c − 1), exactly what `x[idx == c].var(axis=0)` computes. Because the likelihood factorizes, every parameter is estimated on its own in one pass over the data: training naive Bayes is counting.

### 2. Laplace smoothing is a prior

Put a symmetric Dirichlet prior with parameter α on the word probabilities of a class, p(θ\_c) ∝ Πⱼ θ\_cj^(α−1). The Dirichlet is conjugate to the multinomial, so the posterior is again Dirichlet, with parameters N\_cj + α, and its mean is

```math
\mathbb{E}[\theta_{cj} \mid \text{data}] = \frac{N_{cj} + \alpha}{N_c + d\,\alpha}
```

That is the smoothed estimate of the formal setup. α = 1 (a uniform prior) is Laplace’s rule of succession; α acts as α imaginary occurrences of every word in every class. Using the posterior mean instead of the maximum-likelihood value is what removes the zeros. The Bernoulli case is the same argument with a Beta(α, α) prior on each θ\_cj, which gives (n\_cj + α) / (n\_c + 2α).

### 3. Naive Bayes draws a straight line

Take two classes and the Bernoulli model. The log-odds of class 1 is a sum over features, and each term is linear in xⱼ ∈ {0, 1}:

```math
\log\frac{P(1 \mid x)}{P(0 \mid x)} = \underbrace{\log\frac{\pi_1}{\pi_0} + \sum_j \log\frac{1-\theta_{1j}}{1-\theta_{0j}}}_{w_0} + \sum_j x_j \underbrace{\Big(\log\frac{\theta_{1j}}{\theta_{0j}} - \log\frac{1-\theta_{1j}}{1-\theta_{0j}}\Big)}_{w_j}
```

The multinomial model gives wⱼ = log(θ\_1j / θ\_0j) and the same form. For Gaussian features with a variance σⱼ² shared by the two classes, the xⱼ² terms cancel and

```math
w_j = \frac{\mu_{1j} - \mu_{0j}}{\sigma_j^2}, \qquad w_0 = \log\frac{\pi_1}{\pi_0} - \sum_j \frac{\mu_{1j}^2 - \mu_{0j}^2}{2\sigma_j^2}
```

In all three cases P(1 | x) = σ(w₀ + wᵀx), the logistic regression model of 12.3. The models describe the same set of classifiers; they differ in how they choose the weights. Logistic regression picks w to maximize the conditional likelihood of the labels; naive Bayes computes each wⱼ from feature j alone. If each class has its own variances (as in scikit-learn’s `GaussianNB`), the xⱼ² terms survive and the boundary is quadratic.

### 4. Why naive Bayes is overconfident

Suppose a feature is copied m times. The data contain no new information, but naive Bayes treats the copies as independent evidence, so their term in the log-odds is multiplied by m:

```math
\log\frac{\hat P(1 \mid x)}{\hat P(0 \mid x)} = w_0 + m\, w_j x_j + \sum_{i \ne j} w_i x_i
```

If every feature were copied m times, everything in the log-odds except the prior term log(π₁/π₀) would be multiplied by m: with equal priors the predicted class would not change, but every probability would be pushed towards 0 or 1. Real features are partly redundant (radius, perimeter and area of the same cell), which has the same effect in a milder form. When only some features are copied, their weight grows relative to the others, so the boundary itself moves and accuracy suffers; the theory layer measures both effects. This is why naive Bayes often ranks well and calibrates badly (Domingos and Pazzani, 1997): classification needs only the sign of the log-odds, probabilities need its size.

### 5. How k trades bias for variance

Fix a point x in a two-class problem and write η(x) = P(y = 1 | x). The k-NN estimate is the fraction of class-1 labels among the k neighbours. If the neighbours were exactly at x, the k labels would be independent Bernoulli(η(x)) draws, and

```math
\mathbb{E}[\hat\eta(x)] = \eta(x), \qquad \mathop{\mathrm{Var}}[\hat\eta(x)] = \frac{\eta(x)\,(1 - \eta(x))}{k}
```

So the variance falls like 1/k. But the neighbours are not at x: they lie within the radius r\_k(x) that contains k of the n points. For a density f bounded away from zero, about k = n f(x) v\_d r^d points fall in a ball of radius r (v\_d is the volume of the unit ball), so

```math
r_k(x) \approx \Big(\frac{k}{n\, f(x)\, v_d}\Big)^{1/d}
```

and if η changes smoothly (Lipschitz with constant L), the bias is at most about L r\_k(x). Large k lowers the variance and raises the bias; the estimate is consistent when k → ∞ (variance to zero) and k/n → 0 (radius to zero). The exponent 1/d is the curse of dimensionality in one symbol: to halve the radius in d dimensions, k/n must shrink by a factor 2^d. The k sweep in the Python layer shows both ends: k = 1 has the largest variance, k = 151 the largest bias.

### 6. Where the 1-NN error ends up

Let x′ be the nearest training point to x, with label y′. Given x and x′ the two labels are independent, so the 1-NN rule errs with probability

```math
P(y \ne y' \mid x, x') = \eta(x)\,(1 - \eta(x')) + (1 - \eta(x))\,\eta(x') \;\longrightarrow\; 2\,\eta(x)\,(1 - \eta(x)) \quad (n \to \infty)
```

as x′ → x and η is continuous. Write r(x) = min(η(x), 1 − η(x)), the Bayes error at x, so that R\* = E\[r(X)\] and 2η(1 − η) = 2r(1 − r). Then, because E\[r²\] ≥ (E\[r\])²,

```math
R_{1\text{-NN}} = \mathbb{E}\big[2 r(X)\,(1 - r(X))\big] = 2R^* - 2\,\mathbb{E}[r(X)^2] \le 2R^* - 2R^{*2} = 2R^*(1 - R^*)
```

The nearest neighbour, with unlimited data, makes at most twice the Bayes error. The bound is reached only if r(x) is constant; otherwise it is strict. For the one-dimensional problem in `curse.py`, R\* = 0.1587, the limit E\[2η(1 − η)\] is 0.2248, and the bound is 0.2670.

## [L3] In practice

Both methods have few knobs, which makes them good first models and makes the knobs they do have matter. This layer puts them in a proper workflow, measures the quality of naive Bayes probabilities, and then takes naive Bayes to text, where it is used most, and k-NN with it, where it fails.

### A workflow

1. **Decide what “close” means before choosing k.** For k-NN, put the scaler inside the pipeline so that it is fitted on the training folds only (12.4), pick the distance (Euclidean for comparable numeric features, Manhattan when outliers matter, cosine for text and embeddings), and drop features that carry no signal: every irrelevant feature adds noise to every distance.
2. **Choose k, the weighting and the distance by cross-validation**, and report the score of a nested cross-validation, not the best score of the search.
3. **Pick the naive Bayes event model from the features**: Gaussian for real-valued measurements, multinomial for counts, Bernoulli for presence or absence. Tune α by cross-validation; on text the default α = 1 is a reasonable start, not an answer.
4. **Check the probabilities before anyone uses them.** Naive Bayes ranks well and is overconfident; if a decision depends on a threshold or an expected cost, calibrate it (`CalibratedClassifierCV`) on held-out data.
5. **Compare with a discriminative baseline.** Logistic regression on the same features costs little more and, given enough data, usually wins (theory layer).
6. **Budget prediction, not training.** A k-NN model is its training set: memory grows with n, and each prediction scans or searches it. The scale layer has the numbers.

### Choosing k and checking probabilities: `practice_pipeline.py`

```python
"""k-NN and naive Bayes in a real workflow: choosing k inside cross-validation, and
checking and fixing naive Bayes probabilities."""

import warnings

import numpy as np
from numpy.typing import NDArray
from sklearn.calibration import CalibratedClassifierCV
from sklearn.datasets import load_breast_cancer
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss
from sklearn.model_selection import (
    GridSearchCV,
    StratifiedKFold,
    cross_val_score,
    train_test_split,
)
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore", category=ConvergenceWarning)
Array = NDArray[np.float64]

x, y = load_breast_cancer(return_X_y=True)
print(f"Breast cancer: {len(y)} tumours, {x.shape[1]} features, {y.mean():.3f} benign")

print("\n1. Choosing k, the weighting and the distance inside cross-validation")
pipe = Pipeline([("scale", StandardScaler()), ("knn", KNeighborsClassifier())])
grid = {
    "knn__n_neighbors": list(range(1, 32, 2)),
    "knn__weights": ["uniform", "distance"],
    "knn__p": [1, 2],  # Manhattan or Euclidean
}
inner = StratifiedKFold(n_splits=5, shuffle=True, random_state=1)
outer = StratifiedKFold(n_splits=5, shuffle=True, random_state=2)
search = GridSearchCV(pipe, grid, cv=inner).fit(x, y)
best = search.best_params_
print(
    f"   best on all data: k = {best['knn__n_neighbors']}, {best['knn__weights']}, "
    f"p = {best['knn__p']}; its inner CV accuracy {search.best_score_:.4f}"
)
nested = cross_val_score(GridSearchCV(pipe, grid, cv=inner), x, y, cv=outer)
print(
    f"   nested CV accuracy (search repeated inside each outer fold): {nested.mean():.4f}"
)
print(f"   {len(search.cv_results_['params'])} settings searched")
for k in (1, 5, 15, 31):
    s = cross_val_score(
        make_pipeline(StandardScaler(), KNeighborsClassifier(k)), x, y, cv=outer
    )
    print(f"   fixed k = {k:2}: outer CV accuracy {s.mean():.4f}")


def ece(p: Array, y_true: NDArray[np.int64], bins: int = 10) -> float:
    """Expected calibration error with equal-width bins of the predicted probability."""
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1)
    total = 0.0
    for b in range(bins):
        mask = idx == b
        if mask.any():
            total += mask.mean() * abs(p[mask].mean() - y_true[mask].mean())
    return total


print("\n2. Naive Bayes probabilities: 50 random 70/30 splits, mean over splits")
models = {
    "GaussianNB": lambda: GaussianNB(),
    "GaussianNB + sigmoid": lambda: CalibratedClassifierCV(
        GaussianNB(), method="sigmoid", cv=5
    ),
    "GaussianNB + isotonic": lambda: CalibratedClassifierCV(
        GaussianNB(), method="isotonic", cv=5
    ),
    "logistic (a = 1)": lambda: make_pipeline(
        StandardScaler(), LogisticRegression(max_iter=5000)
    ),
    "15-NN": lambda: make_pipeline(StandardScaler(), KNeighborsClassifier(15)),
}
print(
    "   model                    accuracy  log loss   Brier     ECE   share p<0.001 or >0.999"
)
for name, make in models.items():
    acc, ll, br, ec, extreme = [], [], [], [], []
    for r in range(50):
        x_tr, x_te, y_tr, y_te = train_test_split(
            x, y, test_size=0.3, stratify=y, random_state=r
        )
        m = make().fit(x_tr, y_tr)
        p = m.predict_proba(x_te)[:, 1]
        acc.append(((p > 0.5) == y_te).mean())
        ll.append(log_loss(y_te, np.clip(p, 1e-15, 1 - 1e-15), labels=[0, 1]))
        br.append(brier_score_loss(y_te, p))
        ec.append(ece(p, y_te))
        extreme.append(((p < 1e-3) | (p > 1 - 1e-3)).mean())
    print(
        f"   {name:24} {np.mean(acc):8.4f}  {np.mean(ll):8.4f}  {np.mean(br):6.4f}  "
        f"{np.mean(ec):6.4f}  {np.mean(extreme):8.3f}"
    )

print("\n3. Why naive Bayes is overconfident: correlated features count twice")
corr = np.corrcoef(x, rowvar=False)
upper = np.abs(corr[np.triu_indices_from(corr, k=1)])
print(
    f"   |correlation| between feature pairs: median {np.median(upper):.2f}, "
    f"{(upper > 0.9).sum()} of {len(upper)} pairs above 0.9"
)
names = load_breast_cancer().feature_names
i, j = np.unravel_index(np.argmax(np.abs(corr - np.eye(len(corr)))), corr.shape)
print(f"   most correlated pair: {names[i]} and {names[j]}, r = {corr[i, j]:.4f}")
```

Output:

```text
Breast cancer: 569 tumours, 30 features, 0.627 benign

1. Choosing k, the weighting and the distance inside cross-validation
   best on all data: k = 9, uniform, p = 2; its inner CV accuracy 0.9701
   nested CV accuracy (search repeated inside each outer fold): 0.9701
   64 settings searched
   fixed k =  1: outer CV accuracy 0.9508
   fixed k =  5: outer CV accuracy 0.9614
   fixed k = 15: outer CV accuracy 0.9561
   fixed k = 31: outer CV accuracy 0.9543

2. Naive Bayes probabilities: 50 random 70/30 splits, mean over splits
   model                    accuracy  log loss   Brier     ECE   share p<0.001 or >0.999
   GaussianNB                 0.9380    0.6289  0.0574  0.0605     0.932
   GaussianNB + sigmoid       0.9374    0.1583  0.0437  0.0514     0.000
   GaussianNB + isotonic      0.9371    0.2615  0.0448  0.0396     0.515
   logistic (a = 1)           0.9763    0.0790  0.0203  0.0286     0.510
   15-NN                      0.9592    0.1927  0.0330  0.0406     0.678

3. Why naive Bayes is overconfident: correlated features count twice
   |correlation| between feature pairs: median 0.35, 21 of 435 pairs above 0.9
   most correlated pair: mean radius and mean perimeter, r = 0.9979
```

**Reading it.**

- The search over 64 settings chose k = 9 with uniform votes and the Euclidean distance. Its own best score and the nested estimate are both 0.9701 here; that they agree is luck, not a rule (12.4 measured the optimism of the first). The fixed-k scores show how flat the optimum is: k = 5, 15 and 31 lie within 0.008 of each other, and only k = 1 is clearly worse.
- Naive Bayes puts 93% of its probabilities below 0.001 or above 0.999, and its log loss, 0.6289, is eight times that of logistic regression. The cause is visible in section 3: 21 pairs of features are correlated above 0.9, and mean radius and mean perimeter almost perfectly (r = 0.9979), so the same evidence is counted again and again.
- Platt’s sigmoid, fitted by cross-validation on the training split, cuts the log loss to 0.1583 and the Brier score from 0.0574 to 0.0437 without changing the accuracy, and it removes every extreme probability. Isotonic regression gives the lowest calibration error (0.0396) but is a step function that reaches 0 and 1, so half its probabilities stay extreme and its log loss is worse than the sigmoid’s. Neither turns naive Bayes into logistic regression, which is better here on accuracy, log loss, Brier score and calibration error.
- 15-NN probabilities can only be multiples of 1/15. When all 15 neighbours agree, which happens for 68% of the test tumours, the probability is exactly 0 or 1: k-NN is not overconfident in the naive Bayes way, but it is coarse.

### Text classification: `text_nb.py`

Naive Bayes became the standard text classifier because text fits it well: thousands of features, each weak on its own, counted cheaply. The script uses the movie-review polarity data of Pang and Lee (2004), 1,000 positive and 1,000 negative reviews, which NLTK distributes with the authors’ permission. It downloads the archive once, from NLTK’s data repository on GitHub, and checks its SHA-256 hash.

```python
"""Naive Bayes on text, where it is most at home: the movie-review polarity data of Pang
and Lee (2004), 1,000 positive and 1,000 negative reviews, as distributed with NLTK."""

import hashlib
import urllib.request
import warnings
import zipfile
from pathlib import Path

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.naive_bayes import BernoulliNB, ComplementNB, MultinomialNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline

warnings.filterwarnings("ignore", category=ConvergenceWarning)
URL = (
    "https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/"
    "movie_reviews.zip"
)
SHA256 = "a41211ae685019137410268134db6a1a14428c89b671eb83056151a878539008"
archive = Path("data/movie_reviews.zip")
if not archive.exists():
    archive.parent.mkdir(exist_ok=True)
    urllib.request.urlretrieve(URL, archive)
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
assert digest == SHA256, f"unexpected file: sha256 {digest}"

texts, labels = [], []
with zipfile.ZipFile(archive) as z:
    for name in sorted(z.namelist()):
        for label, folder in ((1, "/pos/"), (0, "/neg/")):
            if folder in name and name.endswith(".txt"):
                texts.append(z.read(name).decode("utf-8"))
                labels.append(label)
y = np.array(labels)
lengths = np.array([len(t.split()) for t in texts])
print(
    f"{len(texts)} reviews ({y.sum()} positive), median length {int(np.median(lengths))} "
    f"tokens, longest {lengths.max()}"
)
counts = CountVectorizer().fit(texts)
print(f"vocabulary over all reviews: {len(counts.vocabulary_):,} words")

folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
print("\n1. Accuracy, 5-fold cross-validation (vectorizer fitted inside each fold)")
print("   model                                     accuracy   folds")
models = {
    "multinomial NB, word counts": make_pipeline(CountVectorizer(), MultinomialNB()),
    "multinomial NB, word present (0/1)": make_pipeline(
        CountVectorizer(binary=True), MultinomialNB()
    ),
    "Bernoulli NB, word present": make_pipeline(
        CountVectorizer(binary=True), BernoulliNB()
    ),
    "complement NB, word counts": make_pipeline(CountVectorizer(), ComplementNB()),
    "logistic regression, tf-idf": make_pipeline(
        TfidfVectorizer(), LogisticRegression(alpha=0.1, max_iter=5000)
    ),
    "25-NN, tf-idf, cosine": make_pipeline(
        TfidfVectorizer(), KNeighborsClassifier(25, metric="cosine", algorithm="brute")
    ),
}
for name, model in models.items():
    s = cross_val_score(model, texts, y, cv=folds)
    print(f"   {name:40}  {s.mean():8.4f}   {s.min():.3f}-{s.max():.3f}")

print("\n2. Smoothing: multinomial NB on word counts, 5-fold accuracy against alpha")
for alpha in (0.001, 0.01, 0.1, 0.5, 1.0, 2.0, 5.0):
    s = cross_val_score(
        make_pipeline(CountVectorizer(), MultinomialNB(alpha=alpha)), texts, y, cv=folds
    )
    print(f"   alpha {alpha:6}: {s.mean():.4f}")

print("\n3. The words that move the decision most (all 2,000 reviews, alpha = 1)")
vec = CountVectorizer(min_df=20)
x = vec.fit_transform(texts)
nb = MultinomialNB().fit(x, y)
ratio = nb.feature_log_prob_[1] - nb.feature_log_prob_[0]  # log P(w|pos) - log P(w|neg)
words = np.array(vec.get_feature_names_out())
order = np.argsort(ratio)
print(f"   ({len(words):,} words that appear in at least 20 reviews)")
print(
    "   negative: "
    + ", ".join(
        f"{w} {r:.2f}" for w, r in zip(words[order[:8]], ratio[order[:8]], strict=True)
    )
)
print(
    "   positive: "
    + ", ".join(
        f"{w} {r:.2f}"
        for w, r in zip(words[order[-8:][::-1]], ratio[order[-8:][::-1]], strict=True)
    )
)

print("\n4. Why it is computed in logs: the first review")
x_all = CountVectorizer().fit(texts)
x1 = x_all.transform(texts[:1])
nb_all = MultinomialNB().fit(x_all.transform(texts), y)
jll = nb_all.predict_joint_log_proba(x1)[0]
log_proba = nb_all.predict_log_proba(x1)[0]
print(
    f"   {x1.sum()} tokens; joint log-likelihoods {jll[0]:.1f} (negative), "
    f"{jll[1]:.1f} (positive)"
)
print(
    f"   exp() of either is {np.exp(jll).max()}; log-probabilities {log_proba.round(4)}"
)

print("\n5. Why k-NN fails here: hubs in 39,659 dimensions")
for k in (1, 5, 25, 101):
    knn = make_pipeline(
        TfidfVectorizer(), KNeighborsClassifier(k, metric="cosine", algorithm="brute")
    )
    s = cross_val_score(knn, texts, y, cv=folds)
    print(f"   {k:3}-NN, tf-idf, cosine: 5-fold accuracy {s.mean():.4f}")
tfidf = TfidfVectorizer().fit_transform(texts)
sim = (tfidf @ tfidf.T).toarray()
np.fill_diagonal(sim, -np.inf)  # a review is not its own neighbour
K = 25
nbrs = np.argpartition(-sim, K - 1, axis=1)[:, :K]
# N_k: how many other reviews list each review among their K nearest
occurrence = np.bincount(nbrs.ravel(), minlength=len(texts))
top = np.argsort(occurrence)[::-1][: len(texts) // 20]
print(
    f"   N_{K}: mean {occurrence.mean():.0f}, median {int(np.median(occurrence))}, "
    f"max {occurrence.max()}"
)
print(
    f"   reviews never chosen: {(occurrence == 0).sum()}; the 5% most chosen fill "
    f"{occurrence[top].sum() / occurrence.sum():.1%} of all neighbour slots"
)
print(
    f"   those hubs: {y[top].mean():.1%} positive, median length "
    f"{int(np.median(lengths[top]))} tokens against {int(np.median(lengths))} overall"
)
print(f"   share of neighbour slots held by positive reviews: {y[nbrs].mean():.1%}")
```

Output:

```text
2000 reviews (1000 positive), median length 696 tokens, longest 2678
vocabulary over all reviews: 39,659 words

1. Accuracy, 5-fold cross-validation (vectorizer fitted inside each fold)
   model                                     accuracy   folds
   multinomial NB, word counts                 0.8165   0.780-0.840
   multinomial NB, word present (0/1)          0.8215   0.780-0.863
   Bernoulli NB, word present                  0.7870   0.735-0.825
   complement NB, word counts                  0.8165   0.780-0.840
   logistic regression, tf-idf                 0.8540   0.838-0.880
   25-NN, tf-idf, cosine                       0.5170   0.502-0.568

2. Smoothing: multinomial NB on word counts, 5-fold accuracy against alpha
   alpha  0.001: 0.7565
   alpha   0.01: 0.7760
   alpha    0.1: 0.7930
   alpha    0.5: 0.8055
   alpha    1.0: 0.8165
   alpha    2.0: 0.8195
   alpha    5.0: 0.8130

3. The words that move the decision most (all 2,000 reviews, alpha = 1)
   (4,807 words that appear in at least 20 reviews)
   negative: seagal -3.33, schumacher -2.73, alicia -2.48, ludicrous -2.39, insulting -2.38, sucks -2.34, stupidity -2.31, idiotic -2.21
   positive: damon 2.53, truman 2.44, outstanding 2.35, avoids 2.19, finest 2.03, religion 1.93, castle 1.87, jedi 1.87

4. Why it is computed in logs: the first review
   682 tokens; joint log-likelihoods -4617.4 (negative), -4666.8 (positive)
   exp() of either is 0.0; log-probabilities [  0.    -49.395]

5. Why k-NN fails here: hubs in 39,659 dimensions
     1-NN, tf-idf, cosine: 5-fold accuracy 0.6645
     5-NN, tf-idf, cosine: 5-fold accuracy 0.5815
    25-NN, tf-idf, cosine: 5-fold accuracy 0.5170
   101-NN, tf-idf, cosine: 5-fold accuracy 0.5460
   N_25: mean 25, median 3, max 1984
   reviews never chosen: 348; the 5% most chosen fill 81.3% of all neighbour slots
   those hubs: 61.0% positive, median length 1314 tokens against 696 overall
   share of neighbour slots held by positive reviews: 73.8%
```

**Reading it.**

- Multinomial naive Bayes, with no tuning, is right on 81.7% of the reviews; recording only whether each word occurs raises that to 82.2%. Logistic regression on tf-idf features does better, 85.4%, which is the usual order on a data set of this size. Complement naive Bayes (Rennie and co-authors, 2003) is designed for unbalanced classes; with two classes of 1,000 it makes the same decisions as the multinomial model.
- The Bernoulli model is three points worse. It also scores every one of the 39,659 words that a review does *not* contain, and those absent-word terms swamp the evidence; McCallum and Nigam (1998) found the multinomial model better at large vocabulary sizes for the same reason.
- Smoothing now matters: with α = 0.001 a word seen a few times in one class only becomes near-decisive, and accuracy drops to 75.7%; α = 2 gives 82.0%.
- The most telling words include sentiment (ludicrous, insulting, outstanding, finest) and proper names (seagal, schumacher, damon, truman, jedi). Naive Bayes learns whatever is correlated with the label in the training data, including which actors happened to be in well- or badly-reviewed films. That is a fact about this sample, not about language, and it would not transfer to reviews of next year’s films.
- The first review has 682 tokens and joint log-likelihoods of about −4,617 and −4,667: e raised to either is 0 in double precision, but their difference of 49.4 is an ordinary number, and it decides the class.
- k-NN is near chance: 1-NN reaches 66%, and 25-NN 51.7%. Section 5 shows why. One review appears among the 25 nearest neighbours of 1,984 of the other 1,999; 348 reviews are nobody’s neighbour; the 5% most popular reviews fill 81% of all neighbour slots. These *hubs* are long reviews (median 1,314 tokens) whose many small tf-idf weights point close to the average direction, and 61% of them are positive, so positive reviews hold 74% of the votes. Radovanović and co-authors (2010) showed that hubs are a property of high-dimensional data, not of this set; the frontier layer returns to them.

### Common mistakes

- Fitting the scaler, or the vocabulary, on all the data before splitting. Both belong in the pipeline.
- Running k-NN on features in different units; the wine data lost 30 points of accuracy that way.
- Choosing k on the test set, or reporting the best cross-validation score of a search as the expected accuracy.
- Using an even k with two classes, which allows tied votes.
- Reading naive Bayes probabilities as calibrated, for instance using them in an expected-cost calculation.
- Setting α to 0 or near 0 on text, so that one unseen word decides.
- Feeding negative values to `MultinomialNB` or counts to `GaussianNB`: the event model must match the features.
- Keeping duplicate rows in the training set. A duplicate is its own nearest neighbour, so duplicates that land in different folds make cross-validation optimistic, and k-NN predicts their label with certainty.
- Forgetting that a k-NN model stores its training data, personal data included, and keeps it for as long as the model is deployed.

## [L3–L4] Rust

Two crates, `knnnb-rs` and `knnnb-ext` in the [code bundle](code/), both on Rust 1.100.1 (edition 2024) and clean under `cargo fmt` and `cargo clippy --all-targets -- -D warnings`. `knnnb-rs` has no dependencies: it builds the chapter’s methods from scratch and checks them against the worked example and against scikit-learn. `knnnb-ext` puts the Rust machine-learning library linfa through the same checks, and writes brute-force search as a matrix product with ndarray.

| Crate | Contents | Checked against |
| --- | --- | --- |
| `knnnb-rs` | Brute-force k-NN in three versions, a k-d tree, majority voting, Gaussian and multinomial naive Bayes in log space, standardization; timings | 9 unit tests; the worked example; scikit-learn’s predictions and log-probabilities on breast cancer and digits |
| `knnnb-ext` | linfa-bayes `GaussianNb` and `MultinomialNb`; linfa-nn’s linear search, k-d tree and ball tree; brute force as a matrix product with ndarray | scikit-learn; the answers of `knnnb-rs` |

linfa, linfa-bayes and linfa-nn 0.9.0 are the newest releases. linfa 0.9.0 is built on ndarray 0.16, so `knnnb-ext` pins ndarray to 0.16 although 0.17.2 is the newest: arrays from two versions of one crate are different types to the compiler and cannot be passed from one to the other.

### The data both crates read: `export_for_rust.py`

Run this first, from the `python` folder. It writes the standardized breast-cancer split and the digits split as CSV files, with scikit-learn’s predictions and log-probabilities beside them, so that every comparison below is made on identical numbers.

```python
"""Write the data and scikit-learn's answers that the Rust crates check themselves against."""

import numpy as np
from sklearn.datasets import load_breast_cancer, load_digits
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB, MultinomialNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler


def save(name: str, a: np.ndarray, fmt: str = "%.17g") -> None:
    np.savetxt(name, a, delimiter=",", fmt=fmt)


x, y = load_breast_cancer(return_X_y=True)
x_tr, x_te, y_tr, y_te = train_test_split(
    x, y, test_size=0.3, stratify=y, random_state=0
)
scaler = StandardScaler().fit(x_tr)
s_tr, s_te = scaler.transform(x_tr), scaler.transform(x_te)
save("bc_train.csv", np.column_stack([s_tr, y_tr]))
save("bc_test.csv", np.column_stack([s_te, y_te]))
knn = KNeighborsClassifier(5, algorithm="brute").fit(s_tr, y_tr)
gnb = GaussianNB().fit(s_tr, y_tr)
save(
    "bc_sklearn.csv",
    np.column_stack(
        [knn.predict(s_te), gnb.predict(s_te), gnb.predict_log_proba(s_te)]
    ),
)
print(
    f"breast cancer: {len(y_tr)} train, {len(y_te)} test, {x.shape[1]} standardized features"
)
print(f"  sklearn 5-NN accuracy {(knn.predict(s_te) == y_te).mean():.4f}")
print(f"  sklearn GaussianNB accuracy {(gnb.predict(s_te) == y_te).mean():.4f}")

x, y = load_digits(return_X_y=True)
x_tr, x_te, y_tr, y_te = train_test_split(
    x, y, test_size=0.3, stratify=y, random_state=0
)
save("digits_train.csv", np.column_stack([x_tr, y_tr]), fmt="%d")
save("digits_test.csv", np.column_stack([x_te, y_te]), fmt="%d")
mnb = MultinomialNB(alpha=1.0).fit(x_tr, y_tr)
save(
    "digits_sklearn.csv",
    np.column_stack([mnb.predict(x_te), mnb.predict_log_proba(x_te)]),
)
print(f"digits: {len(y_tr)} train, {len(y_te)} test, 64 pixel counts")
print(f"  sklearn MultinomialNB accuracy {(mnb.predict(x_te) == y_te).mean():.4f}")
```

Output:

```text
breast cancer: 398 train, 171 test, 30 standardized features
  sklearn 5-NN accuracy 0.9474
  sklearn GaussianNB accuracy 0.9123
digits: 1257 train, 540 test, 64 pixel counts
  sklearn MultinomialNB accuracy 0.8963
```

### The library: `knnnb-rs/src/lib.rs`

Choices worth seeing before the code:

- **Flat storage.** Points live in one `Vec<f64>`, row after row, with `dim` beside it, rather than in a `Vec<Vec<f64>>`: one allocation, and consecutive points sit next to each other in memory, which is the order the search loops read them in.
- **One order for ties.** `Neighbour` orders by squared distance and then by index, with `total_cmp`, so every search method breaks ties the same way. That is what lets the tests demand exact equality between the k-d tree and brute force.
- **A bounded heap.** `TopK` keeps the k best candidates in a max-heap whose top is the current k-th best. A new point only has to beat the top, and `peek_mut` replaces it in place.
- **Two ways to add.** `sq_dist_scalar` sums left to right. Floating-point addition is not associative, so the compiler must keep that order, and each addition waits for the one before. `sq_dist` keeps eight independent sums, which the compiler can hold in vector registers and overlap. The two results can differ in the last bits; a test bounds the difference.
- **Tiles.** `brute_knn_blocked` compares a block of 32 queries with a block of points that fits in the cache (about 128 KB) before moving on, so each point is read from memory once per 32 queries instead of once per query.
- **The k-d tree** splits at the median of the widest coordinate with `select_nth_unstable_by` (linear time per level), copies the points into leaf order, and searches the near child first, visiting the far child only when the splitting plane is closer than the current k-th distance.
- **Naive Bayes in log space**, normalized with `logsumexp`. `GaussianNb` adds scikit-learn’s `var_smoothing`, so the two can be compared to rounding.

```rust
//! k-nearest neighbours and naive Bayes from scratch: brute-force and k-d tree search,
//! majority voting, and Gaussian and multinomial naive Bayes computed in log space.

use std::cmp::Ordering;
use std::collections::BinaryHeap;

/// SplitMix64, a small and fast 64-bit generator (Steele, Lea and Flood, 2014).
pub struct SplitMix64(pub u64);

impl SplitMix64 {
    pub fn next_u64(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    /// Uniform on [0, 1) with 53 random bits.
    pub fn next_f64(&mut self) -> f64 {
        (self.next_u64() >> 11) as f64 * (1.0 / (1u64 << 53) as f64)
    }

    /// Standard normal by the Box-Muller transform.
    pub fn next_gaussian(&mut self) -> f64 {
        let u = 1.0 - self.next_f64(); // in (0, 1], so the log is finite
        let v = self.next_f64();
        (-2.0 * u.ln()).sqrt() * (2.0 * std::f64::consts::PI * v).cos()
    }
}

/// A candidate neighbour. Ordered by squared distance, then by index, so that ties are
/// broken the same way by every search method.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Neighbour {
    pub dist2: f64,
    pub index: usize,
}

impl Eq for Neighbour {}

impl Ord for Neighbour {
    fn cmp(&self, other: &Self) -> Ordering {
        self.dist2
            .total_cmp(&other.dist2)
            .then(self.index.cmp(&other.index))
    }
}

impl PartialOrd for Neighbour {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

/// Squared Euclidean distance, summed left to right. The compiler may not reorder a
/// floating-point sum, so this loop runs one addition at a time.
pub fn sq_dist_scalar(a: &[f64], b: &[f64]) -> f64 {
    a.iter().zip(b).map(|(x, y)| (x - y) * (x - y)).sum()
}

/// Squared Euclidean distance with eight independent partial sums, which the compiler
/// turns into vector instructions. The result can differ from `sq_dist_scalar` in the
/// last bits, because the additions happen in a different order.
pub fn sq_dist(a: &[f64], b: &[f64]) -> f64 {
    let (ca, ra) = a.as_chunks::<8>();
    let (cb, rb) = b.as_chunks::<8>();
    let mut acc = [0.0f64; 8];
    for (x, y) in ca.iter().zip(cb) {
        for lane in 0..8 {
            let d = x[lane] - y[lane];
            acc[lane] += d * d;
        }
    }
    let mut total: f64 = acc.iter().sum();
    for (x, y) in ra.iter().zip(rb) {
        total += (x - y) * (x - y);
    }
    total
}

/// The k best neighbours seen so far, in a max-heap whose top is the current k-th best.
pub struct TopK {
    k: usize,
    heap: BinaryHeap<Neighbour>,
}

impl TopK {
    pub fn new(k: usize) -> Self {
        Self {
            k,
            heap: BinaryHeap::with_capacity(k + 1),
        }
    }

    /// The distance a new point must beat: infinite until k points have been seen.
    pub fn worst(&self) -> f64 {
        match self.heap.peek() {
            Some(top) if self.heap.len() == self.k => top.dist2,
            _ => f64::INFINITY,
        }
    }

    pub fn push(&mut self, n: Neighbour) {
        if self.heap.len() < self.k {
            self.heap.push(n);
        } else if let Some(mut top) = self.heap.peek_mut()
            && n < *top
        {
            *top = n; // replaces the worst and restores the heap when dropped
        }
    }

    pub fn into_sorted(self) -> Vec<Neighbour> {
        self.heap.into_sorted_vec()
    }
}

/// Exact k-NN by scanning every point; `data` holds the points row by row.
pub fn brute_knn(data: &[f64], dim: usize, query: &[f64], k: usize) -> Vec<Neighbour> {
    brute_knn_with(data, dim, query, k, sq_dist)
}

/// Brute force with a chosen distance function.
pub fn brute_knn_with(
    data: &[f64],
    dim: usize,
    query: &[f64],
    k: usize,
    dist: fn(&[f64], &[f64]) -> f64,
) -> Vec<Neighbour> {
    let mut top = TopK::new(k);
    for (index, p) in data.chunks_exact(dim).enumerate() {
        let dist2 = dist(p, query);
        if dist2 <= top.worst() {
            top.push(Neighbour { dist2, index });
        }
    }
    top.into_sorted()
}

/// Brute force for many queries at once, in tiles: a block of points is loaded into the
/// cache once and compared with a block of queries, instead of streaming every point from
/// memory for every query. Same answers as `brute_knn`, far less memory traffic.
pub fn brute_knn_blocked(
    data: &[f64],
    dim: usize,
    queries: &[f64],
    k: usize,
) -> Vec<Vec<Neighbour>> {
    const QUERY_BLOCK: usize = 32;
    let point_block = (16_384 / dim).max(64); // about 128 KB of points per tile
    let (n, nq) = (data.len() / dim, queries.len() / dim);
    let mut tops: Vec<TopK> = (0..nq).map(|_| TopK::new(k)).collect();
    for q0 in (0..nq).step_by(QUERY_BLOCK) {
        let q1 = (q0 + QUERY_BLOCK).min(nq);
        for p0 in (0..n).step_by(point_block) {
            let p1 = (p0 + point_block).min(n);
            for (qi, top) in tops.iter_mut().enumerate().take(q1).skip(q0) {
                let q = &queries[qi * dim..(qi + 1) * dim];
                for index in p0..p1 {
                    let dist2 = sq_dist(&data[index * dim..(index + 1) * dim], q);
                    if dist2 <= top.worst() {
                        top.push(Neighbour { dist2, index });
                    }
                }
            }
        }
    }
    tops.into_iter().map(TopK::into_sorted).collect()
}

enum Node {
    Leaf {
        start: usize,
        end: usize,
    },
    Split {
        axis: usize,
        value: f64,
        left: usize,
        right: usize,
    },
}

/// A k-d tree (Bentley, 1975): split at the median of the widest coordinate until a cell
/// holds at most `leaf_size` points. Points are stored in leaf order for cache locality.
pub struct KdTree {
    dim: usize,
    data: Vec<f64>,
    ids: Vec<usize>,
    nodes: Vec<Node>,
}

impl KdTree {
    pub fn build(data: &[f64], dim: usize, leaf_size: usize) -> Self {
        let n = data.len() / dim;
        let mut ids: Vec<usize> = (0..n).collect();
        let mut nodes = Vec::new();
        Self::split(data, dim, leaf_size, &mut ids, 0, n, &mut nodes);
        let mut ordered = Vec::with_capacity(data.len());
        for &i in &ids {
            ordered.extend_from_slice(&data[i * dim..(i + 1) * dim]);
        }
        Self {
            dim,
            data: ordered,
            ids,
            nodes,
        }
    }

    fn split(
        data: &[f64],
        dim: usize,
        leaf_size: usize,
        ids: &mut [usize],
        start: usize,
        end: usize,
        nodes: &mut Vec<Node>,
    ) -> usize {
        let me = nodes.len();
        if end - start <= leaf_size {
            nodes.push(Node::Leaf { start, end });
            return me;
        }
        let coord = |i: usize, a: usize| data[i * dim + a];
        let mut axis = 0;
        let mut widest = f64::NEG_INFINITY;
        for a in 0..dim {
            let (mut lo, mut hi) = (f64::INFINITY, f64::NEG_INFINITY);
            for &i in &ids[start..end] {
                lo = lo.min(coord(i, a));
                hi = hi.max(coord(i, a));
            }
            if hi - lo > widest {
                widest = hi - lo;
                axis = a;
            }
        }
        let mid = start + (end - start) / 2;
        ids[start..end].select_nth_unstable_by(mid - start, |&i, &j| {
            coord(i, axis).total_cmp(&coord(j, axis))
        });
        let value = coord(ids[mid], axis);
        nodes.push(Node::Leaf { start, end }); // placeholder, replaced below
        let left = Self::split(data, dim, leaf_size, ids, start, mid, nodes);
        let right = Self::split(data, dim, leaf_size, ids, mid, end, nodes);
        nodes[me] = Node::Split {
            axis,
            value,
            left,
            right,
        };
        me
    }

    pub fn knn(&self, query: &[f64], k: usize) -> Vec<Neighbour> {
        let mut top = TopK::new(k);
        self.search(0, query, &mut top);
        top.into_sorted()
    }

    fn search(&self, node: usize, q: &[f64], top: &mut TopK) {
        match self.nodes[node] {
            Node::Leaf { start, end } => {
                for i in start..end {
                    let p = &self.data[i * self.dim..(i + 1) * self.dim];
                    let dist2 = sq_dist(p, q);
                    if dist2 <= top.worst() {
                        top.push(Neighbour {
                            dist2,
                            index: self.ids[i],
                        });
                    }
                }
            }
            Node::Split {
                axis,
                value,
                left,
                right,
            } => {
                let diff = q[axis] - value;
                let (near, far) = if diff < 0.0 {
                    (left, right)
                } else {
                    (right, left)
                };
                self.search(near, q, top);
                // the far side can only help if the splitting plane is within the k-th distance
                if diff * diff <= top.worst() {
                    self.search(far, q, top);
                }
            }
        }
    }
}

/// Majority vote among the neighbours; a tie goes to the smallest label, as in scikit-learn.
pub fn vote(labels: &[usize], neighbours: &[Neighbour], n_classes: usize) -> usize {
    let mut counts = vec![0usize; n_classes];
    for n in neighbours {
        counts[labels[n.index]] += 1;
    }
    let mut best = 0;
    for c in 1..n_classes {
        if counts[c] > counts[best] {
            best = c;
        }
    }
    best
}

/// log(sum(exp(v))) without overflow or underflow.
pub fn logsumexp(v: &[f64]) -> f64 {
    let m = v.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    if m == f64::NEG_INFINITY {
        return m;
    }
    m + v.iter().map(|x| (x - m).exp()).sum::<f64>().ln()
}

fn argmax(v: &[f64]) -> usize {
    let mut best = 0;
    for (i, x) in v.iter().enumerate() {
        if *x > v[best] {
            best = i;
        }
    }
    best
}

fn log_priors(y: &[usize], n_classes: usize) -> Vec<f64> {
    let mut counts = vec![0usize; n_classes];
    for &c in y {
        counts[c] += 1;
    }
    counts
        .iter()
        .map(|&c| (c as f64 / y.len() as f64).ln())
        .collect()
}

/// Gaussian naive Bayes: one mean and one variance per class and feature.
pub struct GaussianNb {
    pub dim: usize,
    pub log_prior: Vec<f64>,
    pub mean: Vec<f64>,
    pub var: Vec<f64>,
}

impl GaussianNb {
    /// `var_smoothing` times the largest feature variance is added to every variance,
    /// as scikit-learn does, so that a constant feature cannot give a zero variance.
    pub fn fit(x: &[f64], dim: usize, y: &[usize], n_classes: usize, var_smoothing: f64) -> Self {
        let n = y.len();
        let mut eps: f64 = 0.0;
        for j in 0..dim {
            let m = (0..n).map(|i| x[i * dim + j]).sum::<f64>() / n as f64;
            let v = (0..n).map(|i| (x[i * dim + j] - m).powi(2)).sum::<f64>() / n as f64;
            eps = eps.max(v);
        }
        eps *= var_smoothing;
        let mut mean = vec![0.0; n_classes * dim];
        let mut var = vec![0.0; n_classes * dim];
        let mut count = vec![0usize; n_classes];
        for (i, &c) in y.iter().enumerate() {
            count[c] += 1;
            for j in 0..dim {
                mean[c * dim + j] += x[i * dim + j];
            }
        }
        for c in 0..n_classes {
            for j in 0..dim {
                mean[c * dim + j] /= count[c] as f64;
            }
        }
        for (i, &c) in y.iter().enumerate() {
            for j in 0..dim {
                var[c * dim + j] += (x[i * dim + j] - mean[c * dim + j]).powi(2);
            }
        }
        for c in 0..n_classes {
            for j in 0..dim {
                var[c * dim + j] = var[c * dim + j] / count[c] as f64 + eps;
            }
        }
        Self {
            dim,
            log_prior: log_priors(y, n_classes),
            mean,
            var,
        }
    }

    pub fn joint_log_likelihood(&self, q: &[f64]) -> Vec<f64> {
        let tau = 2.0 * std::f64::consts::PI;
        (0..self.log_prior.len())
            .map(|c| {
                let m = &self.mean[c * self.dim..(c + 1) * self.dim];
                let v = &self.var[c * self.dim..(c + 1) * self.dim];
                let mut ll = self.log_prior[c];
                for j in 0..self.dim {
                    ll -= 0.5 * (tau * v[j]).ln() + 0.5 * (q[j] - m[j]).powi(2) / v[j];
                }
                ll
            })
            .collect()
    }

    pub fn predict_log_proba(&self, q: &[f64]) -> Vec<f64> {
        let jll = self.joint_log_likelihood(q);
        let z = logsumexp(&jll);
        jll.iter().map(|v| v - z).collect()
    }

    pub fn predict(&self, q: &[f64]) -> usize {
        argmax(&self.joint_log_likelihood(q))
    }
}

/// Multinomial naive Bayes for counts, with additive (Laplace or Lidstone) smoothing.
pub struct MultinomialNb {
    pub dim: usize,
    pub log_prior: Vec<f64>,
    pub log_p: Vec<f64>,
}

impl MultinomialNb {
    pub fn fit(x: &[f64], dim: usize, y: &[usize], n_classes: usize, alpha: f64) -> Self {
        let mut counts = vec![alpha; n_classes * dim];
        for (i, &c) in y.iter().enumerate() {
            for j in 0..dim {
                counts[c * dim + j] += x[i * dim + j];
            }
        }
        let mut log_p = vec![0.0; n_classes * dim];
        for c in 0..n_classes {
            let row = &counts[c * dim..(c + 1) * dim];
            let total: f64 = row.iter().sum();
            for j in 0..dim {
                log_p[c * dim + j] = (row[j] / total).ln();
            }
        }
        Self {
            dim,
            log_prior: log_priors(y, n_classes),
            log_p,
        }
    }

    pub fn joint_log_likelihood(&self, q: &[f64]) -> Vec<f64> {
        (0..self.log_prior.len())
            .map(|c| {
                let lp = &self.log_p[c * self.dim..(c + 1) * self.dim];
                self.log_prior[c] + q.iter().zip(lp).map(|(x, l)| x * l).sum::<f64>()
            })
            .collect()
    }

    pub fn predict_log_proba(&self, q: &[f64]) -> Vec<f64> {
        let jll = self.joint_log_likelihood(q);
        let z = logsumexp(&jll);
        jll.iter().map(|v| v - z).collect()
    }

    pub fn predict(&self, q: &[f64]) -> usize {
        argmax(&self.joint_log_likelihood(q))
    }
}

/// Subtract each column's mean and divide by its (population) standard deviation.
pub fn standardize(x: &[f64], dim: usize) -> (Vec<f64>, Vec<f64>, Vec<f64>) {
    let n = x.len() / dim;
    let mut mean = vec![0.0; dim];
    let mut sd = vec![0.0; dim];
    for j in 0..dim {
        mean[j] = (0..n).map(|i| x[i * dim + j]).sum::<f64>() / n as f64;
        sd[j] = ((0..n)
            .map(|i| (x[i * dim + j] - mean[j]).powi(2))
            .sum::<f64>()
            / n as f64)
            .sqrt();
    }
    let z = x
        .iter()
        .enumerate()
        .map(|(i, v)| (v - mean[i % dim]) / sd[i % dim])
        .collect();
    (z, mean, sd)
}
```

The tests (the `#[cfg(test)]` module at the end of `lib.rs` in the bundle) check that scaling changes the worked example’s three nearest neighbours and the vote; that Gaussian naive Bayes reproduces the hand-computed log joints −4.5806 and −18.5918; that multinomial naive Bayes reproduces the exact fractions 4/1875 and 3/5120; that the k-d tree returns exactly what brute force returns, on data with many distance ties, for d = 1, 2, 3, 5 and 10 and k = 1, 5 and 16; that tiled brute force agrees with plain brute force; that `TopK` keeps the k smallest in order; that a tied vote goes to the smallest label; that the two distance functions agree to within 10⁻¹⁴ relative; and that `logsumexp` survives where exp() underflows. `cargo test --release` (saved as `cargo_test.out`):

```text
running 9 tests
test tests::a_tied_vote_goes_to_the_smallest_label ... ok
test tests::blocked_brute_force_gives_the_same_answers ... ok
test tests::both_distance_functions_agree_to_rounding ... ok
test tests::gaussian_nb_matches_the_hand_calculation ... ok
test tests::kd_tree_finds_exactly_what_brute_force_finds ... ok
test tests::logsumexp_survives_where_exp_underflows ... ok
test tests::multinomial_nb_matches_the_exact_fractions ... ok
test tests::scaling_changes_the_three_nearest_neighbours ... ok
test tests::top_k_keeps_the_k_smallest_in_order ... ok
test result: ok. 9 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.04s
running 0 tests
test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
running 0 tests
test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
```

The two empty runs are the binary’s own tests and the documentation tests; there are none of either.

### The program: `knnnb-rs/src/main.rs`

Three parts: the worked example, the comparison with scikit-learn on the files that `export_for_rust.py` wrote, and timings of exact 10-NN on the same problem as the Python timings in the scale layer below (100,000 uniform points, 1,000 queries, d from 2 to 64, then a 4-dimensional plane inside 64 dimensions). Every timing asserts that the tiled brute force and the k-d tree return exactly what plain brute force returns. Each cell is the best of 3; the program ran four times (`runs/knnnb-rs/`), and the text gives ranges over the four runs, with ratios taken within each run.

```rust
use knnnb_rs::{
    GaussianNb, KdTree, MultinomialNb, SplitMix64, brute_knn, brute_knn_blocked, brute_knn_with,
    sq_dist_scalar, standardize, vote,
};
use std::error::Error;
use std::time::Instant;

/// Points row by row, the number of features, and the labels.
type Labelled = (Vec<f64>, usize, Vec<usize>);

/// Rows of comma-separated numbers; the last column is returned separately as labels.
fn load(path: &str) -> Result<Labelled, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let (mut x, mut y, mut dim) = (Vec::new(), Vec::new(), 0);
    for line in text.lines().filter(|l| !l.is_empty()) {
        let row: Vec<f64> = line.split(',').map(str::parse).collect::<Result<_, _>>()?;
        dim = row.len() - 1;
        x.extend_from_slice(&row[..dim]);
        y.push(row[dim] as usize);
    }
    Ok((x, dim, y))
}

fn load_matrix(path: &str) -> Result<Vec<Vec<f64>>, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let mut out = Vec::new();
    for line in text.lines().filter(|l| !l.is_empty()) {
        out.push(line.split(',').map(str::parse).collect::<Result<_, _>>()?);
    }
    Ok(out)
}

/// Fastest of three runs in milliseconds, and the last run's result.
fn best_of<T>(mut f: impl FnMut() -> T) -> (f64, T) {
    let mut best = f64::INFINITY;
    let mut out = None;
    for _ in 0..3 {
        let t0 = Instant::now();
        out = Some(f());
        best = best.min(t0.elapsed().as_secs_f64() * 1000.0);
    }
    (best, out.expect("ran at least once"))
}

fn worked_example() {
    let fruit = [
        7.0, 150.0, 7.4, 170.0, 6.8, 140.0, 6.0, 175.0, 6.2, 190.0, 5.8, 165.0,
    ];
    let labels = [0, 0, 0, 1, 1, 1];
    let names = ["A1", "A2", "A3", "P1", "P2", "P3"];
    let query = [6.9, 168.0];
    println!("worked example: query width 6.9 cm, weight 168 g");
    let raw = brute_knn(&fruit, 2, &query, 3);
    let (z, mean, sd) = standardize(&fruit, 2);
    let q: Vec<f64> = (0..2).map(|j| (query[j] - mean[j]) / sd[j]).collect();
    let scaled = brute_knn(&z, 2, &q, 3);
    for (title, neigh) in [("raw", &raw), ("standardized", &scaled)] {
        let shown: Vec<String> = neigh
            .iter()
            .map(|n| format!("{} {:.3}", names[n.index], n.dist2.sqrt()))
            .collect();
        let class = ["apple", "pear"][vote(&labels, neigh, 2)];
        println!("  3-NN on {title:12}: {} -> {class}", shown.join(", "));
    }
    let g = GaussianNb::fit(&fruit, 2, &labels, 2, 0.0);
    let p = g.predict_log_proba(&query);
    println!(
        "  Gaussian naive Bayes: P(apple) = {:.6}, P(pear) = {:.2e}",
        p[0].exp(),
        p[1].exp()
    );
}

fn against_sklearn() -> Result<(), Box<dyn Error>> {
    println!("\nagainst scikit-learn (files written by export_for_rust.py)");
    let (x_tr, dim, y_tr) = load("../python/bc_train.csv")?;
    let (x_te, _, y_te) = load("../python/bc_test.csv")?;
    let sk = load_matrix("../python/bc_sklearn.csv")?;
    let tree = KdTree::build(&x_tr, dim, 30);
    let g = GaussianNb::fit(&x_tr, dim, &y_tr, 2, 1e-9);
    let (mut agree_knn, mut agree_tree, mut correct, mut agree_nb) = (0, 0, 0, 0);
    let mut max_diff: f64 = 0.0;
    for (i, q) in x_te.chunks_exact(dim).enumerate() {
        let pred = vote(&y_tr, &brute_knn(&x_tr, dim, q, 5), 2);
        let pred_tree = vote(&y_tr, &tree.knn(q, 5), 2);
        agree_knn += usize::from(pred == sk[i][0] as usize);
        agree_tree += usize::from(pred_tree == pred);
        correct += usize::from(pred == y_te[i]);
        agree_nb += usize::from(g.predict(q) == sk[i][1] as usize);
        for (c, lp) in g.predict_log_proba(q).iter().enumerate() {
            max_diff = max_diff.max((lp - sk[i][2 + c]).abs());
        }
    }
    let n = y_te.len();
    println!(
        "  breast cancer, 5-NN: accuracy {:.4}; agrees with sklearn on {agree_knn}/{n}, k-d tree with brute force on {agree_tree}/{n}",
        correct as f64 / n as f64
    );
    println!(
        "  breast cancer, Gaussian NB: agrees on {agree_nb}/{n}; max |log-proba diff| {max_diff:.1e}"
    );
    let (x_tr, dim, y_tr) = load("../python/digits_train.csv")?;
    let (x_te, _, _) = load("../python/digits_test.csv")?;
    let sk = load_matrix("../python/digits_sklearn.csv")?;
    let m = MultinomialNb::fit(&x_tr, dim, &y_tr, 10, 1.0);
    let (mut agree, mut max_diff) = (0, 0.0f64);
    for (i, q) in x_te.chunks_exact(dim).enumerate() {
        agree += usize::from(m.predict(q) == sk[i][0] as usize);
        for (c, lp) in m.predict_log_proba(q).iter().enumerate() {
            max_diff = max_diff.max((lp - sk[i][1 + c]).abs());
        }
    }
    println!(
        "  digits, multinomial NB: agrees on {agree}/{}; max |log-proba diff| {max_diff:.1e}",
        sk.len()
    );
    Ok(())
}

fn timings() {
    const N: usize = 100_000;
    const Q: usize = 1_000;
    const K: usize = 10;
    println!("\nexact {K}-NN, {N} points, {Q} queries, one thread, milliseconds, best of 3");
    println!("  uniform points in [0, 1]^d");
    println!("      d   brute, one sum   brute, 8 sums   brute, tiled   k-d build   k-d query");
    let mut rng = SplitMix64(42);
    let run = |dim: usize, pts: &[f64], qs: &[f64]| {
        let (t_scalar, _): (f64, Vec<_>) = best_of(|| {
            qs.chunks_exact(dim)
                .map(|q| brute_knn_with(pts, dim, q, K, sq_dist_scalar))
                .collect()
        });
        let (t_brute, truth): (f64, Vec<_>) = best_of(|| {
            qs.chunks_exact(dim)
                .map(|q| brute_knn(pts, dim, q, K))
                .collect()
        });
        let (t_tiled, tiled) = best_of(|| brute_knn_blocked(pts, dim, qs, K));
        assert_eq!(
            tiled, truth,
            "tiled and plain brute force disagree at d = {dim}"
        );
        let (t_build, tree) = best_of(|| KdTree::build(pts, dim, 30));
        let (t_query, found): (f64, Vec<_>) =
            best_of(|| qs.chunks_exact(dim).map(|q| tree.knn(q, K)).collect());
        assert_eq!(
            found, truth,
            "k-d tree and brute force disagree at d = {dim}"
        );
        (t_scalar, t_brute, t_tiled, t_build, t_query)
    };
    for dim in [2, 4, 8, 16, 32, 64] {
        let pts: Vec<f64> = (0..N * dim).map(|_| rng.next_f64()).collect();
        let qs: Vec<f64> = (0..Q * dim).map(|_| rng.next_f64()).collect();
        let (s, b, t, tb, tq) = run(dim, &pts, &qs);
        println!("  {dim:5}  {s:15.1}  {b:14.1}  {t:13.1}  {tb:10.1}  {tq:10.1}");
    }
    // four orthonormal directions in 64 dimensions (Gram-Schmidt on Gaussian vectors)
    let mut basis: Vec<Vec<f64>> = Vec::new();
    while basis.len() < 4 {
        let mut v: Vec<f64> = (0..64).map(|_| rng.next_gaussian()).collect();
        for b in &basis {
            let dot: f64 = v.iter().zip(b).map(|(x, y)| x * y).sum();
            v.iter_mut().zip(b).for_each(|(x, y)| *x -= dot * y);
        }
        let norm = v.iter().map(|x| x * x).sum::<f64>().sqrt();
        basis.push(v.iter().map(|x| x / norm).collect());
    }
    let mut embed = |count: usize| -> Vec<f64> {
        let mut out = vec![0.0; count * 64];
        for row in out.as_chunks_mut::<64>().0 {
            for b in &basis {
                let c = rng.next_f64();
                row.iter_mut().zip(b).for_each(|(x, y)| *x += c * y);
            }
        }
        out
    };
    let pts = embed(N);
    let qs = embed(Q);
    println!("  points on a random 4-dimensional plane inside 64 dimensions");
    let (s, b, t, tb, tq) = run(64, &pts, &qs);
    println!(
        "  {:5}  {s:15.1}  {b:14.1}  {t:13.1}  {tb:10.1}  {tq:10.1}",
        64
    );
}

fn main() -> Result<(), Box<dyn Error>> {
    worked_example();
    against_sklearn()?;
    timings();
    Ok(())
}
```

Output (run 4 of 4, `cargo run --release`):

```text
worked example: query width 6.9 cm, weight 168 g
  3-NN on raw         : A2 2.062, P3 3.195, P1 7.058 -> pear
  3-NN on standardized: A2 0.880, A1 1.116, P1 1.627 -> apple
  Gaussian naive Bayes: P(apple) = 0.999999, P(pear) = 8.22e-7

against scikit-learn (files written by export_for_rust.py)
  breast cancer, 5-NN: accuracy 0.9474; agrees with sklearn on 171/171, k-d tree with brute force on 171/171
  breast cancer, Gaussian NB: agrees on 171/171; max |log-proba diff| 2.3e-13
  digits, multinomial NB: agrees on 540/540; max |log-proba diff| 1.1e-12

exact 10-NN, 100000 points, 1000 queries, one thread, milliseconds, best of 3
  uniform points in [0, 1]^d
      d   brute, one sum   brute, 8 sums   brute, tiled   k-d build   k-d query
      2            233.1           386.8          479.4        13.6         2.0
      4            525.5           365.7          481.1        20.7         4.3
      8            446.1           471.7          612.7        44.2        69.0
     16            685.9           523.8          514.8        90.2       986.1
     32           1997.4          1695.2          885.1       339.3      1734.3
     64           8990.5          4749.6         1477.5       423.4      7134.9
  points on a random 4-dimensional plane inside 64 dimensions
     64           9542.6          4406.0         1566.6       388.6       178.7
```

**Reading it.**

- **The same answers as Python.** The worked example gives pear on the raw features and apple after standardizing, with the distances of the hand calculation, and P(pear) = 8.22 × 10⁻⁷ is what the log joints −4.5806 and −18.5918 give after normalizing. On breast cancer, 5-NN agrees with scikit-learn on all 171 test points (accuracy 0.9474), and the k-d tree with brute force on all 171; Gaussian naive Bayes agrees on all 171 with log-probabilities within 2.3 × 10⁻¹³, and multinomial naive Bayes on all 540 digits within 1.1 × 10⁻¹². Differences of that size come from adding in a different order.
- **Eight sums pay only with enough coordinates.** At d = 64 the eight-sum distance makes brute force 1.6 to 1.9 times faster than the one-sum loop. At d = 2 it is 1.4 to 1.7 times slower: with fewer than eight coordinates every pair goes through the remainder loop, after setting up and adding eight empty sums.
- **At d = 64 plain brute force waits for memory.** The 100,000 points take 100,000 × 64 × 8 bytes = 51.2 MB, far more than the caches hold, so each query streams 51.2 MB from memory: about 51 GB for 1,000 queries. Tiling reuses each 128 KB block of points for 32 queries, which cuts that traffic 32-fold to 1.6 GB, and is 3.2 to 3.5 times faster than the eight-sum loop and 5.4 to 6.2 times faster than the one-sum loop. At small d the points fit in the caches anyway, and tiling changes little.
- **The k-d tree repeats scikit-learn’s story.** It is 169 to 240 times faster than tiled brute force at d = 2 and still 5.8 to 8.9 times faster at d = 8; it is 1.4 to 2.0 times slower at d = 16 and 4.6 to 5.4 times slower at d = 64. On the 4-dimensional plane inside 64 dimensions it is 24 to 40 times faster than on uniform 64-dimensional points, and 4.7 to 8.9 times faster than tiled brute force. Paired by round with the Python runs, this simple tree is 1.4 to 2.4 times faster than scikit-learn’s k-d tree at d = 2 and 2.9 to 4.0 times faster at d = 64; on the plane the two are within a factor of 1.7 of each other.
- **The hand-written loops lose to scikit-learn’s brute force.** At d = 64, tiled brute force is 4.2 to 5.0 times slower than scikit-learn’s brute force in the same round. Two things separate them, and the next two experiments measure each: the instructions the compiler was allowed to use, and the formulation as a matrix product.

**Built for this processor.** By default rustc compiles for any x86-64 processor, which guarantees only SSE2: vectors of two doubles and no fused multiply-add. `RUSTFLAGS="-C target-cpu=native"` lets it use everything this Xeon has, including AVX2, AVX-512 and FMA; the binary may then stop with an illegal instruction on an older processor. `run_more.sh` in the bundle builds the same code that way into a separate target folder and runs it four times (`runs/knnnb-rs-native/`). Its timing table, from run 4 (the rest of the output is identical):

```text
exact 10-NN, 100000 points, 1000 queries, one thread, milliseconds, best of 3
  uniform points in [0, 1]^d
      d   brute, one sum   brute, 8 sums   brute, tiled   k-d build   k-d query
      2            448.1           528.3          245.2         9.6         1.3
      4            339.3           592.8          279.7        15.5         3.7
      8            602.1           680.0          411.4        33.0        77.7
     16            779.2           782.5          616.4        72.0       914.7
     32           1815.4          1136.2          854.7       143.5      1244.8
     64           5672.2          3120.8         1170.2       725.5      3061.9
  points on a random 4-dimensional plane inside 64 dimensions
     64           8557.4          2327.7          974.4       694.4       201.7
```

Over the four runs at d = 64, the eight-sum loop drops from 4,750–5,533 ms to 1,997–3,121 ms, the k-d tree query from 7,042–9,018 ms to 1,991–3,297 ms, and tiled brute force from 1,478–1,675 ms to 1,089–1,170 ms. The one-sum loop improves least (5,462–7,857 ms against 8,265–9,716 ms): its additions still wait for one another, whatever the width of the vectors. Even built for the processor, tiled brute force stays about three times slower than scikit-learn’s 334–352 ms.

### linfa, and brute force as a matrix product: `knnnb-ext/src/main.rs`

Three experiments. linfa-bayes is checked against scikit-learn’s predictions and log-probabilities; linfa-nn’s linear search, k-d tree and ball tree are checked against the answers of `knnnb-rs` and timed; and brute force is written as a matrix product, the way scikit-learn and FAISS compute it, with ndarray’s `general_mat_mul`. Without a BLAS feature, ndarray hands that product to the matrixmultiply crate (0.3.11 here), which copies blocks of both matrices into cache-sized panels and picks a vector kernel for the processor at run time, so it needs no `target-cpu` flag. This crate ran four times in the second set of runs (`run_more.sh`), alternating with the native build above.

```rust
//! linfa-bayes and linfa-nn 0.9.0 checked against scikit-learn and against knnnb-rs, and
//! brute-force search written as a matrix product with ndarray.

use knnnb_rs::{MultinomialNb as OurMultinomial, Neighbour, SplitMix64, TopK, brute_knn_blocked};
use linfa::prelude::*;
use linfa_bayes::{GaussianNb, MultinomialNb, NaiveBayes};
use linfa_nn::{CommonNearestNeighbour, NearestNeighbour, distance::L2Dist};
use ndarray::linalg::general_mat_mul;
use ndarray::{Array1, Array2, ArrayView1, s};
use std::error::Error;
use std::time::Instant;

type Table = (Array2<f64>, Array1<usize>);

/// Comma-separated rows; the last column is the label.
fn load(path: &str) -> Result<Table, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let rows: Vec<Vec<f64>> = text
        .lines()
        .filter(|l| !l.is_empty())
        .map(|l| l.split(',').map(str::parse).collect())
        .collect::<Result<_, _>>()?;
    let dim = rows[0].len() - 1;
    let x = Array2::from_shape_fn((rows.len(), dim), |(i, j)| rows[i][j]);
    let y = rows.iter().map(|r| r[dim] as usize).collect();
    Ok((x, y))
}

fn load_matrix(path: &str) -> Result<Vec<Vec<f64>>, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    Ok(text
        .lines()
        .filter(|l| !l.is_empty())
        .map(|l| l.split(',').map(str::parse).collect())
        .collect::<Result<_, _>>()?)
}

fn naive_bayes() -> Result<(), Box<dyn Error>> {
    println!("linfa-bayes 0.9.0 against scikit-learn");
    let (x_tr, y_tr) = load("../python/bc_train.csv")?;
    let (x_te, _) = load("../python/bc_test.csv")?;
    let sk = load_matrix("../python/bc_sklearn.csv")?;
    let model = GaussianNb::params().fit(&Dataset::new(x_tr, y_tr))?;
    let pred = model.predict(&x_te);
    let (log_proba, _) = model.predict_log_proba(x_te.view());
    let agree = pred
        .iter()
        .zip(&sk)
        .filter(|(p, s)| **p == s[1] as usize)
        .count();
    let mut max_diff: f64 = 0.0;
    for (i, row) in log_proba.rows().into_iter().enumerate() {
        for (c, v) in row.iter().enumerate() {
            max_diff = max_diff.max((v - sk[i][2 + c]).abs());
        }
    }
    println!(
        "  breast cancer, GaussianNb: agrees on {agree}/{}; max |log-proba diff| {max_diff:.1e}",
        sk.len()
    );

    let (x_tr, y_tr) = load("../python/digits_train.csv")?;
    let (x_te, _) = load("../python/digits_test.csv")?;
    let sk = load_matrix("../python/digits_sklearn.csv")?;
    let ours = OurMultinomial::fit(
        x_tr.as_slice().expect("standard layout"),
        x_tr.ncols(),
        y_tr.as_slice().expect("contiguous"),
        10,
        1.0,
    );
    let model = MultinomialNb::params()
        .alpha(1.0)
        .fit(&Dataset::new(x_tr, y_tr))?;
    let pred = model.predict(&x_te);
    let agree = pred
        .iter()
        .zip(&sk)
        .filter(|(p, s)| **p == s[0] as usize)
        .count();
    let (log_proba, _) = model.predict_log_proba(x_te.view());
    let bad_rows = log_proba
        .rows()
        .into_iter()
        .filter(|r| r.iter().any(|v| !v.is_finite()))
        .count();
    let mut max_diff: f64 = 0.0;
    let mut finite_rows = 0;
    for (i, row) in log_proba.rows().into_iter().enumerate() {
        if row.iter().all(|v| v.is_finite()) {
            finite_rows += 1;
            for (c, v) in row.iter().enumerate() {
                max_diff = max_diff.max((v - sk[i][1 + c]).abs());
            }
        }
    }
    println!(
        "  digits, MultinomialNb: predictions agree on {agree}/{}; log-probabilities not finite \
         for {bad_rows} test images; max |diff| on the other {finite_rows}: {max_diff:.1e}",
        sk.len()
    );
    let jll = ours.joint_log_likelihood(x_te.row(0).as_slice().expect("contiguous"));
    let top = jll.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    println!(
        "  first test image: largest joint log-likelihood {top:.1}, so exp() of every class \
         underflows to {:e}",
        top.exp()
    );
    let ours_lp = ours.predict_log_proba(x_te.row(0).as_slice().expect("contiguous"));
    println!(
        "  knnnb-rs subtracts the maximum first: its log P(class) for that image {:.3e} \
         (sklearn {:.3e}); linfa gives {}",
        ours_lp[sk[0][0] as usize],
        sk[0][1 + sk[0][0] as usize],
        log_proba[[0, sk[0][0] as usize]]
    );
    Ok(())
}

fn neighbours() -> Result<(), Box<dyn Error>> {
    const N: usize = 100_000;
    const Q: usize = 1_000;
    const K: usize = 10;
    println!(
        "\nlinfa-nn 0.9.0: exact {K}-NN, {N} uniform points, {Q} queries, milliseconds, best of 3"
    );
    println!(
        "      d   linear search    k-d build    k-d query   ball build   ball query   matches knnnb-rs"
    );
    let mut rng = SplitMix64(42);
    for dim in [2, 8, 32] {
        let pts: Vec<f64> = (0..N * dim).map(|_| rng.next_f64()).collect();
        let qs: Vec<f64> = (0..Q * dim).map(|_| rng.next_f64()).collect();
        let truth = brute_knn_blocked(&pts, dim, &qs, K);
        let points = Array2::from_shape_vec((N, dim), pts)?;
        let queries = Array2::from_shape_vec((Q, dim), qs)?;
        let mut cells = Vec::new();
        let mut all_match = true;
        for algo in [
            CommonNearestNeighbour::LinearSearch,
            CommonNearestNeighbour::KdTree,
            CommonNearestNeighbour::BallTree,
        ] {
            let (mut build, mut query) = (f64::INFINITY, f64::INFINITY);
            for _ in 0..3 {
                let t0 = Instant::now();
                let index = algo.from_batch_with_leaf_size(&points, 30, L2Dist)?;
                build = build.min(t0.elapsed().as_secs_f64() * 1e3);
                let t0 = Instant::now();
                let found: Vec<Vec<usize>> = queries
                    .rows()
                    .into_iter()
                    .map(|q: ArrayView1<f64>| {
                        index
                            .k_nearest(q, K)
                            .map(|v| v.into_iter().map(|(_, i)| i).collect())
                    })
                    .collect::<Result<_, _>>()?;
                query = query.min(t0.elapsed().as_secs_f64() * 1e3);
                for (got, want) in found.iter().zip(&truth) {
                    let want: Vec<usize> = want.iter().map(|n| n.index).collect();
                    all_match &= *got == want;
                }
            }
            if algo == CommonNearestNeighbour::LinearSearch {
                cells.push(format!("{query:14.1}"));
            } else {
                cells.push(format!("{build:11.1}  {query:11.1}"));
            }
        }
        println!("  {dim:5}  {}  {all_match:>17}", cells.join("  "));
    }
    Ok(())
}

/// Exact k-NN with the distances computed as a matrix product, as scikit-learn and FAISS do:
/// |q - p|^2 = |q|^2 - 2 q.p + |p|^2. The |q|^2 term is the same for every point of one
/// query, so it does not change the ranking and is left out.
fn matrix_product_knn(points: &Array2<f64>, queries: &Array2<f64>, k: usize) -> Vec<Vec<usize>> {
    const QUERY_BLOCK: usize = 256;
    const POINT_BLOCK: usize = 4096; // a 256 x 4096 block of products is 8 MB
    let (n, nq) = (points.nrows(), queries.nrows());
    let p_sq: Vec<f64> = points.rows().into_iter().map(|r| r.dot(&r)).collect();
    let mut tops: Vec<TopK> = (0..nq).map(|_| TopK::new(k)).collect();
    let mut prod = Array2::<f64>::zeros((QUERY_BLOCK, POINT_BLOCK));
    for q0 in (0..nq).step_by(QUERY_BLOCK) {
        let qb = queries.slice(s![q0..(q0 + QUERY_BLOCK).min(nq), ..]);
        for p0 in (0..n).step_by(POINT_BLOCK) {
            let p1 = (p0 + POINT_BLOCK).min(n);
            let pb = points.slice(s![p0..p1, ..]);
            let mut block = prod.slice_mut(s![..qb.nrows(), ..p1 - p0]);
            general_mat_mul(-2.0, &qb, &pb.t(), 0.0, &mut block); // block = -2 Q P^T
            for (row, top) in block.rows().into_iter().zip(&mut tops[q0..]) {
                for (j, v) in row.iter().enumerate() {
                    let dist2 = v + p_sq[p0 + j];
                    if dist2 <= top.worst() {
                        top.push(Neighbour {
                            dist2,
                            index: p0 + j,
                        });
                    }
                }
            }
        }
    }
    tops.into_iter()
        .map(|t| t.into_sorted().iter().map(|nb| nb.index).collect())
        .collect()
}

fn matrix_product() -> Result<(), Box<dyn Error>> {
    const N: usize = 100_000;
    const Q: usize = 1_000;
    const K: usize = 10;
    println!(
        "\nbrute force as a matrix product (ndarray 0.16, matrixmultiply): exact {K}-NN, {N} uniform points, {Q} queries"
    );
    println!("      d   milliseconds, best of 3   matches knnnb-rs");
    let mut rng = SplitMix64(42);
    for dim in [2, 4, 8, 16, 32, 64] {
        let pts: Vec<f64> = (0..N * dim).map(|_| rng.next_f64()).collect();
        let qs: Vec<f64> = (0..Q * dim).map(|_| rng.next_f64()).collect();
        let truth: Vec<Vec<usize>> = brute_knn_blocked(&pts, dim, &qs, K)
            .into_iter()
            .map(|v| v.iter().map(|nb| nb.index).collect())
            .collect();
        let points = Array2::from_shape_vec((N, dim), pts)?;
        let queries = Array2::from_shape_vec((Q, dim), qs)?;
        let mut best = f64::INFINITY;
        let mut found = Vec::new();
        for _ in 0..3 {
            let t0 = Instant::now();
            found = matrix_product_knn(&points, &queries, K);
            best = best.min(t0.elapsed().as_secs_f64() * 1e3);
        }
        let matches = found.iter().zip(&truth).filter(|(a, b)| a == b).count();
        println!("  {dim:5}  {best:24.1}   {matches:>9}/{Q}");
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    naive_bayes()?;
    neighbours()?;
    matrix_product()?;
    Ok(())
}
```

Output (run 4 of 4, `cargo run --release`):

```text
linfa-bayes 0.9.0 against scikit-learn
  breast cancer, GaussianNb: agrees on 171/171; max |log-proba diff| 2.3e-13
  digits, MultinomialNb: predictions agree on 540/540; log-probabilities not finite for 538 test images; max |diff| on the other 2: 7.3e-3
  first test image: largest joint log-likelihood -1172.0, so exp() of every class underflows to 0e0
  knnnb-rs subtracts the maximum first: its log P(class) for that image -4.604e-10 (sklearn -4.604e-10); linfa gives inf

linfa-nn 0.9.0: exact 10-NN, 100000 uniform points, 1000 queries, milliseconds, best of 3
      d   linear search    k-d build    k-d query   ball build   ball query   matches knnnb-rs
      2          2045.3         33.5          3.4         39.2          5.2               true
      8          2260.6         51.2         92.4         73.1        272.9               true
     32          4872.7        106.0      12444.6        256.3       7862.8               true

brute force as a matrix product (ndarray 0.16, matrixmultiply): exact 10-NN, 100000 uniform points, 1000 queries
      d   milliseconds, best of 3   matches knnnb-rs
      2                     361.9        1000/1000
      4                     442.3        1000/1000
      8                     262.8        1000/1000
     16                     350.7        1000/1000
     32                     301.9        1000/1000
     64                     603.9        1000/1000
```

**Reading it.**

- **linfa-bayes predicts correctly, and its multinomial probabilities break.** `GaussianNb` agrees with scikit-learn on all 171 breast-cancer points, with log-probabilities within 2.3 × 10⁻¹³. `MultinomialNb` agrees on all 540 digit predictions, but its log-probabilities are infinite (+∞) for 538 of the 540 test images. Version 0.9.0 normalizes the joint log-likelihoods as log(Σ exp(jll)) without subtracting the maximum first. A digit image has 64 pixel values that add up to a few hundred counts, each adding a log-probability of a few nats, so its joint log-likelihoods lie mostly far below the −745 at which exp() becomes 0 in double precision; the first image’s largest is −1172.0. Every exp() is then 0, the log of the sum is −∞, and the subtraction gives +∞. `predict` only compares joint log-likelihoods, so it never meets the problem. The script below reproduces the failure in NumPy.
- **linfa-nn’s three indexes return the right neighbours** (the last column: true at every d), at very different costs. The linear search takes 1,977–2,045 ms at d = 2, 8 to 9 times as long as `knnnb-rs`’s one-sum brute force, because for every query it builds a heap holding all 100,000 points, each entry carrying a view of its point, and then pops 10; a heap bounded at k rejects most points with one comparison. Its k-d tree wraps the kdtree 0.7 crate, a pointer-based tree with midpoint splits, built by inserting the points one at a time and searched best-first through a priority queue that computes the distance to each candidate cell’s bounding box: 2.4–3.4 ms at d = 2, but 7,489–12,445 ms at d = 32, where the k-d tree of `knnnb-rs` took 1,221–1,734 ms.
- **The matrix product closes most of the gap.** Written as ‖p‖² − 2 q·p and handed to matrixmultiply, brute force at d = 64 takes 407–658 ms and returns exactly the same neighbours for all 1,000 queries at every d. That is 1.7 to 2.7 times faster than the tiled loop built for this processor in the same round, and within a factor of 1.2 to 2.0 of scikit-learn’s BLAS version. The product does the same arithmetic as the loops; what it adds is a micro-kernel that keeps a block of results in registers and reuses every value it loads many times. At d = 2 it does no better than the loops (228–372 ms): with two coordinates each product entry is two multiplications, and the time goes into writing and scanning the 100 million entries.
- **The formulation has a precision cost.** ‖q‖² − 2 q·p + ‖p‖² subtracts large numbers to get a small one when q and p are close and far from the origin, so very near neighbours can swap places or get slightly negative squared distances. Here every answer matched; with near-duplicate points, re-rank the shortlist with exact distances.

The NumPy reproduction of the linfa-bayes failure, run after `export_for_rust.py`:

```python
"""Why linfa-bayes 0.9.0 returns non-finite log-probabilities on the digits test set: its
normalization log(sum(exp(jll))) does not subtract the maximum first. Reproduced here in
NumPy on scikit-learn's joint log-likelihoods. Run export_for_rust.py first."""

import numpy as np
from sklearn.naive_bayes import MultinomialNB

train = np.loadtxt("digits_train.csv", delimiter=",")
test = np.loadtxt("digits_test.csv", delimiter=",")
model = MultinomialNB(alpha=1.0).fit(train[:, :-1], train[:, -1].astype(int))
jll = model.predict_joint_log_proba(test[:, :-1])
reference = model.predict_log_proba(test[:, :-1])  # scikit-learn subtracts the maximum

with np.errstate(divide="ignore", invalid="ignore"):
    naive = jll - np.log(np.exp(jll).sum(axis=1, keepdims=True))
finite = np.isfinite(naive).all(axis=1)
top = jll.max(axis=1)
tiny, smallest = np.finfo(np.float64).tiny, np.nextafter(0.0, 1.0)

print(f"{len(jll)} test images; largest joint log-likelihood per image from")
print(f"  {top.min():.1f} to {top.max():.1f}")
print(
    f"log of the smallest normal double {np.log(tiny):.1f}, of the smallest subnormal"
)
print(
    f"  {np.log(smallest):.1f}; exp() of anything below {np.log(smallest) - np.log(2.0):.1f} is 0"
)
print(f"normalizing without the maximum: {(~finite).sum()} rows not finite")
for i in np.flatnonzero(finite):
    err = np.abs(naive[i] - reference[i]).max()
    print(
        f"  finite row {i}: largest jll {top[i]:.1f}, exp of it {np.exp(top[i]):.3g},"
        f" max error {err:.1e}"
    )
```

Output:

```text
540 test images; largest joint log-likelihood per image from
  -1489.2 to -600.6
log of the smallest normal double -708.4, of the smallest subnormal
  -744.4; exp() of anything below -745.1 is 0
normalizing without the maximum: 538 rows not finite
  finite row 45: largest jll -600.6, exp of it 1.51e-261, max error 0.0e+00
  finite row 164: largest jll -741.0, exp of it 1.48e-322, max error 7.3e-03
```

The two images that survive are the only ones whose largest joint log-likelihood lies above −745.1. The first (−600.6) is still in the normal range and comes out exact. The second (−741.0) lands among the subnormal numbers, which keep only a few significant bits below 2.2 × 10⁻³⁰⁸; that costs 7.3 × 10⁻³ in the log-probabilities, the error linfa showed.

**What the Rust side teaches.** Check a library’s numbers, not only its predictions: linfa-bayes classifies every digit correctly and returns infinities as probabilities. For exact search, the formulation matters more than the language: the same Rust is 4 to 5 times slower than scikit-learn as a loop and close to it as a matrix product. And build for the processor the code will run on, or use kernels that choose at run time, as matrixmultiply and OpenBLAS do.

## [L4] Theory and proofs

Five results frame the two methods: how close nearest neighbours get to the Bayes error, when they get there, why they stop working in high dimensions, when a generative model beats a discriminative one, and why naive Bayes classifies better than its assumption deserves. Two scripts test them.

### 1. Cover and Hart: half the information is in the nearest neighbour

*Theorem* (Cover and Hart, 1967). Let R\* be the Bayes error of an M-class problem and R the error of the 1-NN rule as the number of training points goes to infinity. Under their regularity conditions,

```math
R^* \;\le\; R \;\le\; R^*\Big(2 - \frac{M}{M-1}\,R^*\Big), \qquad M = 2:\quad R \le 2R^*(1 - R^*)
```

The two-class proof is derivation 6: the limit is E\[2η(1 − η)\], and Jensen’s inequality bounds it. The bounds are tight: the lower one is reached when η is 0 or 1 everywhere (R\* = 0, and 1-NN is then perfect), the upper one when the Bayes error is the same at every point. Cover and Hart’s reading: with unlimited data, the single nearest neighbour holds at least half of the information about the label. Later work proved the limit under much weaker conditions (Devroye, Györfi and Lugosi, 1996).

### 2. Stone: enough neighbours, and the Bayes error is reached

*Theorem* (Stone, 1977). If k → ∞ and k/n → 0 as n → ∞, the error of the k-NN rule converges to R\* for every distribution of (X, Y) in ℝᵈ.

A rule with this property is called *universally consistent*: it needs no assumption about the data at all. Derivation 5 gives the intuition: k → ∞ removes the variance of the vote and k/n → 0 shrinks the neighbourhood, which removes the bias. The price of universality is that there is no universal rate. For any rule and any sequence aₙ → 0, some distribution makes the error converge more slowly than aₙ (Devroye, Györfi and Lugosi, 1996). Rates need assumptions: if the regression function is Lipschitz in d ≥ 3 dimensions and the inputs are bounded, the k-NN regression error falls like n^(−2/(2+d)) with k of order n^(2/(2+d)) (Györfi and co-authors, 2002), so 10 dimensions give n^(−1/6). Chaudhuri and Dasgupta (2014) give finite-sample rates for classification that depend on how much probability lies near the decision boundary.

### 3. The curse of dimensionality

The exponent 1/d in derivation 5 appears in three ways.

- *Neighbourhoods are not local.* To hold a fraction r of uniform data in \[0, 1\]ᵈ, a cube needs edge r^(1/d). In 10 dimensions, 10% of the data needs 79% of each edge (`curse.py`, section 2): the “nearest” points are far away along every axis.
- *Distances concentrate.* Beyer and co-authors (1999) proved that if the spread of the distances from a query shrinks relative to their mean as d grows, then for every ε > 0, P(D\_max ≤ (1 + ε) D\_min) → 1: the farthest point is barely farther than the nearest. For independent coordinates this happens by the law of large numbers. Section 1 of `curse.py` measures it: the median of (D\_max − D\_min)/D\_min falls from 1,747 in one dimension to 7.5 in five, 0.42 in a hundred and 0.12 in a thousand.
- *Irrelevant features drown the relevant ones.* Each noise feature adds to every distance a term that has nothing to do with the label. Section 3 adds pure-noise features to the two-dimensional problem of `knn.py`: the 15-NN error rises from 0.1738 to 0.3530 with 128 noise features, while 15-NN on the two relevant features stays at 0.174.

The real escape is that data is rarely spread over all of ℝᵈ. Images, text embeddings and sensor readings lie near sets of much lower intrinsic dimension, and the rates above depend on that dimension, not on the number of coordinates. The scale layer shows search methods taking advantage of it.

### 4. Generative against discriminative (Ng and Jordan, 2002)

Take a generative–discriminative pair: naive Bayes and logistic regression, which describe the same linear classifiers (derivation 3). Ng and Jordan proved two things.

1. *Asymptotically, the discriminative model is at least as good.* Logistic regression converges to the best linear classifier in the class; naive Bayes converges to the classifier its (possibly wrong) model implies, so ε(h\_Dis,∞) ≤ ε(h\_Gen,∞). If the naive Bayes assumption holds, both reach the same error.
2. *The generative model gets there faster.* With n features, logistic regression needs m = O(n) examples to come within a fixed margin of its asymptotic error, as its VC dimension n + 1 suggests (12.5). Naive Bayes estimates each parameter from all the data on its own, and its parameters are close to their limits after O(log n) examples; under further conditions, so is its error.

So with few examples naive Bayes should win, and with many, logistic regression should win or tie. On 15 UCI data sets they found exactly this pattern, with the curves crossing in most of them.

### 5. Why naive Bayes works anyway

Naive Bayes is optimal under 0–1 loss whenever, at every x, the class with the largest naive-Bayes score is the class with the largest true probability; the probabilities themselves may be badly wrong. Domingos and Pazzani (1997) showed that this region is far larger than the region where the independence assumption holds, and that it includes, for example, conjunctions and disjunctions of features, which violate independence. Hand and Yu (2001) review the empirical record and reach the same conclusion: as a classifier, “idiot’s Bayes” is often competitive; as a probability model it is not. Derivation 4 is the other side of the same coin.

### Testing the theory: `curse.py`

```python
"""Where nearest neighbours break and where they are guaranteed to work: distance
concentration in high dimensions, irrelevant features, and the Cover-Hart bound."""

import csv
from math import exp, log, pi, sqrt

import numpy as np
from numpy.typing import NDArray
from scipy.integrate import quad
from scipy.special import expit, ndtr
from sklearn.neighbors import KNeighborsClassifier

Array = NDArray[np.float64]
rng = np.random.default_rng(0)

print("1. Distance concentration: 1,000 uniform points in [0, 1]^d, 100 query points")
print("       d   nearest  farthest  (farthest - nearest) / nearest")
for d in (1, 2, 5, 10, 20, 50, 100, 1000):
    pts, queries = rng.random((1000, d)), rng.random((100, d))
    dist = np.sqrt(
        np.maximum(
            (queries**2).sum(1)[:, None]
            + (pts**2).sum(1)[None, :]
            - 2 * queries @ pts.T,
            0,
        )
    )
    near, far = dist.min(axis=1), dist.max(axis=1)
    contrast = np.median((far - near) / near)
    print(f"   {d:5}  {near.mean():8.4f}  {far.mean():8.4f}  {contrast:12.3f} (median)")

print("\n2. Edge of the cube that holds a fraction r of uniform data: r ** (1/d)")
print("       d    r = 0.001   r = 0.01   r = 0.1")
for d in (1, 2, 3, 10, 100):
    print(
        f"   {d:5}  {0.001 ** (1 / d):10.3f}  {0.01 ** (1 / d):9.3f}  {0.1 ** (1 / d):8.3f}"
    )

print("\n3. Irrelevant features: the 2-D problem of knn.py plus p pure-noise features")
SCALE = 3.0
t = 2 * SCALE**2 * log(SCALE**2) / (SCALE**2 - 1)
bayes2 = 0.5 * (exp(-t / 2) + 1 - exp(-t / (2 * SCALE**2)))
print(
    f"   Bayes error {bayes2:.4f} for every p; 500 training points, 10,000 test points"
)


def sample(n: int, p: int) -> tuple[Array, NDArray[np.int64]]:
    y = np.repeat([0, 1], n // 2)
    signal = rng.normal(size=(n, 2))
    signal[y == 1] *= SCALE
    return np.hstack([signal, rng.normal(size=(n, p))]), y


print("       p   15-NN error   15-NN on the 2 relevant features only")
rows = []
for p in (0, 2, 4, 8, 16, 32, 64, 128):
    errs, errs_sel = [], []
    for _ in range(10):
        x_tr, y_tr = sample(500, p)
        x_te, y_te = sample(10_000, p)
        m = KNeighborsClassifier(15, algorithm="brute").fit(x_tr, y_tr)
        errs.append((m.predict(x_te) != y_te).mean())
        m2 = KNeighborsClassifier(15, algorithm="brute").fit(x_tr[:, :2], y_tr)
        errs_sel.append((m2.predict(x_te[:, :2]) != y_te).mean())
    print(f"   {p:5}  {np.mean(errs):11.4f}  {np.mean(errs_sel):11.4f}")
    rows.append([str(p), f"{np.mean(errs):.5f}"])
with open("irrelevant.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["noise_features", "error"])
    w.writerows(rows)

print("\n4. Cover and Hart: N(-1, 1) against N(1, 1) in one dimension, equal priors")
bayes = float(ndtr(-1.0))


def density(x: float) -> float:
    return 0.5 * (exp(-((x + 1) ** 2) / 2) + exp(-((x - 1) ** 2) / 2)) / sqrt(2 * pi)


def eta(x: float) -> float:  # P(y = 1 | x)
    return float(expit(2 * x))


r1 = quad(lambda x: 2 * eta(x) * (1 - eta(x)) * density(x), -np.inf, np.inf)[0]
print(f"   Bayes error R* = Phi(-1)                 {bayes:.4f}")
print(f"   asymptotic 1-NN error E[2 eta (1 - eta)] {r1:.4f}")
print(f"   Cover-Hart upper bound 2 R* (1 - R*)     {2 * bayes * (1 - bayes):.4f}")


def sample1(n: int) -> tuple[Array, NDArray[np.int64]]:
    y = rng.integers(0, 2, size=n)
    return rng.normal(size=n) + 2.0 * y - 1.0, y


def one_nn(x_tr: Array, y_tr: NDArray[np.int64], x_te: Array) -> NDArray[np.int64]:
    """1-NN in one dimension: sort once, then binary search each query."""
    order = np.argsort(x_tr)
    xs, ys = x_tr[order], y_tr[order]
    i = np.clip(np.searchsorted(xs, x_te), 1, len(xs) - 1)
    left_closer = np.abs(x_te - xs[i - 1]) <= np.abs(xs[i] - x_te)
    return np.where(left_closer, ys[i - 1], ys[i])


x_te, y_te = sample1(200_000)
print("          n   1-NN error   k = sqrt(n) error   (mean of 20 training sets)")
ch_rows = []
for n in (10, 100, 1_000, 10_000, 100_000):
    e1, ek = [], []
    k = max(1, round(sqrt(n)))
    k += k % 2 == 0  # odd k: no ties between two classes
    for _ in range(20):
        x_tr, y_tr = sample1(n)
        e1.append((one_nn(x_tr, y_tr, x_te) != y_te).mean())
        m = KNeighborsClassifier(k).fit(x_tr[:, None], y_tr)
        ek.append((m.predict(x_te[:, None]) != y_te).mean())
    print(f"   {n:8,}   {np.mean(e1):10.4f}   {np.mean(ek):10.4f} (k = {k})")
    ch_rows.append([str(n), f"{np.mean(e1):.5f}", f"{np.mean(ek):.5f}", str(k)])
with open("cover_hart.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["n", "error_1nn", "error_sqrt_n", "k"])
    w.writerows(ch_rows)
```

Output:

```text
1. Distance concentration: 1,000 uniform points in [0, 1]^d, 100 query points
       d   nearest  farthest  (farthest - nearest) / nearest
       1    0.0005    0.7480      1746.739 (median)
       2    0.0159    1.0150        68.975 (median)
       5    0.1790    1.4955         7.500 (median)
      10    0.5026    1.9031         2.677 (median)
      20    1.0386    2.4869         1.366 (median)
      50    2.1189    3.5749         0.682 (median)
     100    3.3142    4.7406         0.424 (median)
    1000   12.1792   13.6165         0.118 (median)

2. Edge of the cube that holds a fraction r of uniform data: r ** (1/d)
       d    r = 0.001   r = 0.01   r = 0.1
       1       0.001      0.010     0.100
       2       0.032      0.100     0.316
       3       0.100      0.215     0.464
      10       0.501      0.631     0.794
     100       0.933      0.955     0.977

3. Irrelevant features: the 2-D problem of knn.py plus p pure-noise features
   Bayes error 0.1623 for every p; 500 training points, 10,000 test points
       p   15-NN error   15-NN on the 2 relevant features only
       0       0.1738       0.1738
       2       0.1862       0.1774
       4       0.1948       0.1753
       8       0.2123       0.1743
      16       0.2347       0.1745
      32       0.2617       0.1735
      64       0.3106       0.1744
     128       0.3530       0.1746

4. Cover and Hart: N(-1, 1) against N(1, 1) in one dimension, equal priors
   Bayes error R* = Phi(-1)                 0.1587
   asymptotic 1-NN error E[2 eta (1 - eta)] 0.2248
   Cover-Hart upper bound 2 R* (1 - R*)     0.2670
          n   1-NN error   k = sqrt(n) error   (mean of 20 training sets)
         10       0.2070       0.2089 (k = 3)
        100       0.2198       0.1742 (k = 11)
      1,000       0.2231       0.1615 (k = 33)
     10,000       0.2249       0.1602 (k = 101)
    100,000       0.2250       0.1596 (k = 317)
```

**Reading it.**

- Both theorems show up on schedule. The 1-NN error climbs to 0.2250, matching the limit E\[2η(1 − η)\] = 0.2248 computed by numerical integration, and stays well inside the Cover–Hart bound of 0.2670; with k = √n, Stone’s conditions hold and the error falls to 0.1596, 0.0009 above the Bayes error.
- The 1-NN error *rises* with n at first (0.2070 at n = 10). With a few points, the nearest neighbour is often far away and its label then reflects the larger region, which here is more reliable than a single close neighbour. Asymptotic statements do not promise monotone curves.
- In 1,000 dimensions the nearest of 1,000 uniform points is 12.2 away and the farthest 13.6: “nearest” has lost its meaning, which is what Beyer and co-authors predicted.

The convergence in section 4, as a picture:

![Growing k reaches the Bayes error; one neighbour stops at 1.4 times it. cover_hart.csv from curse.py · n = 10 to 100,000 training points · 200,000 test points · 20 training sets per size](images/2-growing-k-reaches-the-bayes-error.png)

*cover\_hart.csv from curse.py · n = 10 to 100,000 training points · 200,000 test points · 20 training sets per size*

### Testing the theory: `gen_vs_disc.py`

scikit-learn’s `GaussianNB` gives each class its own variances, which makes the boundary quadratic and the comparison with logistic regression unfair. The script therefore adds `SharedVarianceNB`, the continuous model of Ng and Jordan, whose variances are shared and whose boundary is linear. Every test error is the mean over many random training sets of size m; the rest of the data is the test set.

```python
"""Generative against discriminative (Ng and Jordan, 2002): learning curves of naive Bayes
and logistic regression on two real data sets and on simulated data where the naive Bayes
assumption holds and where it fails."""

import csv
import warnings
from math import erf, sqrt

import numpy as np
from numpy.typing import NDArray
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.datasets import load_breast_cancer, load_digits
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import BernoulliNB, GaussianNB
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore", category=ConvergenceWarning)
Array = NDArray[np.float64]


class SharedVarianceNB(ClassifierMixin, BaseEstimator):
    """Gaussian naive Bayes with one variance per feature shared by all classes: the
    continuous-input model of Ng and Jordan, whose decision boundary is linear."""

    def fit(self, x: Array, y: NDArray[np.int64]) -> "SharedVarianceNB":
        self.classes_, idx = np.unique(y, return_inverse=True)
        k = len(self.classes_)
        self.mean_ = np.array([x[idx == c].mean(axis=0) for c in range(k)])
        resid = x - self.mean_[idx]
        self.var_ = (resid**2).mean(axis=0) + 1e-9 * x.var(axis=0).max()
        self.log_prior_ = np.log(np.bincount(idx) / len(y))
        return self

    def predict(self, x: Array) -> NDArray[np.int64]:
        jll = np.column_stack(
            [
                self.log_prior_[c]
                - 0.5 * (((x - self.mean_[c]) ** 2) / self.var_).sum(axis=1)
                for c in range(len(self.classes_))
            ]
        )
        return self.classes_[jll.argmax(axis=1)]


def logistic(alpha: float) -> ClassifierMixin:
    return make_pipeline(
        StandardScaler(), LogisticRegression(alpha=alpha, max_iter=5000)
    )


def curve(
    x: Array,
    y: NDArray[np.int64],
    models: dict[str, ClassifierMixin],
    sizes: list[int],
    reps: int,
) -> dict[str, list[float]]:
    """Mean test error over `reps` random training sets of each size; the rest is the test set."""
    out: dict[str, list[float]] = {name: [] for name in models}
    for m in sizes:
        errs: dict[str, list[float]] = {name: [] for name in models}
        for r in range(reps):
            x_tr, x_te, y_tr, y_te = train_test_split(
                x, y, train_size=m, stratify=y, random_state=r
            )
            for name, model in models.items():
                model.fit(x_tr, y_tr)
                errs[name].append(float((model.predict(x_te) != y_te).mean()))
        for name in models:
            out[name].append(float(np.mean(errs[name])))
    return out


def show(title: str, sizes: list[int], res: dict[str, list[float]]) -> None:
    print(title)
    print("      m  " + "  ".join(f"{name:>15}" for name in res))
    for i, m in enumerate(sizes):
        print(f"   {m:4}  " + "  ".join(f"{res[name][i]:15.4f}" for name in res))


rows: list[list[str]] = []

x, y = load_breast_cancer(return_X_y=True)
sizes = [10, 20, 40, 80, 160, 320]
res = curve(
    x,
    y,
    {
        "NB shared var": SharedVarianceNB(),
        "GaussianNB": GaussianNB(),
        "logistic a=1e-4": logistic(1e-4),
        "logistic a=1": logistic(1.0),
    },
    sizes,
    reps=100,
)
show(
    "1. Breast cancer (30 features), test error, mean of 100 training sets", sizes, res
)

x, y = load_digits(return_X_y=True)
xb = (x > 7).astype(float)
sizes = [30, 60, 120, 240, 480, 960]
res = curve(
    xb,
    y,
    {
        "Bernoulli NB": BernoulliNB(),
        "logistic a=1e-4": logistic(1e-4),
        "logistic a=1": logistic(1.0),
    },
    sizes,
    reps=20,
)
show(
    "\n2. Digits, pixels > 7 as 64 binary features, 10 classes, mean of 20 training sets",
    sizes,
    res,
)
print("\n3. Simulated: 10 independent Gaussian features, class means 0.4 apart on each")
rng = np.random.default_rng(0)
D, SHIFT, N = 10, 0.4, 40_000
bayes = 0.5 * (1 + erf(-(SHIFT * sqrt(D) / 2) / sqrt(2)))
print(f"   Bayes error Phi(-0.4 * sqrt(10) / 2) = {bayes:.4f}")
y_sim = np.repeat([0, 1], N // 2)
x_sim = rng.normal(size=(N, D)) + SHIFT * y_sim[:, None]
sizes = [20, 50, 100, 200, 500, 2000, 10000]
res = curve(
    x_sim,
    y_sim,
    {"NB shared var": SharedVarianceNB(), "logistic a=1e-4": logistic(1e-4)},
    sizes,
    reps=20,
)
show("   (a) the naive Bayes assumption holds", sizes, res)
for i, m in enumerate(sizes):
    rows.append(
        [
            "holds",
            str(m),
            f"{res['NB shared var'][i]:.5f}",
            f"{res['logistic a=1e-4'][i]:.5f}",
        ]
    )
copies = np.repeat(x_sim[:, :2], 8, axis=1) + 0.1 * rng.normal(size=(N, 16))
x_dup = np.hstack([x_sim, copies])
res = curve(
    x_dup,
    y_sim,
    {"NB shared var": SharedVarianceNB(), "logistic a=1e-4": logistic(1e-4)},
    sizes,
    reps=20,
)
show(
    "   (b) the first two features copied 8 more times each (with small noise): "
    "same information, strongly dependent features",
    sizes,
    res,
)
for i, m in enumerate(sizes):
    rows.append(
        [
            "fails",
            str(m),
            f"{res['NB shared var'][i]:.5f}",
            f"{res['logistic a=1e-4'][i]:.5f}",
        ]
    )
with open("ng_jordan.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["assumption", "m", "naive_bayes", "logistic"])
    w.writerows(rows)
```

Output:

```text
1. Breast cancer (30 features), test error, mean of 100 training sets
      m    NB shared var       GaussianNB  logistic a=1e-4     logistic a=1
     10           0.0826           0.0918           0.1079           0.0944
     20           0.0728           0.0720           0.0824           0.0740
     40           0.0663           0.0642           0.0577           0.0502
     80           0.0641           0.0631           0.0475           0.0372
    160           0.0632           0.0640           0.0469           0.0310
    320           0.0613           0.0627           0.0447           0.0247

2. Digits, pixels > 7 as 64 binary features, 10 classes, mean of 20 training sets
      m     Bernoulli NB  logistic a=1e-4     logistic a=1
     30           0.2716           0.3045           0.2973
     60           0.2017           0.2243           0.2132
    120           0.1578           0.1779           0.1632
    240           0.1312           0.1445           0.1254
    480           0.1203           0.1287           0.1056
    960           0.1118           0.1150           0.0895

3. Simulated: 10 independent Gaussian features, class means 0.4 apart on each
   Bayes error Phi(-0.4 * sqrt(10) / 2) = 0.2635
   (a) the naive Bayes assumption holds
      m    NB shared var  logistic a=1e-4
     20           0.3266           0.3711
     50           0.3072           0.3350
    100           0.2870           0.2949
    200           0.2746           0.2777
    500           0.2670           0.2693
   2000           0.2636           0.2646
   10000           0.2632           0.2633
   (b) the first two features copied 8 more times each (with small noise): same information, strongly dependent features
      m    NB shared var  logistic a=1e-4
     20           0.3814           0.3699
     50           0.3685           0.3870
    100           0.3510           0.3399
    200           0.3438           0.3074
    500           0.3454           0.2807
   2000           0.3437           0.2672
   10000           0.3436           0.2638
```

**Reading it.**

- When the naive Bayes assumption holds (3a), naive Bayes is ahead at every training size, by 0.045 at m = 20 and 0.008 at m = 100, and both reach the Bayes error of 0.2635. That is Ng and Jordan’s picture in its pure form: same destination, different speeds.
- When it fails (3b), the copies of the first two features count nine times each in naive Bayes; it settles at 0.344 and stays there from m = 200 on, while logistic regression, which can give the copies small weights, reaches 0.2638 at m = 10,000.
- On breast cancer the curves cross between m = 20 and m = 40, for either penalty: naive Bayes is best with 10 or 20 tumours, logistic regression from 40 on, ending at 0.0247 against 0.0613.
- On the digits, naive Bayes beats the nearly unpenalized logistic regression (α = 10⁻⁴) at every size up to 960, while the penalized one (α = 1) overtakes it from m = 240. Regularization is a second way of buying the small-sample stability that the generative model gets from its assumptions.

Section 3 of the output as a picture:

![Naive Bayes learns faster when its assumption holds and stalls when it does not. ng_jordan.csv from gen_vs_disc.py · 40,000 simulated points · training sizes 20 to 10,000 · 20 training sets per size](images/3-naive-bayes-learns-faster-when-its.png)

*ng\_jordan.csv from gen\_vs\_disc.py · 40,000 simulated points · training sizes 20 to 10,000 · 20 training sets per size*

## [L4] At scale and in production

At scale the two methods part ways. Naive Bayes stays cheap: training is one counting pass, and a prediction costs O(d × classes) however many examples were counted. k-NN pays at every query, by searching the n stored points, so its production story is the story of neighbour search. This section measures exact search as the dimension grows, then an approximate index, and ends with what changes for naive Bayes when the counts get large.

### Exact and approximate search: `timings.py`

Part 1 runs scikit-learn’s `NearestNeighbors` with `algorithm="brute"`, `"kd_tree"` and `"ball_tree"` (leaf size 30) on 100,000 uniform points and 1,000 queries, for d from 2 to 64, and then on points that lie on a random 4-dimensional plane inside 64 dimensions: 64 coordinates, 4 degrees of freedom. Every tree’s answers are checked against brute force. Part 2 builds a small inverted-file index (IVF) by hand. `threadpoolctl` holds BLAS to one thread, so every method gets one core. Each cell is the best of 3 calls, and the program ran four times (`runs/timings/run1.out` to `run4.out` in the [code bundle](code/)). The machine is a shared cloud VM with two cores (Intel Xeon at 2.30 GHz), and one cell can differ by up to a factor of 2 between runs, so the text gives ranges over the four runs and trusts only what holds in all of them.

```python
"""Exact and approximate neighbour search at scale, on one thread: brute force against
k-d and ball trees as the dimension grows, and an inverted-file index (IVF) that trades
recall for speed."""

import time
from collections.abc import Callable
from functools import partial
from typing import Any

import numpy as np
from numpy.typing import NDArray
from sklearn.cluster import KMeans
from sklearn.neighbors import NearestNeighbors
from threadpoolctl import threadpool_limits

Array = NDArray[np.float64]
Index = NDArray[np.intp]
N, Q, K = 100_000, 1_000, 10


def best_of(f: Callable[[], Any], repeat: int = 3) -> tuple[float, Any]:
    """Fastest of `repeat` calls in milliseconds, and the last call's result."""
    times, out = [], None
    for _ in range(repeat):
        t0 = time.perf_counter()
        out = f()
        times.append(time.perf_counter() - t0)
    return 1000 * min(times), out


def exact(points: Array, queries: Array, algorithm: str) -> tuple[float, float, Index]:
    nn = NearestNeighbors(n_neighbors=K, algorithm=algorithm, leaf_size=30, n_jobs=1)
    build, _ = best_of(lambda: nn.fit(points))
    query, (_, idx) = best_of(lambda: nn.kneighbors(queries))
    return build, query, idx


class IVF:
    """Inverted file: k-means cells; a query scans only the points of its nprobe nearest cells."""

    def __init__(self, points: Array, nlist: int) -> None:
        km = KMeans(n_clusters=nlist, n_init=1, max_iter=20, random_state=0).fit(points)
        self.centres = km.cluster_centers_
        order = np.argsort(km.labels_, kind="stable")
        bounds = np.searchsorted(km.labels_[order], np.arange(nlist + 1))
        self.cells = [order[bounds[c] : bounds[c + 1]] for c in range(nlist)]
        self.points, self.sq = points, (points**2).sum(axis=1)

    def probe(self, queries: Array, nprobe: int) -> Index:
        cd = (queries**2).sum(1)[:, None] - 2 * queries @ self.centres.T
        cd += (self.centres**2).sum(1)[None, :]
        return np.argpartition(cd, nprobe - 1, axis=1)[:, :nprobe]

    def search(self, queries: Array, nprobe: int) -> Index:
        probes = self.probe(queries, nprobe)
        q = len(queries)
        cand_d = np.full((q, nprobe * K), np.inf)  # K best per probed cell, per query
        cand_i = np.full((q, nprobe * K), -1, dtype=np.intp)
        for slot in range(nprobe):
            col = probes[:, slot]
            for c in np.unique(col):
                qi = np.flatnonzero(col == c)
                members = self.cells[c]
                d = self.sq[members][None, :] - 2 * queries[qi] @ self.points[members].T
                kk = min(K, len(members))
                top = np.argpartition(d, kk - 1, axis=1)[:, :kk]
                cols = slice(slot * K, slot * K + kk)
                cand_d[qi, cols] = np.take_along_axis(d, top, axis=1)
                cand_i[qi, cols] = members[top]
        best = np.argpartition(cand_d, K - 1, axis=1)[:, :K]
        return np.take_along_axis(cand_i, best, axis=1)


with threadpool_limits(limits=1):
    rng = np.random.default_rng(0)
    print(
        f"1. Exact {K}-NN search: {N:,} points, {Q:,} queries, milliseconds, best of 3"
    )
    print("   uniform points in [0, 1]^d")
    print("       d   brute query   k-d build   k-d query   ball build   ball query")
    for d in (2, 4, 8, 16, 32, 64):
        pts, qs = rng.random((N, d)), rng.random((Q, d))
        _, t_brute, ref = exact(pts, qs, "brute")
        b_kd, t_kd, idx_kd = exact(pts, qs, "kd_tree")
        b_ball, t_ball, idx_ball = exact(pts, qs, "ball_tree")
        assert (np.sort(idx_kd, 1) == np.sort(ref, 1)).all()
        assert (np.sort(idx_ball, 1) == np.sort(ref, 1)).all()
        print(
            f"   {d:5}  {t_brute:11.1f}  {b_kd:10.1f}  {t_kd:10.1f}  {b_ball:11.1f}  {t_ball:11.1f}"
        )

    print("   points on a random 4-dimensional plane inside 64 dimensions")
    basis = np.linalg.qr(rng.normal(size=(64, 4)))[0].T  # 4 orthonormal rows
    pts, qs = rng.random((N, 4)) @ basis, rng.random((Q, 4)) @ basis
    _, t_brute, ref = exact(pts, qs, "brute")
    b_kd, t_kd, idx_kd = exact(pts, qs, "kd_tree")
    b_ball, t_ball, idx_ball = exact(pts, qs, "ball_tree")
    assert (np.sort(idx_kd, 1) == np.sort(ref, 1)).all()
    print(
        f"   {64:5}  {t_brute:11.1f}  {b_kd:10.1f}  {t_kd:10.1f}  {b_ball:11.1f}  {t_ball:11.1f}"
    )

    print(
        f"\n2. Approximate search with an inverted file: {N:,} points in 32-D, 100 clusters"
    )
    centres = rng.normal(scale=3.0, size=(100, 32))
    pts = centres[rng.integers(0, 100, N)] + rng.normal(size=(N, 32))
    qs = centres[rng.integers(0, 100, Q)] + rng.normal(size=(Q, 32))
    _, t_brute, truth = exact(pts, qs, "brute")
    t0 = time.perf_counter()
    ivf = IVF(pts, nlist=316)  # about sqrt(N) cells
    build = 1000 * (time.perf_counter() - t0)
    sizes = np.array([len(c) for c in ivf.cells])
    print(
        f"   brute-force query {t_brute:.1f} ms; k-means index, 316 cells, built in {build:.0f} ms"
    )
    print("   nprobe   points scanned   recall@10   query ms   speed-up")
    for nprobe in (1, 2, 4, 8, 16):
        t, found = best_of(partial(ivf.search, qs, nprobe))
        recall = np.mean([len(set(found[i]) & set(truth[i])) / K for i in range(Q)])
        scanned = sizes[ivf.probe(qs, nprobe)].sum(axis=1).mean()
        print(
            f"   {nprobe:6}   {scanned:14,.0f}   {recall:9.3f}   {t:8.1f}   {t_brute / t:8.1f}"
        )
```

Output (run 4 of 4):

```text
1. Exact 10-NN search: 100,000 points, 1,000 queries, milliseconds, best of 3
   uniform points in [0, 1]^d
       d   brute query   k-d build   k-d query   ball build   ball query
       2        120.9        25.4         2.8         22.5          5.8
       4        135.9        39.8         7.2         29.1         25.1
       8        148.9        85.7        81.9         45.4        297.0
      16        282.6       161.2      1593.1         81.9       2468.1
      32        339.4       296.0      5695.5        200.4       5033.0
      64        351.7       786.6     25203.8        545.5      25032.7
   points on a random 4-dimensional plane inside 64 dimensions
      64        368.9       916.3       222.9        636.1        970.2

2. Approximate search with an inverted file: 100,000 points in 32-D, 100 clusters
   brute-force query 242.1 ms; k-means index, 316 cells, built in 3433 ms
   nprobe   points scanned   recall@10   query ms   speed-up
        1              367       0.544       24.3        9.9
        2              696       0.823       42.7        5.7
        4            1,275       0.990       83.7        2.9
        8            2,552       1.000      120.5        2.0
       16            5,174       1.000      301.6        0.8
```

**Reading it.** Ranges are over the four runs; ratios are taken within each run.

- **Trees win only in low dimension.** At d = 2 the k-d tree answers the 1,000 queries 43 to 61 times faster than brute force, and the ball tree 21 to 31 times faster. At d = 8 the k-d tree is still 1.7 to 1.8 times faster, while the ball tree is already 1.3 to 2.2 times slower. From d = 16 on both lose: 5.6 to 9.3 times (k-d) and 8.7 to 13.7 times (ball) slower at d = 16, and 64 to 81 times slower at d = 64. This is the concentration of distances from the Theory section at work: when all distances are nearly equal, the k-th neighbour is farther away than almost every cell boundary, nothing is pruned, and the tree adds its bookkeeping to what is in effect a full scan.
- **Brute force hardly notices the dimension.** Its time grows from 121–200 ms at d = 2 to 334–352 ms at d = 64, a factor of 1.7 to 2.9, while the arithmetic grows 32 times. scikit-learn computes ‖q − x‖² = ‖q‖² − 2 q·x + ‖x‖² for blocks of queries and points with one matrix product (BLAS `dgemm`), which runs close to the processor’s peak, so at small d most of the time goes into picking the 10 smallest of 100,000 numbers for each query, not into the distances. The Rust section above rebuilt brute force by hand and measured how much of this speed is the matrix product.
- **The dimension that matters is the data’s, not the table’s.** On the 4-dimensional plane inside 64 dimensions the k-d tree needs 124–223 ms: 113 to 187 times less than on uniform 64-dimensional points, and 1.7 to 2.7 times less than brute force. Real data with many columns usually lie near such a low-dimensional set, which is why trees stay useful for 3-D point clouds, maps and a dozen well-chosen features.
- **Indexes cost time to build.** The k-d tree takes 25–33 ms to build at d = 2 and 725–986 ms at d = 64. A tree that is rebuilt often, or queried rarely, has to earn back its build time.
- **The inverted file trades recall for speed.** It splits the points into 316 k-means cells (about √100,000), and a query scans only the points of its nprobe nearest cells. With nprobe = 4 a query scans 1,275 points on average, 1.3% of the data, finds 99.0% of the true 10 neighbours, and is 2.0 to 3.7 times faster than brute force; nprobe = 8 finds all of them at 1.6 to 2.0 times; nprobe = 16 is slower than brute force. Scanning 1.3% of the points should buy far more than a factor of 4: the rest is Python overhead, a loop over cells with many small matrix products, each too small to run at BLAS speed. FAISS (Johnson, Douze and Jégou, 2019) runs the same algorithm in C++ with batched kernels. The data here are 100 clusters, the easy case for an inverted file because a query’s neighbours sit in a few cells, so measure recall on your own data before fixing nprobe. The build took 3.4–4.0 s, about 15 brute-force batches.

The chart puts the first part of the table on a log scale. The k-d and ball trees cross brute force between d = 8 and d = 16.

![Up to 8 dimensions the k-d tree wins; at 64, brute force is over 60 times faster than either tree. runs/timings/run1.out to run4.out from timings.py · fastest of the four runs for each cell, each itself the best of 3 · uniform points, d = 2 to 64](images/4-up-to-8-dimensions-the-k.png)

*runs/timings/run1.out to run4.out from timings.py · fastest of the four runs for each cell, each itself the best of 3 · uniform points, d = 2 to 64*

**Sizing exact search.** At d = 64, one core answers 1,000 queries against 100,000 points in about 0.34 s, so 0.34 ms per query. The cost is linear in n, so 10 million points would take about 100 times as long, roughly 35 ms per query on one core, and the points alone would take 10⁷ × 64 × 8 bytes = 5.1 GB as float64 (half that as float32). That estimate, extrapolated rather than measured, is where approximate indexes start to pay; the Architecture section that follows sizes a 100-million-vector service.

### Naive Bayes at scale: counting

A fitted naive Bayes model is a table of classes × features numbers plus the class priors. The movie-review model of `text_nb.py` (39,659 words, 2 classes) is 2 × 39,659 × 8 bytes ≈ 635 KB as float64. A vocabulary of 10 million words with 1,000 classes would be 80 GB, which is where hashing words into a fixed number of buckets (Architecture) or sparse storage of the counts comes in. Four details decide whether such a model stays correct as it grows:

- **Store counts, derive log-probabilities.** Counts from shards, days or streams merge by addition; log-probabilities do not. Keep the count table as the record, and recompute log θ after every merge or when α changes.
- **Count in integers or float64, never float32.** float32 holds every integer up to 2²⁴ = 16,777,216 exactly; above that, adding 1 rounds back to the same number, so a frequent word’s count silently stops growing in a large corpus. float64 is exact up to 2⁵³ ≈ 9.0 × 10¹⁵. scikit-learn keeps `class_count_` and `feature_count_` in float64.
- **A prediction costs what the document contains.** With sparse input, the joint log-likelihood of a document is a sum over the words it contains, one multiply-add per distinct word and class, however large the vocabulary.
- **Probabilities need the log-sum-exp.** The first review in `text_nb.py` has joint log-likelihoods of −4617.4 and −4666.8. exp() of either is 0 in float64, so a normalization that does not subtract the maximum first divides 0 by 0. The Rust section shows a released library doing exactly that.

## [L5] Architecture and trade-offs

The choice between an instance-based, a generative and a discriminative model is usually made for system reasons as much as for accuracy: how the model is updated, what it costs to serve, what it must forget, and what its probabilities are used for.

### Three ways to hold what was learned

|  | k-NN | Naive Bayes | Logistic regression |
| --- | --- | --- | --- |
| What is stored | Every training example | A few counts or moments per class and feature | One weight per feature and class |
| Training | None (build an index) | One pass, counting | Iterative optimization |
| Prediction cost | A search over n points | O(d × classes) | O(d × classes) |
| Adding data | Insert into the index | Add to the counts | Retrain or keep training |
| Forgetting one example | Delete it | Subtract its counts | Retrain |
| New class | Add labelled examples | Add a row of counts | Retrain |
| Probabilities | Coarse (multiples of 1/k) | Overconfident | Usually well calibrated |
| Explanation | “These are the most similar cases” | Per-feature log-likelihood ratios | Weights |
| Breaks when | Distances stop meaning anything | Features are strongly dependent | The classes are not linearly separable in the features |

Two rows deserve attention. Both k-NN and naive Bayes can **forget exactly and cheaply**: deleting a row from an index or subtracting one document’s word counts leaves the model exactly as if that example had never been seen. For a discriminative model, exact removal means retraining (3.9 Data responsibility and 10.12 on GDPR discuss why this matters). And both can **absorb a new class without retraining** the others, which is why nearest-neighbour search over embeddings is the usual design for face recognition, product matching and other problems where classes appear daily.

### Naive Bayes in a data system

Naive Bayes’ sufficient statistics are counts, and counts add. Shards of a data set can be counted independently and the counts summed, which makes training a single map-reduce or a single `GROUP BY` in a warehouse (10.9). Streaming updates are the same operation applied continuously (`partial_fit` in scikit-learn). Two production details follow from the derivations:

- **Prior shift.** If spam is 5% of mail in training but 30% this week, only log π\_c changes: the per-word estimates are untouched, and the classifier can be re-weighted without retraining.
- **Unbounded vocabularies.** New words keep arriving. Hashing words into a fixed number of buckets keeps memory constant; collisions add a little noise that naive Bayes tolerates well, because no single word decides.

### Designing a nearest-neighbour service

When the “training set” is millions of documents, products or faces represented by vectors, k-NN becomes a service. Its parts:

1. **The representation.** A feature pipeline or an embedding model (14.4, 17.3) that must be applied identically at indexing time and at query time; versioning it is part of the index.
2. **The index.** Brute force while it is fast enough (it is exact, simple and, with matrix products, surprisingly fast; see the scale layer), a tree for low intrinsic dimension, and an approximate index (inverted file, graph, product quantization) beyond that.
3. **The store.** Vectors, identifiers, labels and the metadata used for filtering (language, permissions, date).
4. **The query path.** Embed, filter, search, then vote, rerank or return. Filtering before or after the search changes both results and latency.
5. **The update path.** Inserts and deletes go to a small fresh segment that is searched exactly; segments are merged and indexes rebuilt in the background.
6. **Monitoring.** Recall@k against exact search on a sample of live queries, latency percentiles, index freshness, and drift in the distribution of distances, which also reveals hubs.

**Memory is the first constraint.** 100 million vectors of 768 float32 numbers take 100 × 10⁶ × 768 × 4 bytes ≈ 307 GB before any index structure. Product quantization (Jégou, Douze and Schmid, 2011) compresses each vector to a code of a few dozen bytes, at 64 bytes per vector about 6.4 GB, at the cost of approximate distances that are usually refined by re-ranking a shortlist with the full vectors.

### Choosing

| Situation | Start with | Because |
| --- | --- | --- |
| Short texts, few labels, need a model today | Multinomial naive Bayes | Trains in seconds, works with little data, strong baseline |
| Same, and probabilities drive decisions | Naive Bayes, then logistic regression; calibrate | Naive Bayes ranks well, logistic regression gives usable probabilities |
| Thousands of examples, numeric features | Logistic regression or trees (12.8, 12.9) | Lower asymptotic error; naive Bayes’ head start is gone |
| A good embedding exists, classes change often | k-NN over an index | New classes and corrections are inserts, not retraining |
| Users need “why” in terms of past cases | k-NN | The neighbours are the explanation |
| Raw high-dimensional features, many irrelevant | Neither raw: select features, learn a metric or an embedding | Distances are dominated by noise |
| Exact deletion is a legal requirement | k-NN or naive Bayes | Removal is exact and cheap |

### When the theory matters in production

The Cover–Hart bound promises little in practice, because it is about infinite data. What carries over is its message: a nearest-neighbour system is only as good as its notion of similarity. When a k-NN service degrades, the cause is rarely the vote; it is the representation, a shift in the data that moved the queries away from the stored points, or an index whose recall has quietly dropped. Measure those three first.

## [L6] Frontier

Nearest neighbours have become more important, not less, in the era of large models: they are how models reach knowledge they were not trained on. Naive Bayes survives mostly as an idea, the generative classifier, which is being tested again with modern generative models.

### Memory as nearest neighbours

Khandelwal and co-authors (2020) interpolated a trained language model with a k-NN model over a datastore of its own training contexts: the next-token distribution is mixed with the distribution of tokens that followed the nearest stored contexts. On Wikitext-103 this kNN-LM reached a perplexity of 15.79, 2.9 points better than the model alone, with no further training, and it helped most on rare patterns such as factual knowledge. RETRO (Borgeaud and co-authors, 2022) retrieves chunks from a 2-trillion-token database and attends to them; it matched GPT-3 and Jurassic-1 on the Pile with 25 times fewer parameters. Retrieval-augmented generation (Lewis and co-authors, 2020), now the standard way to ground a language model in documents (17.4), is a k-NN search followed by reading. In all three, the learned representation decides what “near” means, and the k-NN step adds memory that can be updated without retraining.

### Search at billion scale

Exact search does not scale to billions of vectors, so the field moved to approximate indexes measured by recall at a given speed. Inverted files with product quantization (Jégou, Douze and Schmid, 2011), implemented on GPUs in FAISS (Johnson, Douze and Jégou, 2019), graph indexes such as HNSW (Malkov and Yashunin, 2020), and SSD-resident graphs such as DiskANN (Subramanya and co-authors, 2019), which serves a billion-point data set from one machine with 64 GB of RAM, are the main families. ANN-Benchmarks (Aumüller, Bernhardsson and Faithfull, 2020) compares them on common data sets under one protocol. Open problems include filtered search (nearest neighbours among only the documents a user may see), frequent updates, and search over multiple vectors per document.

### Hubness in learned spaces

The hubs of the in-practice layer are not an artefact of tf-idf. Radovanović, Nanopoulos and Ivanović (2010) showed that they arise in high-dimensional data generally, from points near the data mean. Embedding spaces have them too: in cross-lingual word translation by nearest neighbour, a few target words are the nearest neighbour of many source words, and Conneau and co-authors (2018) introduced cross-domain similarity local scaling (CSLS), which penalizes points that are close to everything, to correct it. In retrieval systems, hubs are documents that are returned for many unrelated queries.

### Learning the distance

If distance is the model, the distance should be learned. Large-margin nearest neighbour (Weinberger and Saul, 2009) learns a Mahalanobis metric so that each point’s k nearest neighbours share its label and other classes are pushed beyond a margin. Contrastive and metric learning with deep networks (14.4) does the same with a non-linear map, and the k-NN accuracy on frozen features has become a standard way to evaluate a learned representation without training a classifier on top.

### Generative classifiers, again

Zheng and co-authors (2023) revisited Ng and Jordan for features from large pretrained models: under their assumptions, multiclass naive Bayes needs O(log n) samples to approach its asymptotic error, logistic regression O(n), and in their experiments naive Bayes on frozen deep features converged faster and did well in few-shot settings. At the other extreme, Li and co-authors (2023) used a text-to-image diffusion model as a generative classifier: score how well each class prompt explains the image and pick the best, Bayes’ rule with a learned p(x | y). It works zero-shot, though a gap to discriminative models remains, and it shows better compositional reasoning than the contrastive models it was compared with.

### Open questions

- When does a retrieval datastore beat more parameters, and how should the two be traded at a fixed compute budget?
- How can approximate search give guarantees about what it misses, for example for safety filters that must find every near-duplicate?
- Can hubness be removed from embedding models during training rather than corrected at search time?
- Do generative classifiers built on large generative models keep the small-sample advantage that Ng and Jordan proved for naive Bayes?

## Summary

k-nearest neighbours classifies a point by the labels of the stored points closest to it; naive Bayes classifies it by which class’s simple, feature-by-feature model explains it best. The first is instance-based and makes almost no assumptions, so everything depends on the distance; the second is generative and makes a strong assumption, so everything depends on how wrong that assumption is. Both are fast to build, easy to update and easy to explain, and both are beaten by discriminative models once data is plentiful, but they remain the right first models for small labelled sets, for text, and for any problem where the right answer is “find the most similar thing”.

### Key results

- k-NN needs features on comparable scales: on the wine data, 5-NN went from 0.6633 accuracy on raw features to 0.9608 standardized.
- k trades variance for bias. On a problem with Bayes error 0.1623, k = 1 gave 0.2344, k = 7 gave 0.1844, and k near n gave 0.5; five-fold cross-validation chose k between 1 and 9.
- With unlimited data the 1-NN error is E\[2η(1 − η)\], at most 2R\*(1 − R\*) (Cover and Hart); in one dimension it settled at 0.2250 against a limit of 0.2248. If k → ∞ and k/n → 0, k-NN reaches the Bayes error for every distribution (Stone); k = √n reached 0.1596 against 0.1587.
- In high dimensions distances concentrate and irrelevant features add noise to every distance: 128 noise features raised the 15-NN error from 0.1738 to 0.3530.
- Naive Bayes is maximum likelihood plus counting; Laplace smoothing is the posterior mean under a Dirichlet prior, and without it one unseen word sets a class probability to zero.
- Naive Bayes with Bernoulli, multinomial or shared-variance Gaussian features is linear, like logistic regression; the two are a generative–discriminative pair.
- When the independence assumption holds, naive Bayes learns faster and reaches the same error as logistic regression; when it fails, it stops at a worse error (0.344 against 0.264 in the simulation).
- Naive Bayes probabilities are overconfident: 93% of breast-cancer probabilities were below 0.001 or above 0.999 at 93.8% accuracy; sigmoid calibration cut the log loss from 0.6289 to 0.1583.
- On movie reviews, multinomial naive Bayes reached 82% with no tuning; k-NN on tf-idf vectors was near chance because a few long reviews were everyone’s neighbours.
- Products of many probabilities underflow; every implementation must work in logs and normalize with log-sum-exp.

### Formula sheet

```math
\begin{aligned}
&\text{k-NN estimate:} && \hat p(c \mid x) = \tfrac{1}{k}\textstyle\sum_{i \in N_k(x)} \mathbb{1}[y_i = c] \\
&\text{Naive Bayes rule:} && \hat y = \arg\max_c \big[\log \pi_c + \textstyle\sum_j \log p(x_j \mid c)\big] \\
&\text{Multinomial estimate:} && \hat\theta_{cj} = (N_{cj} + \alpha)/(N_c + \alpha d) \\
&\text{Bernoulli estimate:} && \hat\theta_{cj} = (n_{cj} + \alpha)/(n_c + 2\alpha) \\
&\text{Log-sum-exp:} && \log \textstyle\sum_c e^{a_c} = m + \log \sum_c e^{a_c - m},\ m = \max_c a_c \\
&\text{Shared-variance weights:} && w_j = (\mu_{1j} - \mu_{0j})/\sigma_j^2 \\
&\text{Cover–Hart (2 classes):} && R^* \le R_{1\text{-NN}} = \mathbb{E}[2\eta(1-\eta)] \le 2R^*(1-R^*) \\
&\text{Vote variance:} && \mathop{\mathrm{Var}}\hat\eta(x) \approx \eta(x)(1-\eta(x))/k \\
&\text{Neighbourhood radius:} && r_k(x) \approx \big(k/(n f(x) v_d)\big)^{1/d}
\end{aligned}
```

### Glossary

| Term | Meaning |
| --- | --- |
| k-nearest neighbours | Classify by a vote of the k closest training points |
| Instance-based (lazy) learning | Keep the data and do the work at prediction time |
| Distance weighting | Votes weighted by 1/distance |
| Bayes classifier, Bayes error | The best possible rule and its error |
| Naive Bayes assumption | Features independent given the class |
| Event model | The distribution assumed for each feature: Gaussian, Bernoulli, multinomial |
| Laplace (additive) smoothing | Adding α pseudo-counts to every count |
| Log-sum-exp | Normalizing log-probabilities without overflow or underflow |
| Generative classifier | Models p(x \| y) and p(y), classifies by Bayes’ rule |
| Discriminative classifier | Models p(y \| x) or the boundary directly |
| Generative–discriminative pair | Two models with the same decision boundaries, fitted differently |
| Universal consistency | Reaching the Bayes error for every distribution |
| Curse of dimensionality | Neighbourhoods grow, distances concentrate, data thins out as d grows |
| Hub | A point that is among the nearest neighbours of very many others |
| k-d tree, ball tree | Space-partitioning indexes for exact neighbour search |
| Approximate nearest neighbours | Search that trades recall for speed (inverted files, graphs, quantization) |
| Recall@k | Fraction of the true k nearest neighbours that a search returns |

### Cheat sheet

| Task | Do this |
| --- | --- |
| k-NN on numeric features | `make_pipeline(StandardScaler(), KNeighborsClassifier())`, tune `n_neighbors`, `weights`, `p` by CV |
| Two classes | Odd k |
| Text, little data | `make_pipeline(CountVectorizer(binary=True), MultinomialNB())`, tune `alpha` |
| Probabilities from naive Bayes | `CalibratedClassifierCV(..., method="sigmoid")` |
| Real-valued features, naive Bayes | `GaussianNB()`; standardize first if scales differ by orders of magnitude |
| Many queries, low dimension | `algorithm="kd_tree"` |
| Many queries, high dimension | Brute force with matrix products, or an approximate index; measure recall |
| Class balance changed | Adjust the priors of naive Bayes; re-weight or recalibrate others |

## Exercises

Eighteen exercises, three per level. The numbers in the answer sketches come from `exercises_check.py` in the [code bundle](code/).

**L1: concepts**

1. A support team wants a classifier that routes tickets from the first day, with 50 labelled tickets, and that improves as agents correct it. Which of k-NN and naive Bayes would you start with, and what would you watch as the data grows?
2. Why does 1-NN have zero training error, and why is that not a reason to use it?
3. A k-NN model predicts loan default from income in euros and age in years. What goes wrong, and what is the fix?

**L2: computing**

4. On the six fruits of the worked example, find the 5-NN vote for the new fruit on raw and on standardized features.
5. With the five training messages and α = 1, classify “win lunch”. Give both joint probabilities as fractions.
6. A word appears in 30% of spam and 5% of ham. In Bernoulli naive Bayes, how much does it add to the log-odds of spam when present, and when absent? What is its weight wⱼ?

**L3: deriving**

7. Derive the maximum-likelihood variance of a Gaussian naive Bayes feature, and explain what goes wrong when a feature is constant within a class.
8. Show that multinomial naive Bayes is linear in the word counts, and write wⱼ and w₀ for two classes.
9. If the k neighbours of x were all at x, the vote fraction would have variance η(1 − η)/k. How many neighbours give a standard error of 0.05 when η = 0.3?

**L4: proving**

10. Compute the asymptotic 1-NN error and the Cover–Hart bound when (a) η(x) = 0.2 everywhere, and (b) η(x) is 0.1 or 0.4 with probability ½ each. When is the bound tight?
11. For X and Q uniform on \[0, 1\]ᵈ with independent coordinates, find the mean and variance of one coordinate’s contribution to ‖X − Q‖² and show that the relative spread of the squared distance falls like 1/√d.
12. In section 3b of `gen_vs_disc.py`, compute the error that naive Bayes converges to, using its population weights, and compare with the simulated 0.3436.

**L5: designing**

13. Design a product-matching service over 50 million products with 512-dimensional embeddings. How much memory do the raw float32 vectors need, and how much with 64-byte product-quantization codes? How would you monitor it?
14. A naive Bayes spam filter was trained when half the mail was spam; now 10% is. What changes in the model, and by how much does the decision threshold on the log-odds move?
15. A user asks to be removed from a model’s training data. Describe what removal takes for a k-NN model, a naive Bayes model and a logistic regression, and what must be checked afterwards.

**L6: researching**

16. Reproduce the idea of the kNN-LM at small scale: interpolate a small language model with a nearest-neighbour model over its own training contexts, and measure perplexity against the interpolation weight.
17. Measure hubness (the skewness of N\_k) in the embeddings of a sentence-embedding model of your choice, then apply CSLS. Does k-NN classification accuracy improve?
18. Following Zheng and co-authors (2023), compare naive Bayes and logistic regression on frozen features of a pretrained image model as the number of labelled examples grows. Where do the curves cross?

### Answer sketches

**1.** Naive Bayes: it works from a few dozen examples, trains in milliseconds and absorbs corrections by adding counts. Watch its calibration if probabilities are used, and compare with logistic regression once there are a few thousand tickets. k-NN on raw word vectors would suffer from hubs.

**2.** Each training point is its own nearest neighbour, so it is always labelled correctly; the test error reflects every noisy label in the neighbourhood (0.2344 at k = 1 against 0.1844 at k = 7 in `knn.py`).

**3.** Income varies by tens of thousands, age by tens, so income alone decides the distance. Standardize inside a pipeline.

**4.** Raw: apple, pear, pear, apple, pear: pear wins three to two. Standardized: apple, apple, pear, apple, pear: apple wins three to two.

**5.** Spam: 2/5 · 2/15 · 1/15 = 4/1125 = 0.00356; ham: 3/5 · 1/16 · 3/16 = 9/1280 = 0.00703; P(spam) = 0.3358, so ham.

**6.** Present: ln(0.3/0.05) = 1.7918. Absent: ln(0.7/0.95) = −0.3054. wⱼ = ln(0.3/0.05) − ln(0.7/0.95) = 2.0971; the absent value goes into w₀.

**9.** k ≥ 0.3 · 0.7 / 0.05² = 84.

**10.** (a) R\* = 0.2, R₁ = 2 · 0.2 · 0.8 = 0.32 = the bound. (b) R\* = 0.25, R₁ = ½(0.18) + ½(0.48) = 0.33, below the bound of 0.375. The bound is tight exactly when the local Bayes error is constant.

**11.** Z = (Xⱼ − Qⱼ)² has E Z = 1/6 and E Z² = 1/15, so Var Z = 7/180. Summing d independent terms, the relative standard deviation of ‖X − Q‖² is √(7/180) · 6 / √d = 1.1832/√d: 0.374 at d = 10, 0.118 at d = 100, 0.037 at d = 1,000.

**12.** Naive Bayes gives each feature the weight (mean difference)/(variance), so each of the 16 copies gets almost the full weight of its original. For a linear rule w on two Gaussian classes with covariance Σ and mean difference Δ, the error is Φ(−wᵀΔ / (2√(wᵀΣw))). This gives 0.3447 for naive Bayes, against 0.3436 simulated, and 0.2635 for the best linear rule, the Bayes error.

**13.** 50 × 10⁶ × 512 × 4 bytes = 102.4 GB raw; 64 bytes each = 3.2 GB. Use an inverted file or graph index with quantized vectors and exact re-ranking of a shortlist; monitor recall@k on sampled queries against exact search, latency percentiles and freshness.

**14.** Only the prior term changes: log(0.1/0.9) − log(0.5/0.5) = −2.1972 is added to the log-odds of spam, which is the same as raising the threshold by 2.1972.

### Unsolved exercises

Exercises 7, 8 and 15 to 18 have no sketch: 7 and 8 follow derivations 1 and 3, 15 follows the architecture layer, and 16 to 18 are open.

## Interview questions

Typical questions by level, with the points a strong answer makes.

### L2: junior

**How does k-NN classify a new point, and what does k do?** It finds the k nearest training points under a chosen distance and takes a (possibly distance-weighted) vote. Small k follows the data closely and has high variance; large k smooths and has high bias; k is chosen by cross-validation, odd for two classes.

**Why must features be scaled for k-NN but not for naive Bayes?** k-NN adds squared differences across features, so the feature with the largest range dominates. Gaussian naive Bayes divides each feature by its own class variance, so units cancel (apart from scikit-learn’s small `var_smoothing` term).

**What is the “naive” assumption, and what is smoothing for?** Features are independent given the class, so the class-conditional probability is a product of one-feature probabilities. Smoothing adds pseudo-counts so that a feature value never seen with a class does not make its probability zero.

### L3: mid-level

**Naive Bayes reports 0.9999 for most predictions but is right 93% of the time. What is going on and what do you do?** Correlated features are counted as independent evidence, which pushes log-odds to extremes. The ranking may still be good; calibrate on held-out data (Platt scaling or isotonic regression) before using the probabilities, or switch to logistic regression.

**Show that naive Bayes is a linear classifier.** For Bernoulli or multinomial features, or Gaussian features with shared variances, the log-odds is w₀ + Σ wⱼ xⱼ with wⱼ a log-likelihood ratio. It has the same form as logistic regression; only the way the weights are fitted differs.

**Your k-NN model is accurate offline and slow in production. What are your options?** Reduce dimension (feature selection, PCA, a learned embedding), use a tree index if the intrinsic dimension is low, batch queries so that brute force becomes a matrix product, or move to an approximate index and monitor recall.

**Why does Bernoulli naive Bayes do worse than multinomial on long documents with a large vocabulary?** It scores every vocabulary word that is absent, and with tens of thousands of words those terms swamp the evidence from the few hundred words present. The multinomial model scores only what occurs.

### L4: senior

**State the Cover–Hart result and what it does and does not promise.** With infinite data the 1-NN error lies between R\* and 2R\*(1 − R\*) for two classes. It says nothing about finite samples or rates, and it assumes a fixed, meaningful distance.

**When is a generative classifier better than a discriminative one?** With few examples, when its assumptions are roughly right: Ng and Jordan show naive Bayes approaches its asymptotic error after O(log n) examples against O(n) for logistic regression. With many examples the discriminative model’s asymptotic error is at least as low, and strictly lower when the generative assumptions fail.

**Explain the curse of dimensionality for nearest neighbours in three sentences.** To capture a fixed fraction of the data, a neighbourhood must span almost the whole range of every coordinate. Distances to the nearest and farthest points become nearly equal, so “nearest” carries little information. Rates of convergence slow to n^(−2/(2+d)), unless the data has low intrinsic dimension.

**What is hubness and how would you detect it?** In high dimensions a few points are among the nearest neighbours of very many others. Count N\_k, the number of lists each point appears in, and look at its skewness and maximum; in retrieval, look for documents returned for unrelated queries. Remedies include similarity rescaling such as CSLS.

### L5: staff and principal

**Design a semantic search over 100 million documents with daily updates and deletions.** Fix the embedding model and version it with the index. Choose an approximate index sized to memory, with quantized vectors and exact re-ranking. Route inserts and deletes to a small exact segment and merge in the background. Measure recall@k against exact search on sampled queries, latency percentiles and freshness.

**A regulator requires that you remove a person’s data from deployed models on request. Which models make that cheap?** k-NN (delete the stored row) and naive Bayes (subtract the counts) allow exact removal at once. Discriminative models need retraining or approximate unlearning, so plan retraining cadence and verification.

**When would you still ship naive Bayes in 2026?** As a baseline that trains in seconds; for text with few labels; when the model must be updated by adding counts in a stream or across shards; when its per-word evidence is the explanation users need; and as a fallback that cannot silently fail at serving time.

## Further reading

One recommendation per need; the first two are the classic papers, the rest go further in one direction.

| Source | Why read it | Level |
| --- | --- | --- |
| Cover and Hart, “Nearest neighbor pattern classification”, IEEE Transactions on Information Theory 13(1):21–27, 1967 | The original bound, in seven pages | L4 |
| Ng and Jordan, “On discriminative vs. generative classifiers: a comparison of logistic regression and naive Bayes”, NIPS 14, 2002, pp. 841–848 | The two-regime result and the learning curves that show it | L4 |
| Hastie, Tibshirani and Friedman, *The Elements of Statistical Learning*, 2nd ed., Springer, 2009, chapter 13 and section 6.6.3 (free at web.stanford.edu/\~hastie/ElemStatLearn) | Nearest neighbours, adaptive metrics and the curse of dimensionality; naive Bayes as a density method | L3 |
| Manning, Raghavan and Schütze, *Introduction to Information Retrieval*, Cambridge University Press, 2008, chapters 13 and 14 (free at nlp.stanford.edu/IR-book) | Naive Bayes and k-NN for text, with the event models and feature selection | L2 |
| Devroye, Györfi and Lugosi, *A Probabilistic Theory of Pattern Recognition*, Springer, 1996 | Consistency of nearest-neighbour rules, Stone’s theorem and the absence of universal rates, with full proofs | L4 |
| Domingos and Pazzani, “On the optimality of the simple Bayesian classifier under zero-one loss”, Machine Learning 29:103–130, 1997 | Why naive Bayes classifies well with dependent features | L4 |
| Radovanović, Nanopoulos and Ivanović, “Hubs in space”, JMLR 11:2487–2531, 2010 | Hubness: what it is, why it happens, what it does to k-NN | L5 |
| Malkov and Yashunin, “Efficient and robust approximate nearest neighbor search using hierarchical navigable small world graphs”, IEEE TPAMI 42(4):824–836, 2020 | The graph index behind most vector databases | L5 |
| scikit-learn user guide, sections 1.6 Nearest Neighbors and 1.9 Naive Bayes (scikit-learn.org) | The parameters, algorithms and their defaults | L2 |

Also cited in this chapter: Fix and Hodges (1951; reprinted in International Statistical Review 57(3):238–247, 1989), the first nearest-neighbour rule; Stone (1977), Annals of Statistics 5(4):595–620; Bentley (1975), Communications of the ACM 18(9):509–517, the k-d tree; Friedman, Bentley and Finkel (1977), ACM TOMS 3(3):209–226; Beyer, Goldstein, Ramakrishnan and Shaft (1999), ICDT, LNCS 1540:217–235; Györfi, Kohler, Krzyżak and Walk (2002), *A Distribution-Free Theory of Nonparametric Regression*; Chaudhuri and Dasgupta (2014), NeurIPS; McCallum and Nigam (1998), AAAI-98 Workshop on Learning for Text Categorization; Rennie, Shih, Teevan and Karger (2003), ICML, pp. 616–623; Hand and Yu (2001), International Statistical Review 69(3):385–398; Niculescu-Mizil and Caruana (2005), ICML; Pang and Lee (2004), ACL; Weinberger and Saul (2009), JMLR 10:207–244; Jégou, Douze and Schmid (2011), IEEE TPAMI 33(1):117–128; Johnson, Douze and Jégou (2019), IEEE Transactions on Big Data 7(3):535–547; Subramanya and co-authors (2019), NeurIPS; Aumüller, Bernhardsson and Faithfull (2020), Information Systems; Khandelwal and co-authors (2020), ICLR; Lewis and co-authors (2020), NeurIPS; Borgeaud and co-authors (2022), ICML, PMLR 162:2206–2240; Conneau and co-authors (2018), ICLR; Zheng and co-authors (2023), ICML, PMLR 202:42420–42477; Li and co-authors (2023), ICCV, pp. 2206–2217.

**Companion code.** Every listing in this chapter is in the [code bundle](code/): the `python/` folder and two Rust crates, `knnnb-rs`, dependency-free, and `knnnb-ext`, which checks linfa against it and writes brute force as a matrix product. The README gives the run order, versions and machine.

---

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.5 Statistical learning theory](../05-statistical-learning-theory/README.md) · [12.7 SVMs and kernel methods →](../07-svms-and-kernel-methods/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
