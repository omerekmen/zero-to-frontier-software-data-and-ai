# 12.10 Clustering

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.9 Ensembles](../09-ensembles/README.md) · [12.11 Dimensionality reduction →](../11-dimensionality-reduction/README.md) · [Code](code/)

Clustering sorts data into groups without being told what the groups are. This chapter builds the classic methods from scratch, k-means, Gaussian mixtures with EM, hierarchical clustering, DBSCAN and its successor HDBSCAN. It shows what each of them means by a group, how to choose the number of groups, and how to tell a group that is in the data from one that the method made up.

## Level map

Read up to your level, then skim the next one. Each layer assumes the ones before it.

| Level | Read | You will be able to |
| --- | --- | --- |
| L1 | The big idea | Explain what clustering can and cannot tell you, what four families of methods mean by a group, and why the answer depends on the question |
| L2 | Formal setup, worked example, Python | Run k-means, a round of EM, four linkages and DBSCAN by hand on seven points, compare two clusterings with the adjusted Rand index, and implement every method so that it matches scikit-learn or SciPy |
| L3 | Derivations, in practice, Rust | Derive Lloyd’s algorithm, EM for Gaussian mixtures and the cost of a Ward merge; scale features, choose the number of clusters, check stability and keep segment numbers fixed between refits; build fast k-means, DBSCAN and linkage in Rust |
| L4 | Theory and proofs, at scale | Explain the guarantee of k-means++, the speed of EM, why no method has every property one would like, when groups become impossible to find, and why a test between clusters misleads; estimate time and memory from a thousand to a million points |
| L5 | Architecture and trade-offs | Choose a method and a library, design how segments are assigned, refitted and monitored, and say when not to cluster |
| L6 | Frontier | Discuss k-means inside vector indexes, clustering with language models, inference after clustering, and what no fast algorithm is known to recover |

**Prerequisites**

| Chapter | Used in | From level |
| --- | --- | --- |
| [1.2 Vectors and matrices](../../part-01-mathematical-foundations/02-vectors-and-matrices.md) | Points, distances and means | L1 |
| [1.7 Probability](../../part-01-mathematical-foundations/07-probability.md) | The normal distribution, Bayes’ rule | L2 |
| [1.8 Statistics and inference](../../part-01-mathematical-foundations/08-statistics-and-inference.md) | Maximum likelihood, the t-test and p-values | L2 |
| [1.3 Linear algebra in depth](../../part-01-mathematical-foundations/03-linear-algebra-in-depth.md) | Cholesky factors, principal axes | L3 |
| [1.10 Information theory](../../part-01-mathematical-foundations/10-information-theory.md) | Relative entropy, for EM | L3 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |
| [3.5 Feature engineering](../../part-03-data/05-feature-engineering.md) | Scaling and logarithms | L3 |
| [12.6 k-NN and naive Bayes](../06-k-nn-and-naive-bayes/README.md) | k-d trees; naive Bayes as a mixture with known labels | L3 |
| [1.11 High-dimensional geometry](../../part-01-mathematical-foundations/11-high-dimensional-geometry.md) | Distances that all look alike | L4 |
| [12.5 Statistical learning theory](../05-statistical-learning-theory/README.md) | Consistency | L4 |

## [L1] The big idea

Empty a jar of buttons on a table and sort them into groups. By colour? By size? By the number of holes? Each answer is sensible, and nothing in the jar says which one is right. **Clustering** is this kind of sorting done by an algorithm: it puts similar things together without being shown a single correct answer. The earlier chapters of this part all had labels to learn from; here there are none.

**Four ideas of a group.** Methods differ in what they call a group, and that matters more than how they compute it.

- **Close to a common centre.** **k-means** places k centres and gives every point to the nearest one. Its groups are round and of similar size, whether or not the real ones are.
- **From the same source.** A **Gaussian mixture** assumes that each group is a cloud with its own size, shape and share of the points. It can say that a point belongs 84% to one group and 16% to another.
- **Joined by small steps.** **Hierarchical clustering** starts with every point on its own and keeps merging the two closest groups until one is left. The result is a tree, which can be cut into any number of groups.
- **Crowded, with emptiness around it.** **DBSCAN** and its successor **HDBSCAN** look for dense regions of any shape and call the points in between noise. They find the number of groups themselves.

![Each method finds the groups that match its own idea of a group. shapes.csv from shapes.py · 120 points in each data set · the first three methods are told the number of groups, HDBSCAN is not](images/1-each-method-finds-the-groups-that.png)

*shapes.csv from shapes.py · 120 points in each data set · the first three methods are told the number of groups, HDBSCAN is not*

No method wins every row of the chart. k-means cuts into the large group to give its neighbours a fair share, and it cuts through both moons, because a moon has no centre. The Gaussian mixture handles clouds of any size and direction, and fails on the moons. HDBSCAN follows the moons, and calls the thin edges of the stretched groups noise.

**There may be no single right number of groups.** This chapter measures 333 penguins: the length and depth of the bill, the length of the flipper and the weight. They belong to three species, and males are larger than females. Standard ways to choose the number of groups answer 2, 3 or 5 for the same birds, and six clusters fit “species and sex” best. Each number is an answer to a different question.

**Two things to do every time.** First, put the features on a common scale. With the weight in grams, k-means looks at almost nothing else: its three clusters match the species with a score of 0.32, where 1 is a perfect match and 0 is chance, and with 0.80 after scaling. Second, repeat the clustering on another sample and see whether the groups come back. Groups that change with the sample describe the sample.

**What clustering cannot do.** It cannot tell you that there are groups. Ask for three clusters in shapeless noise and you get three, neatly separated. In this chapter’s experiment, a standard test then declared the groups different in all 1,000 data sets of pure noise, because the groups had been drawn to be different. A clustering is a description of the data. It becomes a finding only when something that the algorithm did not see agrees with it.

**Where it is used.** To divide customers or products into segments that people can plan for; to explore a new data set; to group documents, images or cells by their embeddings; to shrink data, by replacing each point with its centre, which is how many vector databases find neighbours quickly; and to pick out the points that belong nowhere (12.15).

## [L2] Formal setup

**The data** are n points x₁, …, x\_n ∈ ℝᵖ and nothing else. A **hard clustering** gives each point one of the labels 1, …, k; some methods also use a label for noise. A **soft clustering** gives each point a share r\_{ij} ≥ 0 in every cluster j, with Σ\_j r\_{ij} = 1.

**k-means** looks for the partition C₁, …, C\_k with the lowest sum of squared distances to the cluster means:

```math
J(C_1, \dots, C_k) = \sum_{j=1}^{k} \sum_{i \in C_j} \lVert x_i - \mu_j \rVert^2, \qquad \mu_j = \frac{1}{|C_j|} \sum_{i \in C_j} x_i
```

**Lloyd’s algorithm** (1982) alternates two steps until no label changes: give every point to its nearest centre, then move every centre to the mean of its points. It stops at a **local optimum**, which depends on the start. **k-means++** (Arthur and Vassilvitskii, 2007) spreads the starting centres out: the first is a random point, and each further one is a point drawn with probability proportional to D(x)², its squared distance to the nearest centre so far.

**A Gaussian mixture** models the density of the data as a weighted sum of k normal distributions:

```math
f(x) = \sum_{j=1}^{k} \pi_j \, \mathcal{N}(x \mid \mu_j, \Sigma_j), \qquad \pi_j \ge 0, \quad \sum_j \pi_j = 1
```

Each point has a hidden label z\_i, drawn with the weights π. The **EM algorithm** (Dempster, Laird and Rubin, 1977) climbs the log-likelihood ℓ = Σ\_i log f(x\_i) by alternating two steps. The **E step** computes the shares, or **responsibilities**, by Bayes’ rule; the **M step** re-estimates the parameters with those shares as weights:

```math
\text{E:} \quad r_{ij} = \frac{\pi_j \, \mathcal{N}(x_i \mid \mu_j, \Sigma_j)}{\sum_l \pi_l \, \mathcal{N}(x_i \mid \mu_l, \Sigma_l)}
```

```math
\text{M:} \quad n_j = \sum_i r_{ij}, \quad \pi_j = \frac{n_j}{n}, \quad \mu_j = \frac{1}{n_j} \sum_i r_{ij} x_i, \quad \Sigma_j = \frac{1}{n_j} \sum_i r_{ij} (x_i - \mu_j)(x_i - \mu_j)^\top
```

A mixture is a probability model, so models can be compared by the **Bayesian information criterion**, BIC = q ln n − 2ℓ, where q = (k − 1) + kp + kp(p + 1)/2 counts the free parameters with full covariances. Lower is better. (Some texts and R’s mclust use the opposite sign.)

**Agglomerative clustering** starts with n clusters of one point and merges the two closest n − 1 times. The **linkage** says how far apart two clusters A and B are:

| Linkage | Distance between A and B | Tends to give |
| --- | --- | --- |
| Single | The smallest distance between a point of A and a point of B | Long chains; single stray points as clusters |
| Complete | The largest such distance | Compact clusters of similar width |
| Average | The mean of all such distances | A compromise |
| Ward (1963) | √(2\|A\|\|B\| / (\|A\| + \|B\|)) · ‖μ\_A − μ\_B‖ | Clusters like those of k-means |

The merges form a tree, the **dendrogram**, in which each merge is drawn at the height of its distance. Cutting the tree at some height, or before its last k − 1 merges, gives a clustering.

**DBSCAN** (Ester, Kriegel, Sander and Xu, 1996) has two parameters, a radius eps and a number minPts. A point is a **core point** if at least minPts points, itself included, lie within eps of it. Core points within eps of each other belong to the same cluster. A point that is not core but lies within eps of a core point is a **border point** and joins that cluster; if several clusters reach it, the first one gets it. All other points are **noise**.

**HDBSCAN** (Campello, Moulavi and Sander, 2013) removes the radius. Let core(x) be the distance from x to its m-th nearest point, itself included, and push sparse points away from everything:

```math
d_{\mathrm{reach}}(a, b) = \max\{\mathrm{core}(a), \, \mathrm{core}(b), \, d(a, b)\}
```

Single linkage on this **mutual reachability distance** gives a tree that contains DBSCAN’s core clusters for every radius at once. Walking down the tree, a split counts only if both parts hold at least a minimum number of points; otherwise the small part just falls out. A cluster that appears at the distance d\_birth and from which point x falls out at the distance d\_x has the **stability** Σ\_x (1/d\_x − 1/d\_birth), and HDBSCAN keeps the set of non-overlapping clusters with the largest total stability.

**Comparing two clusterings.** Cluster numbers mean nothing, so compare pairs of points. Let n\_{ij} count the points in cluster i of the first clustering and j of the second, with row sums a\_i and column sums b\_j, and write (m choose 2) = m(m − 1)/2. The **adjusted Rand index** (Hubert and Arabie, 1985) is the number of pairs that both clusterings keep together, rescaled so that 1 is perfect agreement and 0 is what chance gives:

```math
\mathrm{ARI} = \frac{\sum_{ij} \binom{n_{ij}}{2} - E}{\tfrac12 \bigl[\sum_i \binom{a_i}{2} + \sum_j \binom{b_j}{2}\bigr] - E}, \qquad E = \frac{\sum_i \binom{a_i}{2} \sum_j \binom{b_j}{2}}{\binom{n}{2}}
```

**Judging a clustering on its own.** The **silhouette** of a point (Rousseeuw, 1987) compares a, its mean distance to the other points of its cluster, with b, its mean distance to the points of the nearest other cluster: s = (b − a) / max(a, b). It is near 1 well inside a compact, separate cluster, near 0 on a border, and negative for a point that sits closer to another cluster.

**Library naming.**

| Idea | scikit-learn 1.10, SciPy 1.18 | Rust crates | This chapter’s code |
| --- | --- | --- | --- |
| k-means | `KMeans(n_clusters, n_init, algorithm)` with `"lloyd"` or `"elkan"`; `MiniBatchKMeans` | linfa-clustering: `KMeans` with `Lloyd` or `Hamerly` | `kmeans.py`, `kmeans::fit` |
| Number of starts | `n_init="auto"`: one start with k-means++, ten with random points | `n_runs`, by default 10 for k-means | the caller loops |
| Gaussian mixture | `GaussianMixture(n_components, covariance_type)`: full, tied, diag, spherical | linfa-clustering: `GaussianMixtureModel`, full only | `mixture.py` |
| Linkage | `AgglomerativeClustering(linkage)`; SciPy’s `linkage` and `fcluster` | kodama: `linkage` | `hierarchy.py`, `linkage::cluster`, `linkage::ward` |
| DBSCAN | `DBSCAN(eps, min_samples)` | linfa-clustering and petal-clustering: `Dbscan` | `density.py`, `dbscan::dbscan` |
| HDBSCAN | `HDBSCAN(min_cluster_size, min_samples)`; `min_samples` counts the point itself, unlike in the Python package hdbscan | hdbscan: `Hdbscan`; petal-clustering: `HDbscan` | `density.py` |
| Noise | the label −1 | −1, `None` or a list of points | −1 in Python, `None` in Rust |

## [L2] Worked example

Seven points on a line: 2, 4, 6, 11, 18, 20, 22. Two tight triples, and one point between them that is a little closer to the left. Every number below can be checked by hand, and `worked_example.py` prints them all.

**1. k-means with k = 2.** Start with the centres 2 and 4. The cost is measured after the centres have moved.

| Round | Clusters | New centres | Cost |
| --- | --- | --- | --- |
| 1 | {2} and {4, 6, 11, 18, 20, 22} | 2 and 13.5 | 287.5 |
| 2 | {2, 4, 6} and {11, 18, 20, 22} | 4 and 17.75 | 76.75 |
| 3 | no change | 4 and 17.75 | 76.75 |

The algorithm has stopped, but not at the best answer. The point 11 is 7 away from the centre 4 and 6.75 away from the centre 17.75, so it stays where it is. Start with 2 and 22 instead, and the first round already gives {2, 4, 6, 11} and {18, 20, 22}, with centres 5.75 and 20 and a cost of 52.75, the best possible. The start decided the answer.

k-means++ makes the good start likely. After 2 as the first centre, the squared distances of the seven points are 0, 4, 16, 81, 256, 324 and 400, together 1,081. The chance that the second centre comes from the right triple is (256 + 324 + 400) / 1,081 = 90.7%; for a random other point it would be 50%.

**2. One round of EM.** Take equal weights, the means 5.75 and 20, and a variance of 16 for both components. For the point 11, the two exponents are −(11 − 5.75)²/32 = −0.861 and −(11 − 20)²/32 = −2.531. The left component is therefore e^{1.670} = 5.31 times as likely, and its responsibility is 5.31/6.31 = 0.842. The left shares of all seven points are

| Point | 2 | 4 | 6 | 11 | 18 | 20 | 22 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Share of the left group | 1.000 | 1.000 | 0.998 | 0.842 | 0.010 | 0.002 | 0.000 |

The M step turns them into weighted averages: weights 0.550 and 0.450, means 5.57 and 19.54, variances 11.0 and 6.6. Where k-means had to give 11 to one side, the mixture lets it pull a little on both.

**3. Four linkages.** The two pairs merge first, then the triples. The linkages differ in how far away 11 is, and how far apart the two halves are:

| Linkage | 11 joins {2, 4, 6} at | {2, 4, 6, 11} joins {18, 20, 22} at |
| --- | --- | --- |
| Single | 11 − 6 = 5 | 18 − 11 = 7 |
| Complete | 11 − 2 = 9 | 22 − 2 = 20 |
| Average | (9 + 7 + 5)/3 = 7 | 20 − 5.75 = 14.25 |
| Ward | √(2 · 3 · 1/4) · (11 − 4) = 8.57 | √(2 · 4 · 3/7) · (20 − 5.75) = 26.39 |

![Four linkages make the same merges at different heights. Heights from worked_example.py · merges at the same height drawn together · the leaves stand at their places on the line](images/2-four-linkages-make-the-same-merges.png)

*Heights from worked\_example.py · merges at the same height drawn together · the leaves stand at their places on the line*

Half the square of a Ward height is the amount by which the merge raises the k-means cost: 2, 2, 6, 6, 36.75 and 348.1. The six amounts add up to 400.857, the sum of squared distances of the seven points from their common mean, because one cluster is what is left at the end.

**4. DBSCAN with minPts = 3.** Everything depends on the radius.

| eps | Core points | Result |
| --- | --- | --- |
| 3 | 4, 20 | {2, 4, 6} and {18, 20, 22}; 11 is noise |
| 5 | 2, 4, 6, 18, 20, 22 | {2, 4, 6, 11} and {18, 20, 22}; 11 has only 6 and itself within 5, so it is a border point |
| 7 | all seven | One cluster: 11 is now a core point and links the two halves |

**5. How similar are the two answers of k-means?** The first run put 11 on the right, the second on the left. Counting points gives the table (3, 0; 1, 3). Pairs kept together by both: 3 + 0 + 0 + 3 = 6. Pairs kept together by each: 3 + 6 = 9. With 21 pairs in all, chance alone would give 9 · 9/21 = 3.857 common pairs, so ARI = (6 − 3.857)/(9 − 3.857) = 0.417. One point out of seven has moved, and the index falls to less than half: on small data it is a strict judge.

## [L2] Python

Four scripts build the methods from scratch and check them against scikit-learn or SciPy. The listings show the methods; the last part of each script, which prints the comparison, is in the [code bundle](code/).

| Script | What it shows |
| --- | --- |
| `kmeans.py` | Lloyd’s algorithm from random, k-means++ and greedy k-means++ starts |
| `mixture.py` | EM for Gaussian mixtures with full covariances, and k-means as its limit |
| `hierarchy.py` | Four linkages with the nearest-neighbour chain |
| `density.py` | DBSCAN and HDBSCAN |

**The data.** The digits (1,797 images of 8 × 8 pixels, used throughout this part); 333 penguins of three species with four body measurements (Gorman, Williams and Fraser, 2014, from the package palmerpenguins), standardized to mean 0 and standard deviation 1; 1,000 earthquakes near Fiji (R’s data set `quakes`), as places in kilometres from the centre of the Earth; and two interleaved half circles with noise, the “moons”. The species of the penguins and the values of the digits are never shown to a method, only compared with its answer.

### k-means: `kmeans.py`

```python
"""k-means from scratch: Lloyd's algorithm with random, k-means++ and greedy k-means++ starts,
checked against scikit-learn."""

from dataclasses import dataclass
from itertools import pairwise

import numpy as np
from sklearn.cluster import KMeans
from sklearn.datasets import load_digits
from sklearn.metrics import adjusted_rand_score

from data import Array, penguins, standardize


def squared_distances(x: Array, centres: Array) -> Array:
    """|x|^2 - 2 x.c + |c|^2 for every point and every centre: one matrix product."""
    d = (x**2).sum(axis=1)[:, None] - 2 * x @ centres.T + (centres**2).sum(axis=1)
    return np.maximum(d, 0)


def random_start(x: Array, k: int, rng: np.random.Generator) -> Array:
    """k different points."""
    return x[rng.choice(len(x), k, replace=False)]


def plus_plus(x: Array, k: int, rng: np.random.Generator, tries: int = 1) -> Array:
    """k-means++ (Arthur and Vassilvitskii, 2007): each new centre is a point drawn with
    probability proportional to its squared distance from the nearest centre so far. With
    more tries per centre, keep the draw that lowers the cost most (the greedy variant)."""
    centres = [x[rng.integers(len(x))]]
    nearest = squared_distances(x, centres[0][None])[:, 0]
    for _ in range(k - 1):
        picks = rng.choice(len(x), tries, p=nearest / nearest.sum())
        after = np.minimum(nearest, squared_distances(x, x[picks]).T)
        best = after.sum(axis=1).argmin()
        centres.append(x[picks[best]])
        nearest = after[best]
    return np.array(centres)


@dataclass
class Clustering:
    centres: Array
    labels: Array
    costs: list[float]  # the sum of squared distances at every assignment


def lloyd(x: Array, centres: Array, max_iter: int = 300) -> Clustering:
    """Assign every point to its nearest centre, move every centre to the mean of its
    points, and repeat until no point changes its cluster."""
    k, labels, costs = len(centres), np.full(len(x), -1), []
    for _ in range(max_iter):
        d = squared_distances(x, centres)
        new = d.argmin(axis=1)
        nearest = d[np.arange(len(x)), new]
        costs.append(float(nearest.sum()))
        if np.array_equal(new, labels):
            break
        labels = new
        member = np.eye(k)[labels]
        counts = member.sum(axis=0)
        centres = member.T @ x / np.maximum(counts, 1)[:, None]
        for empty in np.flatnonzero(counts == 0):  # restart at the worst-served point
            centres[empty] = x[nearest.argmax()]
            nearest[nearest.argmax()] = 0
    return Clustering(centres, labels, costs)
```

Output (about 13 seconds):

```text
1. Lloyd's algorithm against scikit-learn, from the same random points
   data        k   rounds         cost   scikit-learn   same labels   best of 50 starts
   digits     10       15   1165160.38     1165160.38          True          1165154.00
   penguins    3        3       475.44         475.44          True              370.77

2. 200 starts on the digits, k = 10: cost relative to the best one found
                      at the start   after Lloyd: median    worst   within 0.1%
   random points             1.964                1.0053   1.0903           22%   (21 rounds)
   k-means++                 1.923                1.0057   1.0880           16%   (20 rounds)
   greedy, 4 tries           1.708                1.0042   1.0730           30%   (19 rounds)

3. The best clustering of the digits, and the digits themselves
   cluster       0    1    2    3    4    5    6    7    8    9
               177    .    1    .    .    .    1    .    .    .
                 .   55    2    .    7    .    1    2    6   20
                 .   24  148    .    .    .    .    .    3    .
                 .    1   13  154    .    1    .    .    2    6
                 1    .    .    .  162    2    .    .    .    .
                 .    1    .    2    .  136    .    .    4    6
                 .    2    .    .    .    1  177    .    2    .
                 .    .    3    7    9    .    .  175    5    7
                 .   99    8    7    3    .    2    2  100    2
                 .    .    2   13    .   42    .    .   52  139
   adjusted Rand index 0.666; 79.2% of the images have the
   most common digit of their cluster
```

**Reading it.**

- **The same algorithm.** From the same starting points, this code and scikit-learn give the same label to every point.
- **One start is not enough.** The three random penguins of the first test lead to a cost of 475.44; the best of 50 starts reaches 370.77. On the digits, whose groups overlap, the start matters less: half of the runs end within about 0.5% of the best cost found, the worst 7% to 9% above it. Plain k-means++ does no better than random points there, and the greedy variant, which scikit-learn uses, a little better. The Theory section has data on which the start decides everything.
- **Clusters are not classes.** The 0s, 4s and 6s each fill a cluster of their own. The 1s do not: 99 of them share a cluster with 100 of the 8s, 24 sit with the 2s and 55 form a group of another kind of 1. k-means groups images that look alike pixel by pixel, and a digit can be written in more than one way.

### Gaussian mixtures: `mixture.py`

Densities of many features are tiny numbers, so everything is computed as logarithms: a Cholesky factor gives the exponent and the determinant, and `logsumexp` adds densities without underflow. A small ridge on each covariance keeps it invertible, as in scikit-learn.

```python
"""Gaussian mixtures by expectation-maximization (EM) from scratch, checked against
scikit-learn, and k-means as the limit of a mixture whose components shrink to points."""

import warnings
from dataclasses import dataclass
from itertools import pairwise

import numpy as np
import pandas as pd
from scipy.linalg import solve_triangular
from scipy.special import logsumexp
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import adjusted_rand_score
from sklearn.mixture import GaussianMixture

from data import Array, penguins, standardize
from kmeans import lloyd, plus_plus, squared_distances


@dataclass
class Mixture:
    weights: Array  # one per component
    means: Array  # component x feature
    covariances: Array  # component x feature x feature

    def log_joint(self, x: Array) -> Array:
        """log(weight_j) + log N(x_i | mean_j, covariance_j) for every point and component,
        by a Cholesky factor L: the exponent is |L^-1 (x - mean)|^2 / 2."""
        columns = []
        for w, mean, covariance in zip(
            self.weights, self.means, self.covariances, strict=True
        ):
            low = np.linalg.cholesky(covariance)
            z = solve_triangular(low, (x - mean).T, lower=True)
            log_det = 2 * np.log(np.diag(low)).sum() + x.shape[1] * np.log(2 * np.pi)
            columns.append(np.log(w) - (log_det + (z**2).sum(axis=0)) / 2)
        return np.column_stack(columns)

    def n_parameters(self) -> int:
        k, p = self.means.shape
        return (k - 1) + k * p + k * p * (p + 1) // 2


def e_step(x: Array, m: Mixture) -> tuple[Array, float]:
    """The responsibilities P(component j | x_i), and the log-likelihood of the data."""
    joint = m.log_joint(x)
    log_density = logsumexp(joint, axis=1)
    return np.exp(joint - log_density[:, None]), float(log_density.sum())


def m_step(x: Array, r: Array, ridge: float = 1e-6) -> Mixture:
    """Weighted shares, means and covariances; the ridge keeps covariances invertible."""
    counts = r.sum(axis=0)
    means = r.T @ x / counts[:, None]
    covariances = np.empty((r.shape[1], x.shape[1], x.shape[1]))
    for j, mean in enumerate(means):
        centred = x - mean
        covariances[j] = (r[:, j, None] * centred).T @ centred / counts[j]
        covariances[j] += ridge * np.eye(x.shape[1])
    return Mixture(counts / len(x), means, covariances)


def em(x: Array, start: Mixture, rounds: int) -> tuple[Mixture, list[float]]:
    """Alternate the two steps; also returns the log-likelihood before every round."""
    m, history = start, []
    for _ in range(rounds):
        r, log_likelihood = e_step(x, m)
        history.append(log_likelihood)
        m = m_step(x, r)
    return m, history


def bic(x: Array, m: Mixture) -> float:
    """Schwarz's criterion as scikit-learn defines it: lower is better."""
    return m.n_parameters() * float(np.log(len(x))) - 2 * e_step(x, m)[1]


def soft_kmeans(x: Array, centres: Array, variance: float) -> Array:
    """EM for a mixture with equal weights and the same fixed variance in every direction:
    only the means move. Returns the means."""
    for _ in range(2000):
        r = -squared_distances(x, centres) / (2 * variance)
        r = np.exp(r - logsumexp(r, axis=1, keepdims=True))
        new = r.T @ x / r.sum(axis=0)[:, None]
        if np.abs(new - centres).max() < 1e-10:
            break
        centres = new
    return centres
```

Output (about 2 seconds):

```text
1. EM against scikit-learn, 3 components on the penguins, both starting from
   the clusters of k-means, 200 rounds
   log-likelihood: ours -1119.830469, scikit-learn -1119.830469
   BIC: ours 2495.2192, scikit-learn 2495.2192
   largest gap in weights, means and covariances: 1.7e-16

2. The log-likelihood rises in every round
   round                    1         2         3         5        10        20        50       200
   log-likelihood   -1138.667 -1133.290 -1131.218 -1128.545 -1121.856 -1119.831 -1119.830 -1119.830
   largest step down in 200 rounds: 6e-12 (rounding)

3. What the components are
   k-means: adjusted Rand index with the species 0.799
   mixture: adjusted Rand index with the species 0.959
   Adelie         2     0   144
   Chinstrap     65     0     3
   Gentoo         0   119     0
   largest responsibility 0.99 to 1.00: 299 birds, 0 in a component of another species
   largest responsibility 0.90 to 0.99:  26 birds, 2 in a component of another species
   largest responsibility 0.00 to 0.90:   8 birds, 3 in a component of another species

4. Components that shrink: EM with one fixed variance against Lloyd, same start
   variance   largest gap between the means and the centres of k-means
     1.0000   6.5e-01
     0.1000   2.2e-02
     0.0100   4.6e-03
     0.0010   1.8e-09
     0.0001   0.0e+00
```

**Reading it.**

- **The same numbers as scikit-learn,** to 2 × 10⁻¹⁶, and a log-likelihood that never falls.
- **The shape of the groups matters.** Bill, flipper and weight grow together, so each species is a stretched cloud. The mixture learns the stretch and puts 328 of 333 birds with their species (0.959); k-means, which knows only round groups, reaches 0.799.
- **The mixture knows when it is unsure.** Of the 299 birds with a responsibility of at least 0.99, none is misplaced; of the 8 below 0.90, three are. Those are the birds to measure again.
- **k-means is the limit of EM.** With one fixed variance for all components, the means move towards the centres of k-means as the variance shrinks, and at 0.0001 the two are identical. Derivation 3 shows why.

### Linkage: `hierarchy.py`

Looking for the closest pair of clusters from scratch before each merge takes about n³ steps. The **nearest-neighbour chain** needs n²: walk from a cluster to its nearest neighbour, to the nearest neighbour of that one, and so on. The distances along the walk shrink, so it must end in two clusters that are each other’s nearest, and those two can be merged at once.

```python
"""Hierarchical clustering from scratch: the nearest-neighbour chain with the Lance-Williams
update, for four linkages, checked against SciPy."""

from typing import Literal

import numpy as np
from scipy.cluster.hierarchy import cophenet, fcluster, linkage
from scipy.spatial.distance import pdist, squareform
from sklearn.metrics import adjusted_rand_score

from data import Array, penguins, standardize

type Linkage = Literal["single", "complete", "average", "ward"]
LINKAGES: tuple[Linkage, ...] = ("single", "complete", "average", "ward")


def merged_distance(
    method: Linkage, da: Array, db: Array, dab: float, na: float, nb: float, nc: Array
) -> Array:
    """The distances from the union of clusters a and b to every other cluster c, from the
    distances of a and b to c (Lance and Williams, 1967). For Ward these are squared."""
    if method == "single":
        return np.minimum(da, db)
    if method == "complete":
        return np.maximum(da, db)
    if method == "average":
        return (na * da + nb * db) / (na + nb)
    return ((na + nc) * da + (nb + nc) * db - nc * dab) / (na + nb + nc)


def cluster(distances: Array, method: Linkage) -> Array:
    """Merge until one cluster is left. Follow nearest neighbours, a to its nearest b to the
    nearest of b and so on, until two clusters are each other's nearest; merge those. For
    these four linkages no later merge can come between such a pair, so sorting the merges
    by height gives the dendrogram. Returns SciPy's format: two cluster numbers, the height
    and the size of every merge."""
    n = len(distances)
    d = distances.astype(float) ** (2 if method == "ward" else 1)
    np.fill_diagonal(d, np.inf)
    size, alive = np.ones(n), np.ones(n, dtype=bool)
    merges: list[tuple[int, int, float]] = []
    chain: list[int] = []
    while len(merges) < n - 1:
        if not chain:
            chain = [int(alive.argmax())]
        a = chain[-1]
        b = int(d[a].argmin())
        if len(chain) > 1 and d[a, chain[-2]] <= d[a, b]:  # mutual nearest neighbours
            b = chain[-2]
            del chain[-2:]
            merges.append((a, b, d[a, b]))
            row = merged_distance(method, d[a], d[b], d[a, b], size[a], size[b], size)
            row[[a, b]] = np.inf
            row[~alive] = np.inf
            d[b] = d[:, b] = row  # b now stands for the union
            d[a] = d[:, a] = np.inf
            size[b] += size[a]
            alive[a] = False
        else:
            chain.append(b)
    return dendrogram(merges, n, square_root=method == "ward")


def dendrogram(
    merges: list[tuple[int, int, float]], n: int, square_root: bool = False
) -> Array:
    """Sort the merges by height and number the clusters: 0 to n - 1 are the points, and
    merge t makes cluster n + t."""
    parent, size = np.arange(2 * n - 1), np.ones(2 * n - 1)
    out = np.empty((n - 1, 4))
    for t, (a, b, height) in enumerate(sorted(merges, key=lambda merge: merge[2])):
        roots = []
        for i in (a, b):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            roots.append(i)
        parent[roots] = n + t
        size[n + t] = size[roots].sum()
        out[t] = *sorted(roots), np.sqrt(height) if square_root else height, size[n + t]
    return out
```

Output (about 1 second):

```text
1. The nearest-neighbour chain against SciPy, 333 penguins: largest gaps in the
   heights of the merges and in the 55,278 cophenetic distances
   linkage         heights   cophenetic   correlation with the distances
   single          0.0e+00      0.0e+00                            0.812
   complete        0.0e+00      0.0e+00                            0.827
   average         4.4e-16      4.4e-16                            0.844
   ward            7.1e-15      7.1e-15                            0.834

2. Cutting the trees: cluster sizes, and the adjusted Rand index with the species
   single       3 clusters   [213, 119, 1]                   0.651
   single       6 clusters   [211, 118, 1, 1, 1, 1]          0.645
   complete     3 clusters   [151, 119, 63]                  0.943
   complete     6 clusters   [97, 70, 54, 51, 49, 12]        0.565
   average      3 clusters   [149, 119, 65]                  0.943
   average      6 clusters   [96, 85, 64, 53, 34, 1]         0.615
   ward         3 clusters   [157, 119, 57]                  0.913
   ward         6 clusters   [101, 70, 56, 49, 39, 18]       0.538

3. The last six merges: heights
   single        0.83    0.83    0.89    0.91    1.45    1.46
   complete      3.27    3.70    4.25    4.66    5.32    7.27
   average       1.73    1.77    1.87    2.23    2.35    3.57
   ward          6.25    6.43   12.09   12.13   18.40   39.48
```

The **cophenetic distance** of two points is the height at which they first share a cluster. If all of them agree, the two trees are the same tree.

**Reading it.**

- **The same trees as SciPy’s,** to rounding, for all four linkages.
- **Single linkage peels off stray birds.** Its third cluster is one bird, and its fourth, fifth and sixth are too. A chain of close neighbours joins Adelie and Chinstrap penguins long before the last outlier is let in.
- **The other three find the species almost perfectly,** at 0.91 to 0.94, better than k-means. That is a fact about these penguins, not about the methods: cut into six clusters, the same trees are far from “species and sex”.
- **The heights suggest where to cut.** Ward’s last merge costs far more than the one before (39.5 against 18.4): two groups are the clearest answer, the Gentoos and everybody else.

### Density: `density.py`

DBSCAN is a search that starts at a core point and spreads through core points. HDBSCAN takes four steps: mutual reachability distances, their minimum spanning tree (which is single linkage), the condensed tree with its stabilities, and a choice from the leaves up. As in scikit-learn, the smallest cluster size also serves as m, the number of points that defines the core distance.

```python
"""Density-based clustering from scratch, checked against scikit-learn: DBSCAN, and HDBSCAN by
way of the mutual reachability distance, its spanning tree and the most stable clusters."""

from dataclasses import dataclass, field

import numpy as np
from scipy.cluster.hierarchy import fcluster
from scipy.spatial import KDTree
from scipy.spatial.distance import pdist, squareform
from sklearn.cluster import DBSCAN, HDBSCAN
from sklearn.datasets import make_moons
from sklearn.metrics import adjusted_rand_score

from data import Array, penguins, quakes, standardize
from hierarchy import dendrogram


def dbscan(x: Array, eps: float, min_points: int) -> tuple[Array, Array]:
    """Labels, with -1 for noise, and which points are core points: those with at least
    min_points points within eps, themselves included. A cluster grows from a core point
    through its neighbours; points that are not core join it but do not extend it."""
    neighbours = KDTree(x).query_ball_point(x, eps)
    core = np.array([len(near) >= min_points for near in neighbours])
    labels, cluster = np.full(len(x), -1), 0
    for start in np.flatnonzero(core):
        if labels[start] >= 0:
            continue
        labels[start], stack = cluster, [start]
        while stack:
            for j in neighbours[stack.pop()]:
                if labels[j] < 0:
                    labels[j] = cluster
                    if core[j]:
                        stack.append(j)
        cluster += 1
    return labels, core


def mutual_reachability(x: Array, min_samples: int) -> Array:
    """The distance of two points, but at least the distance from each of them to its
    min_samples-th nearest point, counting itself: sparse regions are pushed apart."""
    d = squareform(pdist(x))
    core = np.sort(d, axis=1)[:, min_samples - 1]
    return np.maximum(d, np.maximum.outer(core, core))


def spanning_tree(d: Array) -> list[tuple[int, int, float]]:
    """Prim's algorithm: grow a tree from point 0, always by the shortest edge out of it."""
    nearest, via, edges = d[0].copy(), np.zeros(len(d), dtype=int), []
    nearest[0] = np.inf
    for _ in range(len(d) - 1):
        new = int(nearest.argmin())
        edges.append((int(via[new]), new, float(nearest[new])))
        closer = (d[new] < nearest) & (nearest < np.inf)
        nearest[closer], via[closer] = d[new][closer], new
        nearest[new] = np.inf
    return edges


@dataclass
class Dense:
    """A cluster of the condensed tree. Density is 1 / distance: the cluster appears at the
    density `birth`, and points leave it one by one as the density rises."""

    parent: int
    birth: float
    stability: float = 0.0
    points: list[int] = field(default_factory=list)


def condense(tree: Array, min_size: int) -> list[Dense]:
    """Walk down a single-linkage tree. A split into two parts of at least min_size points
    makes two new clusters; a smaller part only falls out of a cluster that goes on."""
    n, clusters = len(tree) + 1, [Dense(-1, 0.0)]

    def size(node: int) -> int:
        return 1 if node < n else int(tree[node - n, 3])

    def points(node: int) -> list[int]:
        found, stack = [], [node]
        while stack:
            node = stack.pop()
            if node < n:
                found.append(node)
            else:
                stack += [int(tree[node - n, 0]), int(tree[node - n, 1])]
        return found

    stack = [(2 * n - 2, 0)]
    while stack:
        node, c = stack.pop()
        children = [int(child) for child in tree[node - n, :2]]
        density = 1 / tree[node - n, 2]
        split = all(size(child) >= min_size for child in children)
        for child in children:
            if split:
                clusters.append(Dense(c, density))
                stack.append((child, len(clusters) - 1))
            elif size(child) >= min_size:
                stack.append((child, c))
                continue  # these points stay in cluster c
            else:
                clusters[c].points += points(child)
            clusters[c].stability += size(child) * (density - clusters[c].birth)
    return clusters


def hdbscan(x: Array, min_size: int) -> Array:
    """Keep a cluster if it is at least as stable as the best choice among the clusters that
    it splits into; never the whole data. Labels, with -1 for noise."""
    edges = spanning_tree(mutual_reachability(x, min_size))
    clusters = condense(dendrogram(edges, len(x)), min_size)
    best = [c.stability for c in clusters]
    below = [0.0] * len(clusters)
    keep = [False] * len(clusters)
    for c in range(len(clusters) - 1, 0, -1):  # children come after their parents
        keep[c] = below[c] <= best[c]
        best[c] = max(below[c], best[c])
        below[clusters[c].parent] += best[c]
    labels, chosen = np.full(len(x), -1), [-1] * len(clusters)
    for c in range(1, len(clusters)):
        above = chosen[clusters[c].parent]
        chosen[c] = above if above >= 0 else c if keep[c] else -1
        labels[clusters[c].points] = chosen[c]
    numbers = {c: i for i, c in enumerate(sorted({*chosen} - {-1}))} | {-1: -1}
    return np.array([numbers[c] for c in labels.tolist()])
```

Output (about 5 seconds):

```text
1. DBSCAN on the earthquakes, at least 5 within eps kilometres
   eps   clusters   core   border   noise   sizes              same as scikit-learn
   100         10    904       48      48   716, 119, 47, 16, ... True
   150          4    968       16      16   782, 186, 11, 5    True
   200          3    989        4       7   791, 188, 14       True
   300          3    994        2       4   794, 188, 14       True
   400          2    995        2       3   795, 202           True

2. HDBSCAN: clusters and noise points; adjusted Rand index of scikit-learn's answer
   with ours, and with its own after shuffling the rows (the lowest of 20 shuffles)
   data          smallest cluster   clusters   noise   with ours   shuffled
   earthquakes                  5         42     313       0.946      0.942
   earthquakes                 20          7     320       0.998      0.992
   earthquakes                 50          2      28       1.000      1.000
   penguins                     5          2       2       1.000      1.000
   penguins                    20          2       4       1.000      1.000
   penguins                    50          2      59       1.000      1.000
   moons                        5         12      71       0.980      0.976
   moons                       20          2      13       1.000      0.990
   moons                       50          2     101       1.000      1.000

3. One tree holds DBSCAN's answer for every eps: core points of the earthquakes
   cut at 100: adjusted Rand index 1.000
   cut at 150: adjusted Rand index 1.000
   cut at 200: adjusted Rand index 1.000
   cut at 300: adjusted Rand index 1.000
   cut at 400: adjusted Rand index 1.000
```

**Reading it.**

- **DBSCAN gives every point the label that scikit-learn gives it,** for all five radii. The radius decides the answer: 10 clusters at 100 km, 2 at 400 km. Between 200 and 300 km the same three appear, which is a sign that they are not an accident of the radius.
- **HDBSCAN depends on the order of the rows.** With clusters of 5 or more points on the earthquakes, our answer and scikit-learn’s agree to 0.946; but scikit-learn agrees with itself only to 0.942 when the rows are shuffled. One large core distance is the reachability distance of many pairs at once, so distances tie, and the tree depends on which tie is taken first. Larger clusters hide the effect.
- **One tree, all radii.** Cut the mutual reachability tree at 100, 150, 200, 300 or 400 km, and the core points fall into exactly DBSCAN’s clusters.
- **The smallest cluster size is a real decision.** On the earthquakes, 5 gives 42 clusters and 50 gives 2.

## [L3] Derivations

Seven short derivations explain why the algorithms work, and how the methods are related.

### 1. Total = within + between

Let μ be the mean of the points of a cluster C, and c any point. Expanding the square, the cross term contains Σ(x\_i − μ) = 0, so

```math
\sum_{i \in C} \lVert x_i - c \rVert^2 = \sum_{i \in C} \lVert x_i - \mu \rVert^2 + |C| \, \lVert \mu - c \rVert^2
```

The mean is therefore the best centre. Take c to be the mean of all the data and add over the clusters: the total sum of squares is the k-means cost, the spread **within** clusters, plus Σ\_j |C\_j| ‖μ\_j − c‖², the spread **between** them. The total does not depend on the clustering, so low cost within and wide spacing between are the same goal.

### 2. Lloyd’s algorithm goes down and stops

The assignment step gives each point the smallest term it can have; the update step uses the best centre of each cluster. Neither can raise the cost. By derivation 1, the update lowers it by the squared step of every centre, times the number of its points. So in each round either the cost falls strictly, or no centre moves, and then the next round repeats the same labels. There are at most kⁿ ways to label n points, so the cost can fall only finitely often, and the algorithm must stop. (Ties need a fixed rule, such as the lowest cluster number.) At the end every point is nearest to its own centre: the borders between clusters are straight lines, or flat planes, halfway between two centres. That is why k-means cannot follow a moon.

### 3. EM climbs a lower bound

Write N\_{ij} for 𝒩(x\_i | μ\_j, Σ\_j). For any shares q\_{ij} ≥ 0 with Σ\_j q\_{ij} = 1, the log-density of a point splits into two parts:

```math
\log f(x_i) = \underbrace{\sum_j q_{ij} \log \frac{\pi_j N_{ij}}{q_{ij}}}_{\text{lower bound}} + \underbrace{\sum_j q_{ij} \log \frac{q_{ij}}{r_{ij}}}_{\mathrm{KL}(q_i \, \Vert \, r_i) \, \ge \, 0}
```

The E step sets q = r, which makes the bound equal to the log-likelihood. The M step raises the bound by choosing better parameters while the shares stay fixed. The log-likelihood is at least the bound, so it rises at least as much. After an EM round, the likelihood is never lower than before.

For the M step, collect the terms that contain the parameters:

```math
Q = \sum_{i,j} r_{ij} \Bigl[ \log \pi_j - \tfrac12 \log |\Sigma_j| - \tfrac12 (x_i - \mu_j)^\top \Sigma_j^{-1} (x_i - \mu_j) \Bigr] + \text{const}
```

Setting the derivative with respect to μ\_j to zero gives Σ\_i r\_{ij}(x\_i − μ\_j) = 0, the weighted mean. The derivative with respect to Σ\_j⁻¹ gives n\_j Σ\_j = Σ\_i r\_{ij}(x\_i − μ\_j)(x\_i − μ\_j)ᵀ, the weighted covariance. The weights must add up to 1; a Lagrange multiplier gives π\_j = n\_j/n.

### 4. k-means is EM with components that shrink to points

Give all components the same weight and the same covariance σ²I. Divide the numerator and the denominator of the E step by the term of cluster j, and its responsibility is

```math
r_{ij} = \frac{1}{\sum_l \exp\bigl( -(\lVert x_i - \mu_l \rVert^2 - \lVert x_i - \mu_j \rVert^2) / 2\sigma^2 \bigr)}
```

As σ² → 0, every l whose centre is farther away than j’s drops out of the sum and every nearer one makes it infinite: r\_{ij} becomes 1 for the nearest centre and 0 for the others. The E step turns into Lloyd’s assignment and the M step into his means, which part 4 of `mixture.py` shows in numbers. It also explains the taste of k-means: equal weights and one round covariance are built in, so it prefers round clusters of similar size.

### 5. What a Ward merge costs

Let clusters A and B have a and b points, and let the mean of their union be μ = (aμ\_A + bμ\_B)/(a + b). By derivation 1, merging them raises the cost by

```math
\Delta(A, B) = a \lVert \mu_A - \mu \rVert^2 + b \lVert \mu_B - \mu \rVert^2 = \frac{ab}{a + b} \lVert \mu_A - \mu_B \rVert^2
```

Ward’s linkage merges the pair with the lowest cost, and its height is √(2Δ), which for two single points is their distance. The new distances follow from the old ones, without going back to the points. For D² = 2Δ and a third cluster C with c points,

```math
D^2(A \cup B, C) = \frac{(a + c) \, D^2(A, C) + (b + c) \, D^2(B, C) - c \, D^2(A, B)}{a + b + c}
```

This is the **Lance–Williams** update (1967); minimum, maximum and weighted mean play the same part for the other three linkages.

### 6. Why the nearest-neighbour chain is allowed to merge early

Suppose A and B are each other’s nearest neighbours, so D(A, B) is at most D(A, C) and D(B, C) for every C. Put m = min(D²(A, C), D²(B, C)) into the update above, with D²(A, B) ≤ m:

```math
D^2(A \cup B, C) \ge \frac{(a + c) \, m + (b + c) \, m - c \, m}{a + b + c} = m
```

The union is never closer to C than the nearer of its two parts was. So merging A and B cannot give any other cluster a new nearest neighbour that is closer than before, and nothing that happens elsewhere can come between A and B. The merges can be made in any order and sorted by height at the end. Single, complete and average linkage have this property too; linkages based on centroids alone do not, and their trees can even have merges that go down. Müllner (2011) proves the algorithm correct.

### 7. One tree for every radius

At radius eps, x is a core point exactly when core(x) ≤ eps. Two core points are linked when d(a, b) ≤ eps. Both conditions together say that d\_reach(a, b) = max{core(a), core(b), d(a, b)} ≤ eps. The clusters of core points are therefore the connected parts of the graph with all edges d\_reach ≤ eps, and those are what single linkage on d\_reach gives when it is cut at eps. Changing the radius only moves the cut.

## [L3] In practice

The clustering itself is one line of code. The work is in the decisions around it. Three data sets walk through them: the penguins for scaling and the number of clusters, the earthquakes for shape and noise, and a fleet of aircraft for segments that nature did not draw.

### 1. Put the features on one scale: `choosing.py`

k-means adds up squared differences, so a feature counts in proportion to its variance. The variances of the four measurements are 30 (bill length, mm), 4 (bill depth, mm), 196 (flipper length, mm) and 646,425 (weight, g). In these units, the three clusters of k-means are exactly the three clusters of the weight alone, and they agree with the species at 0.321. After standardizing, all four features count, and the agreement is 0.799.

- **Different units:** standardize. **The same unit** (coordinates in kilometres, pixels): usually leave the data alone, because the differences in spread are information.
- **Counts, money, durations:** take logarithms first, or a few huge values will form clusters of their own.
- **Scaling is a statement about what matters.** Doubling a feature makes it count four times as much. Two features that say the same thing count twice.

### 2. Choose the number of clusters

The cost of k-means always falls as k grows, so the cost alone cannot choose k. Five criteria for the same 333 birds, and the truth for comparison:

| Criterion | What it rewards | Its choice |
| --- | --- | --- |
| Silhouette, mean over the birds | Birds much closer to their own cluster than to the next one | 2 (0.531) |
| Calinski–Harabasz index | Spread between clusters large against spread within them | 2 (467) |
| Stability | Two random samples of the birds lead to the same clusters | 2 (1.000), then 3 (0.918) |
| BIC of a Gaussian mixture | A good fit with few parameters | 3 (2,495) |
| Gap statistic | A cost far below that of shapeless noise in the same box | 5 |
| Species and sex, which clustering never has | Agreement with the truth | 6 (0.744) |

None of these is wrong. Two groups are the Gentoos and the rest; three are roughly the species; with five, males and females separate among the Adelies and the Gentoos, and with six among the Chinstraps too. The criteria ask different questions, and they disagree because the data have structure at more than one scale. Two of them, as code:

```python
def gap(
    x: Array, largest: int, references: int, rng: np.random.Generator
) -> tuple[Array, Array]:
    """Tibshirani, Walther and Hastie (2001): how much lower log W(k) is on the data than on
    uniform noise in a box along the principal axes; and its standard error."""
    centred = x - x.mean(axis=0)
    axes = np.linalg.svd(centred, full_matrices=False)[2]
    low, high = (centred @ axes.T).min(axis=0), (centred @ axes.T).max(axis=0)
    ks = range(1, largest + 1)
    own = np.array([np.log(kmeans(x, k).inertia_) for k in ks])
    noise = np.empty((references, largest))
    for b in range(references):
        reference = rng.uniform(low, high, x.shape)
        noise[b] = [np.log(kmeans(reference, k, 3).inertia_) for k in ks]
    error = noise.std(axis=0) * np.sqrt(1 + 1 / references)
    return noise.mean(axis=0) - own, error


def stability(x: Array, k: int, pairs: int, rng: np.random.Generator) -> float:
    """Cluster two bootstrap samples, let each result label all the points, compare: the
    mean adjusted Rand index over many pairs of samples."""
    scores = []
    for _ in range(pairs):
        a, b = (
            kmeans(x[rng.integers(len(x), size=len(x))], k, 3).predict(x)
            for _ in range(2)
        )
        scores.append(adjusted_rand_score(a, b))
    return float(np.mean(scores))
```

The gap statistic takes the first k whose gap is at least the next gap minus its standard error. In both functions, `kmeans(x, k, starts)` fits scikit-learn’s k-means.

**How to decide.** Start from the use: how many groups can someone act on? Then look at several criteria, take their disagreement as information, and prefer a k that is stable. Look at single points too. The 27 birds that k-means puts into a cluster of another species have a mean silhouette of 0.13, the others 0.47: low values point to the doubtful cases even when no one knows the truth.

### 3. Follow the shape, and allow for noise: `earthquakes.py`

The 1,000 earthquakes lie along two plate boundaries, long curved surfaces that dip into the Earth. DBSCAN needs a radius. A standard aid is the distance from each point to its 4th nearest other point: here it is at most 98 km for 90% of the earthquakes and at most 215 km for 99%. A radius a little above that joins what is dense and leaves the rest alone. With eps = 250 km and minPts = 5:

| Zone | Earthquakes | Depth |
| --- | --- | --- |
| Tonga arc | 792 | 40 to 680 km |
| Vanuatu arc | 188 | 40 to 332 km |
| A separate deep group | 14 | 613 to 663 km |
| Noise | 6 |  |

![DBSCAN keeps the Tonga arc whole; k-means cuts it in two. earthquakes.csv from earthquakes.py · 500 of the 1,000 earthquakes · distances measured in three dimensions, depth included](images/3-dbscan-keeps-the-tonga-arc-whole.png)

*earthquakes.csv from earthquakes.py · 500 of the 1,000 earthquakes · distances measured in three dimensions, depth included*

How the other methods compare with these zones, as adjusted Rand index, with the silhouette of each clustering in brackets:

| Method | k = 2 | k = 3 |
| --- | --- | --- |
| k-means | 0.972 (0.61) | 0.458 (0.49) |
| Gaussian mixture | 0.983 (0.60) | 0.519 (0.45) |
| Ward linkage | 0.972 (0.61) | 0.621 (0.53) |
| Single linkage | 0.016 (0.21) | 0.974 (0.47) |

- **k-means finds the two arcs, but not three zones.** Asked for three, it cuts the Tonga arc at about 23° south. The arc is some 2,600 km long, and two centres serve it better than one.
- **The silhouette prefers the wrong answer.** DBSCAN’s zones have a silhouette of 0.34, less than the 0.49 of k-means. Silhouettes reward round, compact clusters. They cannot judge a method that looks for other shapes.
- **Single linkage needs luck.** With k = 2 it splits off one stray earthquake; with k = 3 it finds the arcs. HDBSCAN, told to ignore clusters below 50 points, also finds the two arcs (0.951) and calls 28 earthquakes noise. The deep group is too small for it.

### 4. Segments that nature did not draw: `segments.py`

Most business data have no gaps between groups. The example: 3,146 aircraft that made at least 20 flights from New York’s airports in 2013 (nycflights13, used in 12.9), described by how they were used: the number of flights, the mean distance and its spread, the number of destinations, the mean hour of departure, and the shares of flights from JFK, from LaGuardia and at weekends.

The silhouette never exceeds 0.29 for k up to 9, and HDBSCAN calls 35% of the aircraft noise. So a segmentation here is not a discovery. It is a division that people can use, and the questions are whether it comes back, whether the segments can be named, and whether they differ in something that matters.

**Does it come back?** Cluster each half of the year on its own and compare the 2,861 aircraft that flew in both. The adjusted Rand index is 0.70 for 3 and for 5 segments and lower for every other number from 2 to 9. Five segments put 87.7% of the aircraft into the same segment twice.

**Can the segments be named?**

| Segment | Aircraft | Flights | Mean distance, miles | Destinations | Airport | Seats, median | Mean arrival delay, min |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Occasional visitors | 1,123 | 48 | 934 | 6 | 63% LaGuardia | 140 | 6.5 |
| Newark mainline | 817 | 127 | 1,478 | 19 | 57% Newark | 189 | 3.8 |
| Regional jets, Newark and LaGuardia | 502 | 184 | 645 | 25 | 49% Newark, 44% LaGuardia | 55 | 10.6 |
| Regional jets, JFK | 372 | 115 | 444 | 15 | 80% JFK | 55 | 9.3 |
| Long distance, JFK | 332 | 88 | 1,991 | 4 | 75% JFK | 182 | 1.7 |

**Do they differ in something else?** The seats and the delays were not among the features. That two segments turn out to be small jets, and that delays run from 1.7 to 10.6 minutes, is evidence that the segments mean something.

**In use.** Fit once, save the scaler and the centres, and give new data the nearest centre. Three functions carry this:

```python
def features(u: pd.DataFrame) -> pd.DataFrame:
    """Counts and distances on a log scale: twice as much is one step, however large."""
    return u.assign(**{c: np.log(u[c]) for c in ("flights", "miles", "places")})


def fit(u: pd.DataFrame, k: int) -> Pipeline:
    model = make_pipeline(StandardScaler(), KMeans(k, n_init=20, random_state=0))
    return model.fit(features(u))


def matched(old: Array, new: Array) -> Array:
    """The new labels renumbered so that they agree with the old ones as often as possible
    (the assignment problem, solved by the Hungarian method)."""
    rows, columns = linear_sum_assignment(-confusion_matrix(old, new))
    number = np.empty(len(rows), dtype=int)
    number[columns] = rows
    return number[new]
```

A model fitted on January to June puts 11.8% of the aircraft into another segment in July to December; those moves are real changes of use. Fit the model again on the second half instead, and 83.9% of the labels change, because k-means numbers its clusters at random. After `matched`, 12.3% change. Without that step, a routine refit would look like a revolution in the fleet.

### Common mistakes

1. **Clustering raw units.** The feature with the largest numbers decides alone. Standardize, and take logarithms of skewed amounts.
2. **Reading k off one criterion.** On the penguins, five criteria give three answers. Say what the groups are for, and report how stable they are.
3. **One start.** `KMeans` now runs a single k-means++ start by default (`n_init="auto"`). Ask for at least 10 when the result matters.
4. **Taking clusters as proof of groups.** Every method returns something, also on noise. Look for support in data that the method did not see.
5. **Testing the clusters on the features that made them.** The p-values are meaningless (Theory, result 6).
6. **Judging every method by the silhouette.** It favours round clusters, whatever the shape of the real ones.
7. **Leaving `eps` at 0.5.** DBSCAN’s default is a number without a unit. Take it from the distances to the nearest neighbours in your data.
8. **Treating cluster numbers as names.** They change with every fit. Match them to the old ones, or store the centres and only assign.
9. **Hundreds of raw features.** Useless ones bury the groups (Theory, result 5). Select features, or reduce them first (12.11).
10. **Clustering when there are labels.** If you know the classes of some cases, a classifier or a semi-supervised method uses that knowledge; clustering throws it away.

## [L3–L4] Rust

Two crates. `clusters-rs` has no dependencies: k-means that skips most distances and returns the same clusters, DBSCAN on a k-d tree, and hierarchical clustering with one chain for four linkages. `clusters-ext` runs four published crates on the same data and compares their answers with `clusters-rs`, scikit-learn and SciPy. Both read the files that `export_for_rust.py` writes.

| Crate | Version | Role here |
| --- | --- | --- |
| `clusters-rs` | this chapter | k-means, DBSCAN, linkage; 7 tests, timings |
| linfa, linfa-clustering, linfa-nn | 0.9.0 | k-means (Lloyd, Hamerly), Gaussian mixtures, DBSCAN |
| petal-clustering | 0.14.0 | DBSCAN and HDBSCAN on ball trees |
| hdbscan | 0.12.0 | HDBSCAN on a k-d tree |
| kodama | 0.3.0 | Hierarchical clustering |
| ndarray | 0.16 for linfa, 0.17 for petal-clustering | Arrays |

### The library

`lib.rs` holds the points, the squared distance and a small random number generator.

```rust
//! Clustering without dependencies: k-means with k-means++ and Hamerly's bounds, DBSCAN on a
//! k-d tree, and hierarchical clustering by the nearest-neighbour chain.

pub mod dbscan;
pub mod kmeans;
pub mod linkage;

/// Points in rows: `data` holds `dims` numbers for each point.
#[derive(Clone, Debug, PartialEq)]
pub struct Points {
    pub data: Vec<f64>,
    pub dims: usize,
}

impl Points {
    pub fn new(data: Vec<f64>, dims: usize) -> Self {
        assert!(dims > 0 && data.len().is_multiple_of(dims));
        Self { data, dims }
    }

    pub fn len(&self) -> usize {
        self.data.len() / self.dims
    }

    pub fn is_empty(&self) -> bool {
        self.data.is_empty()
    }

    pub fn row(&self, i: usize) -> &[f64] {
        &self.data[i * self.dims..][..self.dims]
    }

    pub fn rows(&self) -> impl ExactSizeIterator<Item = &[f64]> {
        self.data.chunks_exact(self.dims)
    }
}

/// Adds in four lanes, which lets the compiler use vector instructions.
pub fn squared_distance(a: &[f64], b: &[f64]) -> f64 {
    let ((a4, a), (b4, b)) = (a.as_chunks::<4>(), b.as_chunks::<4>());
    let mut lanes = [0.0; 4];
    for (a, b) in a4.iter().zip(b4) {
        for i in 0..4 {
            lanes[i] += (a[i] - b[i]).powi(2);
        }
    }
    let rest: f64 = a.iter().zip(b).map(|(a, b)| (a - b).powi(2)).sum();
    lanes.iter().sum::<f64>() + rest
}

/// Repeatable random numbers: SplitMix64.
pub struct Rng(pub u64);

impl Rng {
    /// Evenly distributed in 0..1.
    pub fn uniform(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
    }
}
```

**k-means without most of the distances.** After a few rounds, almost every point stays where it is. Hamerly (2010) proves it for a point without looking at the centres. Keep an upper bound u on the distance to its own centre and a lower bound l on the distance to every other centre. When the centres move, add the step of the own centre to u and subtract the largest step from l. If u ≤ l, the point stays. It also stays if u is at most half the distance from its own centre to the nearest other centre, by the triangle inequality. Only when both tests fail are the k distances computed.

```rust
//! k-means++ and Lloyd's algorithm, with Hamerly's bounds (2010): the same clusters from a
//! small part of the distances.

use crate::{Points, Rng, squared_distance};
use std::thread;

#[derive(Debug)]
pub struct Clustering {
    pub centres: Points,
    pub labels: Vec<u32>,
    pub cost: f64,
    pub rounds: usize,
    /// How many distances from a point to a centre were computed.
    pub distances: usize,
}

/// Each new centre is a point drawn with probability proportional to its squared distance from
/// the nearest centre so far; of `tries` draws, the one that lowers the cost most is kept.
pub fn plus_plus(x: &Points, k: usize, tries: usize, rng: &mut Rng) -> Points {
    let first = (rng.uniform() * x.len() as f64) as usize;
    let mut centres = Points::new(x.row(first).to_vec(), x.dims);
    let mut nearest: Vec<f64> = x
        .rows()
        .map(|row| squared_distance(row, x.row(first)))
        .collect();
    while centres.len() < k {
        let mut sum = 0.0;
        let sums: Vec<f64> = nearest
            .iter()
            .map(|d| {
                sum += d;
                sum
            })
            .collect();
        let (_, pick, after) = (0..tries)
            .map(|_| {
                let target = rng.uniform() * sum;
                let pick = sums.partition_point(|&s| s <= target).min(x.len() - 1);
                let new = x.rows().map(|row| squared_distance(row, x.row(pick)));
                let after: Vec<f64> = new.zip(&nearest).map(|(d, &old)| d.min(old)).collect();
                (after.iter().sum::<f64>(), pick, after)
            })
            .min_by(|a, b| a.0.total_cmp(&b.0))
            .expect("at least one try");
        centres.data.extend_from_slice(x.row(pick));
        nearest = after;
    }
    centres
}

/// What we know of a point: its cluster, an upper bound on the distance to its own centre and a
/// lower bound on the distance to every other centre.
#[derive(Clone, Copy)]
struct Known {
    label: u32,
    upper: f64,
    lower: f64,
}

/// How far the centres moved in the last round, and how close they are to each other.
struct Movement {
    each: Vec<f64>,
    largest: f64,
    /// Half the distance from each centre to the nearest other centre.
    half_gap: Vec<f64>,
}

/// What one thread found: the sums and sizes of the clusters in its share of the points.
struct Tally {
    sums: Vec<f64>,
    counts: Vec<usize>,
    changed: bool,
    distances: usize,
}

/// Lloyd's algorithm from the given centres until no point changes its cluster. With `skip`, a
/// point keeps its cluster without a look at the centres when the bounds prove that no other
/// centre can be nearer. A cluster that loses all its points keeps its centre.
pub fn fit(x: &Points, start: &Points, skip: bool, threads: usize) -> Clustering {
    let share = x.len().div_ceil(threads);
    let unknown = Known {
        label: u32::MAX,
        upper: f64::INFINITY,
        lower: 0.0,
    };
    let mut known = vec![unknown; x.len()];
    let mut centres = start.clone();
    let mut movement = movement(&centres, &centres);
    let (mut rounds, mut distances) = (0, 0);
    loop {
        rounds += 1;
        let tallies: Vec<Tally> = thread::scope(|scope| {
            let shares = x.data.chunks(share * x.dims).zip(known.chunks_mut(share));
            let workers: Vec<_> = shares
                .map(|(rows, known)| scope.spawn(|| assign(rows, known, &centres, &movement, skip)))
                .collect();
            workers
                .into_iter()
                .map(|w| w.join().expect("no panic"))
                .collect()
        });
        distances += tallies.iter().map(|t| t.distances).sum::<usize>();
        if !tallies.iter().any(|t| t.changed) {
            break;
        }
        let old = centres.clone();
        for (c, centre) in centres.data.chunks_exact_mut(x.dims).enumerate() {
            let count: usize = tallies.iter().map(|t| t.counts[c]).sum();
            for (j, value) in centre.iter_mut().enumerate().filter(|_| count > 0) {
                *value = tallies.iter().map(|t| t.sums[c * x.dims + j]).sum::<f64>() / count as f64;
            }
        }
        movement = self::movement(&old, &centres);
    }
    let labels: Vec<u32> = known.iter().map(|p| p.label).collect();
    let own = x
        .rows()
        .zip(&labels)
        .map(|(row, &c)| squared_distance(row, centres.row(c as usize)));
    Clustering {
        cost: own.sum(),
        centres,
        labels,
        rounds,
        distances,
    }
}

fn movement(old: &Points, new: &Points) -> Movement {
    let each: Vec<f64> = old
        .rows()
        .zip(new.rows())
        .map(|(a, b)| squared_distance(a, b).sqrt())
        .collect();
    let nearest = |i: usize| {
        let others = new.rows().enumerate().filter(move |&(j, _)| j != i);
        others
            .map(|(_, c)| squared_distance(new.row(i), c))
            .fold(f64::INFINITY, f64::min)
    };
    Movement {
        largest: each.iter().copied().fold(0.0, f64::max),
        half_gap: (0..new.len()).map(|i| nearest(i).sqrt() / 2.0).collect(),
        each,
    }
}

fn assign(rows: &[f64], known: &mut [Known], centres: &Points, m: &Movement, skip: bool) -> Tally {
    let dims = centres.dims;
    let mut tally = Tally {
        sums: vec![0.0; centres.data.len()],
        counts: vec![0; centres.len()],
        changed: false,
        distances: 0,
    };
    for (row, p) in rows.chunks_exact(dims).zip(known) {
        let mut own = p.label as usize;
        let mut sure = false;
        if skip && p.label != u32::MAX {
            p.upper += m.each[own];
            p.lower -= m.largest;
            let far = p.lower.max(m.half_gap[own]);
            if p.upper > far {
                p.upper = squared_distance(row, centres.row(own)).sqrt();
                tally.distances += 1;
            }
            sure = p.upper <= far;
        }
        if !sure {
            let (mut best, mut second) = ((f64::INFINITY, 0), f64::INFINITY);
            for (c, centre) in centres.rows().enumerate() {
                let d = squared_distance(row, centre);
                if d < best.0 {
                    second = best.0;
                    best = (d, c);
                } else if d < second {
                    second = d;
                }
            }
            tally.distances += centres.len();
            tally.changed |= best.1 != own;
            own = best.1;
            *p = Known {
                label: own as u32,
                upper: best.0.sqrt(),
                lower: second.sqrt(),
            };
        }
        tally.counts[own] += 1;
        for (sum, value) in tally.sums[own * dims..][..dims].iter_mut().zip(row) {
            *sum += value;
        }
    }
    tally
}
```

**DBSCAN on a k-d tree.** The points are sorted into the order of the tree, so that a leaf is one stretch of memory. The search asks for the neighbours of one point at a time and forgets them again: the memory grows with n, not with the number of neighbours.

```rust
//! DBSCAN (Ester, Kriegel, Sander and Xu, 1996) with a k-d tree for the neighbours.

use crate::{Points, squared_distance};

const LEAF: usize = 16;

/// The points sorted so that every node of the tree is a range of positions: a node splits at
/// its middle position, on the coordinate with the widest spread.
pub struct KdTree {
    sorted: Points,
    order: Vec<u32>,
    /// For a node with the middle position m: the coordinate and the value that split it.
    splits: Vec<(u32, f64)>,
}

impl KdTree {
    pub fn new(x: &Points) -> Self {
        let mut order: Vec<u32> = (0..x.len() as u32).collect();
        let mut splits = vec![(0, 0.0); x.len()];
        split(x, &mut order, &mut splits);
        let data = order
            .iter()
            .flat_map(|&i| x.row(i as usize))
            .copied()
            .collect();
        Self {
            sorted: Points::new(data, x.dims),
            order,
            splits,
        }
    }

    /// Adds the points within the distance `eps` of `q` to `found`.
    pub fn within(&self, q: &[f64], eps: f64, found: &mut Vec<u32>) {
        self.search(0, self.order.len(), q, eps * eps, found);
    }

    fn search(&self, from: usize, to: usize, q: &[f64], eps2: f64, found: &mut Vec<u32>) {
        if to - from <= LEAF {
            let near = (from..to).filter(|&i| squared_distance(self.sorted.row(i), q) <= eps2);
            found.extend(near.map(|i| self.order[i]));
            return;
        }
        let middle = from.midpoint(to);
        let (coordinate, value) = self.splits[middle];
        let side = q[coordinate as usize] - value;
        if side <= 0.0 || side * side <= eps2 {
            self.search(from, middle, q, eps2, found);
        }
        if side >= 0.0 || side * side <= eps2 {
            self.search(middle, to, q, eps2, found);
        }
    }
}

fn split(x: &Points, order: &mut [u32], splits: &mut [(u32, f64)]) {
    if order.len() <= LEAF {
        return;
    }
    let spread = |c: usize| {
        let values = order.iter().map(|&i| x.row(i as usize)[c]);
        let (low, high) = values.fold((f64::INFINITY, f64::NEG_INFINITY), |(l, h), v| {
            (l.min(v), h.max(v))
        });
        high - low
    };
    let c = (0..x.dims)
        .max_by(|&a, &b| spread(a).total_cmp(&spread(b)))
        .expect("a coordinate");
    let value = |i: u32| x.row(i as usize)[c];
    let middle = order.len() / 2;
    order.select_nth_unstable_by(middle, |&a, &b| value(a).total_cmp(&value(b)));
    splits[middle] = (c as u32, value(order[middle]));
    let ((left, right), (left_splits, right_splits)) =
        (order.split_at_mut(middle), splits.split_at_mut(middle));
    split(x, left, left_splits);
    split(x, right, right_splits);
}

/// The cluster of every point, or None for noise, and whether it is a core point: one with at
/// least `min_points` points within `eps`, itself included.
pub fn dbscan(x: &Points, eps: f64, min_points: usize) -> (Vec<Option<u32>>, Vec<bool>) {
    let tree = KdTree::new(x);
    let (mut labels, mut core) = (vec![None; x.len()], vec![false; x.len()]);
    let mut seen = vec![false; x.len()];
    let (mut found, mut stack, mut clusters) = (Vec::new(), Vec::new(), 0);
    for start in 0..x.len() as u32 {
        stack.push(start);
        while let Some(i) = stack.pop().map(|i| i as usize) {
            if std::mem::replace(&mut seen[i], true) {
                continue;
            }
            found.clear();
            tree.within(x.row(i), eps, &mut found);
            core[i] = found.len() >= min_points;
            if core[i] {
                labels[i] = Some(clusters);
                for &j in &found {
                    if labels[j as usize].is_none() {
                        labels[j as usize] = Some(clusters);
                        stack.push(j);
                    }
                }
            }
        }
        clusters += u32::from(core[start as usize] && labels[start as usize] == Some(clusters));
    }
    (labels, core)
}
```

**One chain, two kinds of clusters.** The nearest-neighbour chain only asks for distances and merges, so it is written once, for a trait. `Table` answers from a table of all pairs and works for four linkages. `Means` answers from the means and sizes of the clusters, which is all that Ward’s distance needs: memory for n points instead of n²/2 numbers. The last part finds a minimum spanning tree, which is single linkage, in the same small memory.

```rust
//! Hierarchical clustering by the nearest-neighbour chain: from a table of distances for four
//! linkages, or from the means of the clusters for Ward's; and single linkage by way of the
//! minimum spanning tree.

use crate::{Points, squared_distance};

/// What the chain works on: numbered clusters that have distances and can be merged.
trait Clusters {
    fn distance(&self, a: usize, b: usize) -> f64;
    /// Puts the union of `a` and `b` in the place of `b`; `others` are all the other clusters.
    fn merge(&mut self, a: usize, b: usize, others: impl Iterator<Item = usize>);
}

/// Two clusters become one: 0 to n - 1 are the points, n + t is the result of merge t.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Merge {
    pub clusters: (usize, usize),
    pub height: f64,
    pub size: usize,
}

/// Goes from a cluster to its nearest one, to the nearest of that, and so on until two are each
/// other's nearest; merges them and goes on from the cluster before them.
fn chain(mut clusters: impl Clusters, n: usize) -> Vec<(usize, usize, f64)> {
    let mut alive: Vec<usize> = (0..n).collect();
    let mut chain: Vec<usize> = Vec::new();
    let mut merges = Vec::with_capacity(n.saturating_sub(1));
    while alive.len() > 1 {
        if chain.is_empty() {
            chain.push(alive[0]);
        }
        let a = chain[chain.len() - 1];
        let before = chain.len().checked_sub(2).map(|i| chain[i]);
        // On a tie the previous cluster of the chain wins, so that the chain ends.
        let mut best = before.map_or((f64::INFINITY, a), |b| (clusters.distance(a, b), b));
        for &c in alive.iter().filter(|&&c| c != a) {
            let distance = clusters.distance(a, c);
            if distance < best.0 {
                best = (distance, c);
            }
        }
        let (height, b) = best;
        if before == Some(b) {
            chain.truncate(chain.len() - 2);
            merges.push((a, b, height));
            alive.remove(alive.binary_search(&a).expect("a is alive"));
            clusters.merge(a, b, alive.iter().copied().filter(|&c| c != b));
        } else {
            chain.push(b);
        }
    }
    merges
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Linkage {
    Single,
    Complete,
    Average,
    Ward,
}

/// The distance of every pair once, row by row above the diagonal; squared for Ward's linkage.
struct Table {
    data: Vec<f64>,
    size: Vec<f64>,
    linkage: Linkage,
}

impl Table {
    fn at(&self, a: usize, b: usize) -> usize {
        let (i, j) = (a.min(b), a.max(b));
        i * (2 * self.size.len() - i - 1) / 2 + j - i - 1
    }
}

impl Clusters for Table {
    fn distance(&self, a: usize, b: usize) -> f64 {
        self.data[self.at(a, b)]
    }

    /// The update of Lance and Williams (1967).
    fn merge(&mut self, a: usize, b: usize, others: impl Iterator<Item = usize>) {
        let (na, nb, height) = (self.size[a], self.size[b], self.distance(a, b));
        for c in others {
            let (da, db, nc) = (self.distance(a, c), self.distance(b, c), self.size[c]);
            let at = self.at(b, c);
            self.data[at] = match self.linkage {
                Linkage::Single => da.min(db),
                Linkage::Complete => da.max(db),
                Linkage::Average => (na * da + nb * db) / (na + nb),
                Linkage::Ward => ((na + nc) * da + (nb + nc) * db - nc * height) / (na + nb + nc),
            };
        }
        self.size[b] += na;
    }
}

/// The means and sizes of the clusters: all that Ward's linkage needs.
struct Means {
    centres: Points,
    size: Vec<f64>,
}

impl Clusters for Means {
    fn distance(&self, a: usize, b: usize) -> f64 {
        let weight = self.size[a] * self.size[b] / (self.size[a] + self.size[b]);
        2.0 * weight * squared_distance(self.centres.row(a), self.centres.row(b))
    }

    fn merge(&mut self, a: usize, b: usize, _: impl Iterator<Item = usize>) {
        let (na, nb, dims) = (self.size[a], self.size[b], self.centres.dims);
        for j in 0..dims {
            let mean = (na * self.centres.data[a * dims + j]
                + nb * self.centres.data[b * dims + j])
                / (na + nb);
            self.centres.data[b * dims + j] = mean;
        }
        self.size[b] += na;
    }
}

/// All n - 1 merges, lowest first, from a table of n (n - 1) / 2 distances.
pub fn cluster(x: &Points, linkage: Linkage) -> Vec<Merge> {
    let n = x.len();
    let squared =
        (0..n).flat_map(|i| (i + 1..n).map(move |j| squared_distance(x.row(i), x.row(j))));
    if linkage == Linkage::Ward {
        let table = Table {
            data: squared.collect(),
            size: vec![1.0; n],
            linkage,
        };
        return roots(chain(table, n));
    }
    let table = Table {
        data: squared.map(f64::sqrt).collect(),
        size: vec![1.0; n],
        linkage,
    };
    dendrogram(chain(table, n))
}

/// Ward's linkage without the table: memory for n means, not for n squared distances.
pub fn ward(x: &Points) -> Vec<Merge> {
    roots(chain(
        Means {
            centres: x.clone(),
            size: vec![1.0; x.len()],
        },
        x.len(),
    ))
}

fn roots(merges: Vec<(usize, usize, f64)>) -> Vec<Merge> {
    dendrogram(
        merges
            .into_iter()
            .map(|(a, b, squared)| (a, b, squared.sqrt()))
            .collect(),
    )
}

/// Prim's algorithm: the edges of a minimum spanning tree, which are the merges of single
/// linkage. Grows a tree from point 0, always by the shortest edge that leaves it.
pub fn spanning_tree(x: &Points) -> Vec<(usize, usize, f64)> {
    let mut rows = x.data[x.dims..].to_vec();
    let mut left: Vec<(f64, usize, usize)> = (1..x.len()).map(|i| (f64::INFINITY, 0, i)).collect();
    let mut edges = Vec::with_capacity(left.len());
    let mut new = 0;
    while !left.is_empty() {
        let mut best = (f64::INFINITY, 0);
        for (at, (row, (nearest, via, _))) in rows.chunks_exact(x.dims).zip(&mut left).enumerate() {
            let distance = squared_distance(x.row(new), row);
            if distance < *nearest {
                (*nearest, *via) = (distance, new);
            }
            if *nearest < best.0 {
                best = (*nearest, at);
            }
        }
        let (squared, via, i) = left.swap_remove(best.1);
        rows.copy_within(left.len() * x.dims.., best.1 * x.dims);
        rows.truncate(left.len() * x.dims);
        edges.push((via, i, squared.sqrt()));
        new = i;
    }
    edges
}

/// Sorts merges of points by height and gives the clusters their numbers.
pub fn dendrogram(mut merges: Vec<(usize, usize, f64)>) -> Vec<Merge> {
    merges.sort_by(|a, b| a.2.total_cmp(&b.2));
    let n = merges.len() + 1;
    let mut parent: Vec<usize> = (0..2 * n).collect();
    let mut sizes = vec![1; n];
    let number = |(a, b, height)| {
        let (a, b) = (root(&mut parent, a), root(&mut parent, b));
        (parent[a], parent[b]) = (sizes.len(), sizes.len());
        let size = sizes[a] + sizes[b];
        sizes.push(size);
        Merge {
            clusters: (a.min(b), a.max(b)),
            height,
            size,
        }
    };
    merges.into_iter().map(number).collect()
}

/// The k clusters that are left before the last k - 1 merges, numbered by their first point.
pub fn cut(merges: &[Merge], k: usize) -> Vec<u32> {
    let n = merges.len() + 1;
    let mut parent: Vec<usize> = (0..2 * n).collect();
    for (t, merge) in merges[..n - k].iter().enumerate() {
        (parent[merge.clusters.0], parent[merge.clusters.1]) = (n + t, n + t);
    }
    let (mut number, mut next) = (vec![None; 2 * n], 0..);
    let mut label =
        |i| *number[root(&mut parent, i)].get_or_insert_with(|| next.next().expect("enough"));
    (0..n).map(&mut label).collect()
}

fn root(parent: &mut [usize], mut i: usize) -> usize {
    while parent[i] != i {
        parent[i] = parent[parent[i]];
        i = parent[i];
    }
    i
}
```

### Tests

Seven tests of the public interface: the worked example comes out as by hand; from the same start, all 1,797 digits get scikit-learn’s cluster and the cost agrees to 10⁻⁵; on 20 random data sets, k-means with and without bounds, and with one or three threads, takes the same rounds to the same clusters; the k-d tree finds the same neighbours as a search through all points, in one to five dimensions; DBSCAN gives scikit-learn’s labels and core points on the moons; the four linkages have SciPy’s heights on the penguins; and Ward’s merge costs add up to the total sum of squares, from the table and from the means alike, while the spanning tree has the heights of single linkage.

```text
running 7 tests
test dbscan_matches_scikit_learn_on_two_moons ... ok
test linkages_match_scipy_on_the_penguins ... ok
test kmeans_matches_scikit_learn_on_the_digits ... ok
test the_tree_finds_every_neighbour ... ok
test the_worked_example_comes_out_as_by_hand ... ok
test trees_keep_what_they_must ... ok
test the_bounds_change_nothing_but_the_work ... ok

test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.39s
```

### What the Rust runs show

**k-means on 200,000 points,** 16 features, k = 64, all programs from the same k-means++ start; ranges over four runs:

| Program | Distances computed | One thread | Two threads |
| --- | --- | --- | --- |
| `clusters-rs`, every distance | 100% | 5.26–7.97 s | 3.85–5.47 s |
| `clusters-rs`, with bounds | 17.0% | 1.46–1.74 s | 0.75–0.97 s |
| linfa-clustering, Lloyd |  |  | 6.14–7.18 s |
| linfa-clustering, Hamerly |  |  | 1.29–1.67 s |
| scikit-learn, Lloyd | 100% |  | 0.89–1.21 s |

- **The bounds make k-means about four times faster** and change nothing else: the same 56 rounds and the same cost as scikit-learn. Five of six distances were never needed.
- **scikit-learn computes every distance and is almost as fast,** because it does so as one large matrix product with vector instructions. A plain double loop, ours or linfa’s, is several times slower.

**Density methods** on points in the plane, eps = 0.4 and at least 10 points for DBSCAN, clusters of at least 50 points for HDBSCAN:

| Program | 10,000 points | 30,000 points | 100,000 points |
| --- | --- | --- | --- |
| DBSCAN, `clusters-rs`, one thread | 0.007–0.012 s | 0.026–0.042 s | 0.087–0.143 s |
| DBSCAN, linfa-clustering | 0.023–0.032 s | 0.080–0.120 s | 0.325–0.404 s |
| DBSCAN, petal-clustering | 0.027–0.040 s | 0.088–0.116 s | 0.352–0.399 s |
| HDBSCAN, petal-clustering | 0.21–0.26 s | 0.95–1.06 s | 5.48–5.76 s |
| HDBSCAN, hdbscan crate | 0.71–0.89 s | 6.97–7.80 s | — |

- **petal-clustering’s HDBSCAN does not depend on the order of the rows.** It merges all pairs at the same distance in one step, where scikit-learn and the hdbscan crate take them one after the other. On the moons with clusters of at least 5 points, 20 shuffles of the rows gave petal-clustering the same answer every time; the hdbscan crate agreed with itself only to 0.980 in the worst case.
- **petal-clustering’s DBSCAN loses some core points.** After an earlier cluster has taken its border points, a small cluster can be left with fewer than `min_samples` points; the crate then drops it and calls its points noise, core points included (30 of the 67,195 core points at n = 100,000). By the definition of DBSCAN, a core point is never noise. linfa-clustering gives exactly the labels of `clusters-rs` and scikit-learn.

**Ward’s linkage:**

| Program | 10,000 points | 20,000 points | 100,000 points |
| --- | --- | --- | --- |
| kodama, table | 1.94–2.42 s | 8.75–9.49 s | table of 40 GB |
| `clusters-rs`, table | 2.03–3.34 s | 11.7–14.8 s | table of 40 GB |
| `clusters-rs`, from the means | 0.63–0.93 s | 2.62–3.29 s | 62.2–73.0 s |

kodama has SciPy’s heights to rounding for all four linkages. Working from the means is faster as well as smaller in the plane, because two coordinates are cheaper to read than a distance from a table that does not fit into the cache. With hundreds of features the table would win on time.

**Two defects in linfa-clustering 0.9.0,** both easy to avoid once known:

- **`KMeans::cluster_count()` can belong to another run.** With several runs of Lloyd’s algorithm, the model keeps the centres of the best run but the cluster sizes of the last one. On the digits with five runs, the sizes were off by more than 20 images for 19 of 20 seeds. Count the predicted labels yourself, or use the Hamerly algorithm, which keeps both from the best run.
- **`n_runs` of the Gaussian mixture does not restart.** The documentation promises that many initializations; the code initializes once, before the loop, and every run continues from the last. From random starting shares, one run found the best solution for 15 of 20 seeds, and 10 runs found it for exactly the same 15. Loop over the seeds yourself and compare the likelihoods.

Both came to light by reading the source, and the runs above confirm them. linfa’s development version still had both on December 22, 2026, and a search of its issue tracker that day found no report of either.

## [L4] Theory and proofs

Six results about what clustering can promise. Each one comes with an experiment; the scripts are in the [code bundle](code/).

### 1. The best clustering is hard to find, a good start is not

Finding the partition with the lowest k-means cost is NP-hard when the number of features is part of the input, even for two clusters (Aloise, Deshpande, Hansen and Popat, 2009). On a line it is easy (exercise 10). Lloyd’s algorithm alone promises nothing: its local optimum can be worse than the best one by any factor (exercise 11).

k-means++ comes with a guarantee, on average over its random choices, before Lloyd’s algorithm has even started. Three bounds on its cost, relative to the best possible cost, with their values for k = 25:

| Result | Bound | k = 25 |
| --- | --- | --- |
| Arthur and Vassilvitskii (2007) | 8 (ln k + 2) | 41.8 |
| Makarychev, Reddy and Shan (2020) | 5 (ln k + 2) | 26.1 |
| Reddy (preprint, November 2026): the exact worst case for k ≥ 19 | 2 (1 + 1/2 + … + 1/(k − 1)) + 2 ≈ 2 ln k + 3.15 | 9.55 |

`seeding.py` puts 25 round groups of 40 points on a 5 × 5 grid and starts 500 times in each way. Costs are relative to the cost of the true groups; the spread is the standard deviation of a group, on a grid with spacing 1.

| Spread | Start | Cost at the start | After Lloyd | Finds all 25 groups |
| --- | --- | --- | --- | --- |
| 0.05 | Random points | 69.64 | 17.32 | 0.0% |
| 0.05 | k-means++ | 6.37 | 3.20 | 52.4% |
| 0.05 | Greedy, 5 tries | 1.95 | 1.01 | 99.8% |
| 0.2 | [Random points](../../part-00-orientation/02-what-ai-is.md) | 4.55 | 1.53 | 0.6% |
| 0.2 | [k-means++](../../part-00-orientation/02-what-ai-is.md) | 2.60 | 1.34 | 5.2% |
| 0.2 | [Greedy, 5 tries](../../part-00-orientation/02-what-ai-is.md) | 1.80 | 1.12 | 45.4% |

The better separated the groups are, the more the start matters, because a centre cannot cross an empty space. Twenty-five random points fall into 25 different groups with probability 25!/25²⁵, about 1 in 6 billion.

What does the best clustering mean when there are no groups? As n grows, its centres converge to the k points that represent the underlying distribution with the smallest expected squared distance (Pollard, 1981). So k-means always estimates something: a good set of representatives. Whether they stand for groups is another question.

### 2. EM is as fast as the groups are visible

Derivation 3 shows that the likelihood never falls. Under regularity conditions, the limit points of EM are stationary points of the likelihood (Wu, 1983), usually a local maximum. Near the limit, each round multiplies the error by a constant. Dempster, Laird and Rubin (1977) found it: the largest eigenvalue of

```math
I - \mathcal{I}_{\text{complete}}^{-1} \, \mathcal{I}_{\text{observed}}
```

where the two matrices are the information about the parameters if the group of every point were known, and if it is not. It is the largest share of information that is missing because the groups are hidden. `em_rate.py` computes it for two normal distributions with variance 1 and equal weights, from 5,000 points, and compares it with the ratio of errors that it measures:

| Distance of the means | Missing information | Error after / before a round | Rounds until the error is 1/1,000 |
| --- | --- | --- | --- |
| 6 | 0.1579 | 0.1579 | 3 |
| 4 | 0.7218 | 0.7218 | 15 |
| 3 | 0.9290 | 0.9290 | 37 |
| 2.5 | [0.9757](../../part-02-programming-and-tools/05-visualization.md) | 0.9757 | 176 |
| 2 | 0.9941 | 0.9941 | 914 |

Prediction and measurement agree in all four digits. The practical side: when groups overlap, EM crawls, and a loose tolerance stops it long before it has arrived.

### 3. The likelihood of a mixture has no maximum

Put the mean of one component exactly on a data point and let its variance shrink. The density at that point grows without limit, while the other component keeps the density of all other points above zero. For the seven points of the worked example, with one component on the point 11, the log-likelihood is −26.80 for a standard deviation of 1, then −24.61, −22.31 and −20.01 for 0.1, 0.01 and 0.001: another ln 10 = 2.30 for every factor of ten, for ever. What EM should find is a good local maximum, not the top. The defences are a small ridge on the covariances (scikit-learn’s `reg_covar`), covariances shared between components, and several starts.

### 4. No method has everything

Kleinberg (2002) wrote down three properties that seem harmless for a function that turns distances into a partition:

- **Scale invariance:** multiplying all distances by the same number changes nothing.
- **Richness:** every partition is the answer for some distances.
- **Consistency:** if points of the same cluster move closer together and points of different clusters move farther apart, the answer stays.

He proved that no function has all three. Any two can be had: single linkage stopped at k clusters gives up richness; stopped at a fixed distance it gives up scale invariance; stopped at a fixed fraction of the largest distance, consistency. k-means fails consistency even with k fixed. `consistency.py` shows it on seven points and checks all 63 ways to split them in two. A to F are at distance 1 from each other and G is at distance 1.1 from all six; then A, B, C move together, and so do D, E, F:

```text
The best split into two clusters for k-means, among all 63
   before  ABCDEF + G   cost 2.5000   (ABCDEF + G: 2.5000)
   after   ABCG + DEF   cost 0.9077   (ABCDEF + G: 1.5001)
Single linkage, two clusters
   before  ABCDEF + G
   after   ABCDEF + G
```

The points of the big cluster only moved closer together, and k-means broke it up, because two tight clumps now invite two centres. One can well argue that k-means is right and the axiom too strict. The theorem is best read as advice: a method has to give something up, so know what yours gives up. The trouble also comes from asking for a single partition. A preprint of September 2026 shows that many hierarchical methods satisfy versions of all three properties at once, because they return a tree (Kuroda, Dreveton, Grossglauser and Thiran).

### 5. Useless features bury the groups

Take two equally large groups with means +μ and −μ and noise of variance 1 in each of p features. Only one direction tells the groups apart; with s = ‖μ‖² fixed, every further feature adds only noise. Split n points by the sign of their first principal component. When n and p grow with the ratio γ = p/n, random matrix theory (Benaych-Georges and Nadakuditi, 2012) gives the angle between that component and the true direction, and from it the share of points on the wrong side:

```math
\text{error} \to \Phi\!\left( -\sqrt{\frac{s^2 - \gamma}{s + \gamma}} \right) \;\; \text{if } \gamma \lt s^2, \qquad \text{error} \to \tfrac12 \;\; \text{if } \gamma \ge s^2
```

The loss is gradual up to γ = s² and total beyond it. With s = 2 and n = 400, someone who knows the two means makes 7.9% errors at any p, and the groups vanish at 1,600 features.

![Useless features hide the same two groups, first gradually, then completely. high_dimension.csv and high_dimension_curve.csv from high_dimension.py · 400 points in two groups 2.83 noise standard deviations apart · means of 20 data sets](images/4-useless-features-hide-the-same-two.png)

*high\_dimension.csv and high\_dimension\_curve.csv from high\_dimension.py · 400 points in two groups 2.83 noise standard deviations apart · means of 20 data sets*

- **The first component follows the theory:** 11.7% errors at 200 features (predicted 11.8%), 25.1% at 800 (24.0%). At the edge itself, 400 points are not yet “large n”: 37% instead of 50%.
- **k-means on all features does worse than it needs to.** At 400 features it makes 29.9% errors, against 15.2% for the first component. Started from the split of that component, it makes 15.1%. The cost function is fine; twenty k-means++ starts do not find its best value.
- **Ward’s linkage is hurt first:** 25.9% at 100 features. Its earliest merges look at single pairs of points, whose distances are almost all noise.

Reducing the features before clustering (12.11) is therefore not a matter of speed alone.

### 6. Tests between clusters mislead

Draw 60 points from one normal distribution in the plane. There are no groups. Let Ward’s method make three clusters, and test whether two of them have the same mean, along the line that joins them. In 1,000 repetitions (`double_dipping.py`):

| Test at the 5% level | Rejects | Median p-value |
| --- | --- | --- |
| t-test on the same points | 100.0% | 7 × 10⁻¹¹ |
| t-test on 60 new points, each put into the cluster with the nearest mean | 100.0% | 3 × 10⁻¹⁰ |
| Selective p-value | 4.2% | 0.5 |

New data do not help. The clusters are regions, cut so that they differ in exactly the direction that is tested, and points on two sides of a cut have different means even in shapeless noise. Gao, Bien and Witten (2024) ask a better question: among all data sets that would have led to these two clusters, how often is the difference at least as large as the one seen? Moving the clusters apart or together along the line that joins their means, with everything else fixed, gives data sets with a new distance φ between the means, and

```math
p = P\bigl( \varphi \ge \lVert \bar x_A - \bar x_B \rVert \;\big|\; \text{clustering the moved data gives } A \text{ and } B \text{ again} \bigr)
```

where, without the condition, φ is σ√(1/a + 1/b) times a chi variable with as many degrees of freedom as there are features. They compute the condition exactly for several linkages; `double_dipping.py` does it by brute force, with 200 moved data sets for each p-value. The 4.2% are what a 5% test should give. The price: σ must be known or estimated, and the test has little power when a cluster boundary is close.

## [L4] At scale and in production

Three questions decide what is possible: how the time grows with n, what has to fit into memory, and how many features there are. `timings.py`, `hdbscan_libraries.py` and the two crates measure them. Ranges are over four runs on a machine with two cores.

| Method | Time | Memory beyond the data |
| --- | --- | --- |
| k-means | n · k · p per round | k centres |
| Gaussian mixture, full covariances | n · k · p² per round | n · k shares, k matrices |
| DBSCAN with a k-d tree | About n log n for few features and a small radius, n² at worst | The lists of neighbours, or almost nothing |
| HDBSCAN | n² in scikit-learn; far less with better tree building and few features | A few numbers per point |
| Linkage from a table | n² | n²/2 distances: 1.6 GB at 20,000 points, 40 GB at 100,000 |
| Ward’s linkage from the means | n² · p | Almost nothing |

The worst case of DBSCAN was long overlooked and set off a debate worth reading (Gan and Tao, 2015; Schubert et al., 2017): no index saves it when the radius is large or the features are many.

### Growth with the number of points

![Methods that compare all pairs need a minute for 100,000 points; the others go on. fit_times.csv from runs/fit_times.py · 20 groups in the plane plus a tenth of noise · fastest of the four runs](images/5-methods-that-compare-all-pairs-need.png)

*fit\_times.csv from runs/fit\_times.py · 20 groups in the plane plus a tenth of noise · fastest of the four runs*

- **k-means and DBSCAN handle a million points in the plane.** scikit-learn needs 0.66–1.13 s for k-means with 20 centres and 7.7–9.7 s for DBSCAN; `clusters-rs` runs DBSCAN in 1.2–1.7 s on one thread.
- **Comparing all pairs costs n².** From 10,000 to 100,000 points, scikit-learn’s HDBSCAN goes from 0.56–0.89 s to 60–64 s.
- **Ward’s linkage first hits the wall of memory.** scikit-learn takes 12.4–14.9 s for 20,000 points, with a table of 1.6 GB. From the means, `clusters-rs` reaches 100,000 points in 62–73 s and a few megabytes.

### The same method, a different library

HDBSCAN on the same points, clusters of at least 50:

| Implementation | 30,000 points | 100,000 points | Agreement with scikit-learn |
| --- | --- | --- | --- |
| scikit-learn 1.10 | 4.7–6.4 s | 60–64 s | 1 |
| hdbscan 0.8.44, defaults | 2.3–3.4 s | 2.5–3.2 s | 0.667 |
| hdbscan 0.8.44, `approx_min_span_tree=False` | 0.56–0.75 s | 2.2–3.2 s | 1.000 |
| fast\_hdbscan 0.3.4 | 0.25–0.38 s | 1.2–1.3 s | 1.000 |
| petal-clustering 0.14.0, Rust | 0.95–1.06 s | 5.5–5.8 s |  |

The agreement is the adjusted Rand index at 30,000 points. Two things to remember. The Python package hdbscan builds an approximate spanning tree by default; here that changed the clusters a lot and saved no time, so switch it off. And its `min_samples`, like that of fast\_hdbscan, does not count the point itself: 49 there is 50 in scikit-learn. fast\_hdbscan compiles itself on its first use, which takes several seconds, and is quick from then on.

### Faster k-means

The Rust section skips distances and keeps the result. Two other ways change the result a little. On the same 200,000 points with k = 64, scikit-learn’s `MiniBatchKMeans` ends 0.3% above Lloyd’s cost and takes about as long (0.76–0.87 s against 0.89–1.21 s): at this size the full algorithm is already cheap. Its real use is `partial_fit`, for data that arrive in pieces or do not fit into memory.

The second way is new. **e-means** (Bessa et al., November 2026), in FAISS 1.16, also works through mini-batches, with an exponential moving average for the centres, and moves a centre that is hardly needed into a large cluster that should be split. Its authors claim a better result than Lloyd’s algorithm in a tenth of the passes. `emeans.py` tests the claim on our points, with five seeds and one k-means++ start each for Lloyd:

| k | Method | Passes | Seconds | Cost above the best found |
| --- | --- | --- | --- | --- |
| 64 | Lloyd, to the end | 45.6 | 0.71–1.21 | 1.9–3.0% |
| 64 | Lloyd, 5 rounds | 5 | 0.25–0.26 | 4.2–5.5% |
| 64 | e-means | 5 | 0.48–0.72 | 0.0% |
| 1,000 | Lloyd, to the end | 144.6 | 27–49 | 0.20–0.27% |
| 1,000 | Lloyd, 5 rounds | 5 | 4.0–5.4 | 1.8–1.9% |
| 1,000 | e-means | 5 | 2.5–3.7 | 0.00–0.07% |

On these data the claim holds: five passes of e-means beat every complete run of Lloyd’s algorithm, and with 1,000 centres in about a tenth of the time. One synthetic data set does not prove much, but it is a good reason to try it on yours.

### More features

The k-d trees behind DBSCAN and HDBSCAN lose their power as features are added. Time to find the 10 nearest of 100,000 normally distributed points, for 1,000 of them:

| Features | k-d tree | Comparing with all points |
| --- | --- | --- |
| 2 | 3–5 ms | 90–152 ms |
| 4 | 9–14 ms | 106–155 ms |
| 8 | 98–164 ms | 98–157 ms |
| 16 | 1.9–2.6 s | 148–176 ms |
| 32 | 4.2–6.9 s | 192–207 ms |

At 8 features the tree has no advantage left, and at 16 it is more than ten times slower than brute force, because the search has to open almost every leaf.

### Memory: a radius that kills the process

scikit-learn’s DBSCAN first collects the neighbours of all points. For 100,000 points in the plane, a sensible radius of 0.4 gives 16 neighbours per point, 13 MB in all. With 6.4 it is 3,048 per point and 2.4 GB, with 25.6 it is 14 GB. A radius guessed too large does not return a bad clustering; it returns nothing. Try the radius on a sample first, or use an implementation that asks for the neighbours of one point at a time.

### When the data are too large

- **Fit on a sample, assign the rest.** The centres of k-means need only some hundred points each. FAISS trains on at most 256 points per centre by default.
- **Two steps.** Reduce the data to a few thousand centres with k-means, then run linkage or HDBSCAN on the centres, with their sizes as weights where the method allows it.
- **More machines.** The two steps of Lloyd’s algorithm are sums over points, so each machine can sum its own. The start is harder to share out: k-means|| (Bahmani et al., 2012) draws many candidate centres in each of a few passes and then clusters the candidates.

### Serving

A fitted k-means model is a scaler and k centres, small enough for a configuration file. scikit-learn assigned 200,000 new points to 64 centres in 14–22 ms, about 0.1 microseconds each. A mixture adds a matrix for each component. DBSCAN, HDBSCAN and linkage leave no model behind: keep the core points with their labels and an index over them, or train a classifier on the labels (exercise 14).

## [L5] Architecture and trade-offs

Clustering projects rarely fail in the algorithm. They fail before it, when nobody has said what the groups are for, and after it, when the groups change every month and nobody knows which segment 3 is.

### Should you cluster at all?

| What you want | Better than clustering |
| --- | --- |
| To predict a class that is known for some cases | A classifier, or a semi-supervised method |
| To split customers by one number, such as yearly spending | Fixed bands: everyone understands them, and they never move by themselves |
| To treat each person individually | Nearest neighbours or a recommender system (12.14); groups only blur |
| To find the few strange cases | Anomaly detection (12.15); the noise of DBSCAN is a first hint |
| To explore, to summarize, to compress, to plan for a handful of groups | Clustering |

### Which method?

| Situation | Choose | Why |
| --- | --- | --- |
| k is given or free to choose, groups roughly round, any number of points | k-means with at least 10 starts | Fast, one centre per group to look at, new points are trivial |
| Groups overlap, or are stretched; a share per group is useful | Gaussian mixture | Learns shapes and sizes, gives probabilities, BIC for the number |
| Several levels are wanted, or k is not known, up to some 20,000 points | Ward or average linkage | One run gives every k, and a tree to discuss |
| Any shape, much noise, few features | HDBSCAN; DBSCAN if a radius has a meaning, such as 50 metres | Finds the number of groups and leaves the rest alone |
| Hundreds of features or embeddings | Reduce first (12.11), then any of the above | Theory, result 5 |
| Only similarities, or a graph | Average linkage; spectral clustering or community detection | They need no coordinates |
| Categories, or mixed types | A suitable distance with average linkage, or a mixture for categories | Euclidean distances on codes mean nothing |
| Millions of points and thousands of cells | A specialized k-means, such as the one in FAISS | The assignment step is a search problem |

### Which library?

| Need | Python | Rust |
| --- | --- | --- |
| k-means | scikit-learn; FAISS for very many vectors or a GPU | linfa-clustering with `KMeansAlgorithm::Hamerly`, or the 200 lines of `clusters-rs` |
| Gaussian mixture | scikit-learn | linfa-clustering, with your own loop over seeds |
| HDBSCAN | fast\_hdbscan from some 10,000 points on, scikit-learn below; hdbscan with `approx_min_span_tree=False` | petal-clustering |
| DBSCAN | scikit-learn, while the lists of neighbours fit into memory | linfa-clustering, or `clusters-rs` |
| Linkage | SciPy | kodama; `clusters-rs` for Ward beyond the size of a table |

### Decisions around the model

- **Assign or refit?** Assigning new data to fixed centres keeps the segments comparable; refitting follows the world. Do the first every day and the second on purpose: when monitoring says so, with matched numbers, and with a report of who moves.
- **New points without centres.** Trees and density methods have no rule for new points. Two that work: the nearest core point within the radius (99.7% right in exercise 14), or a classifier trained on the cluster labels. Test the rule on held-out data before relying on it.
- **Names and owners.** A segment needs a name, a one-line definition, typical members and an owner. Store them with the version of the model; never let a report depend on the bare number.
- **How many?** The organization decides as much as the data. Five segments that a team can act on beat nine that a criterion prefers.
- **Proof of value.** The question is not whether the clusters are real but whether acting on them helps. That takes an experiment (12.16), with the segments fixed in advance.

### Running it

- **Save the whole path:** features, logarithms, means and deviations for the scaling, centres, seed, library versions, and the date of the data.
- **Monitor** the share of each segment, the mean distance of new points to their own centre, and the share of points almost halfway between two centres or called noise. These move before anyone complains.
- **Expect the numbers to change** after an upgrade. Compare clusterings with the adjusted Rand index in a test, with a threshold, rather than label by label.
- **Look at who is in a segment.** Places, first names or shopping hours can stand in for origin or religion. Check the make-up of segments that decide what people are offered, and set a minimum size below which no segment is reported, because a cluster of three is a description of three persons.

## [L6] Frontier

Clustering is an old subject with new work to do. Embeddings have made k-means part of the infrastructure of search, language models have become both a tool and a rival, and theory has started to say which clusterings can be trusted and which can be computed at all. Several results below are preprints from the last months of 2026; treat their numbers as claims of their authors.

### k-means as infrastructure

A vector database often stores its vectors in cells: run k-means, keep each vector with its nearest centre, and let a query look only into the cells whose centres are closest to it. The clusters need no meaning. They must be good cells, there may be tens of thousands of them, and the vectors have hundreds or thousands of dimensions, where the bounds of the Rust section save little because all distances look alike.

- **Look at fewer coordinates.** SuperKMeans (Kuffo, Hepkema and Boncz, arXiv, March 2026) computes distances block by block and drops a centre as soon as the first coordinates show that it cannot win. The authors report clustering a million vectors of 1,536 dimensions 7 times faster than FAISS on CPUs, and 4 times faster than cuVS on GPUs, with equal retrieval quality.
- **Make fewer passes.** e-means (Bessa et al., arXiv, November 2026), now part of FAISS, replaces Lloyd’s full passes by mini-batches with an exponential moving average made for this cost function. The authors report the same loss in about a tenth of the passes, and add a version with cells of nearly equal size. The claim held on this chapter’s data (At scale).

Clustering also trains networks. DeepCluster (Caron, Bojanowski, Joulin and Douze, 2018) alternates between k-means on a network’s features and training the network to predict the cluster numbers as if they were labels.

### Text: embeddings, and language models as judges

The standard way to group documents is a pipeline: embed them, reduce the dimensions, cluster with HDBSCAN, and describe each cluster by its typical words. BERTopic (Grootendorst, 2022) packages these steps. Language models can now take over parts of the work. In k-LLMmeans (Diaz-Rodriguez, ICLR 2026), a written summary of each cluster, embedded again, takes the place of the mean at some of the rounds; the centres can then be read.

Do such methods beat the old ones? A controlled benchmark (Zlámal, ITAT 2026) ran five methods guided by a language model and three classical ones on the same embeddings, with three data sets, three embedding models and five seeds. Against k-means, the usual baseline, several of the new methods often win. Against the best classical method of each setting, usually Ward’s linkage, only one of 45 combinations was clearly better, and the new methods needed 100 to 1,000 times as much time. The author’s advice is to spend on a better embedding model first. The wider lesson is that a weak baseline makes any method look good.

### Statistics after clustering

Selective inference (Theory, result 6) has been extended from hierarchical clustering to k-means (Chen and Witten, 2023) and to noise of unknown variance (Yun and Barber, arXiv, 2023). What users want is still missing: a clustering with a statement of uncertainty that a biologist or an analyst can read, valid for the method they used, on data that are not normal.

### What can be computed

Two groups in high dimensions are either impossible to find or easy to find (Theory, result 5). With many groups there is a zone in between. Even, Giraud and Verzelen (COLT 2024) give strong evidence that, when there are more features than points and enough clusters, some separations allow a perfect clustering in principle, by an exhaustive search, but not by any known fast algorithm: their proof rules out a large class of methods, those based on low-degree polynomials of the data.

For the worst case, the race for guarantees has sped up. The best factor that a polynomial-time algorithm promises for the k-means cost in Euclidean space stood at 5.912 in 2022 (Cohen-Addad, Esfandiari, Mirrokni and Narayanan) and at 4 + ε in 2026 (Byrka et al., arXiv, who credit the same factor to Charikar et al., STOC 2026). These algorithms are not used in practice, but they show how far k-means++ is from what is possible.

### Open questions

- Should clustering tools return trees or several levels by default, now that we know how much a single partition gives up?
- When does a language model add something to a clustering that a better embedding would not?
- How can the uncertainty of a clustering be reported so that people act on it?
- Is the zone between possible and computable real, or will a cleverer algorithm close it?

## Summary

### Key results

- Clustering groups similar points without labels. What counts as a group is built into the method: a common centre (k-means), a common source (Gaussian mixtures), small steps (linkage), or density (DBSCAN, HDBSCAN).
- Lloyd’s algorithm lowers the sum of squared distances until nothing changes and stops at a local optimum. k-means++ makes a good start likely and guarantees it on average; still use several starts.
- EM for a mixture alternates between shares and weighted averages. The likelihood never falls, because each round raises a lower bound that touches it; the speed is set by how much the hidden groups hide. k-means is the limit of components that shrink to points.
- Agglomerative clustering merges the two closest clusters again and again; the nearest-neighbour chain does it in about n² steps. Ward’s merge costs are increases of the k-means cost and add up to the total sum of squares.
- DBSCAN joins core points within a radius, and HDBSCAN looks at all radii at once through single linkage on the mutual reachability distance and keeps the most stable clusters.
- In practice, scale the features, let the use decide the number of groups, check that the groups come back on other data, and check them against something the method did not see.
- No method has every property one would like, useless features can make groups impossible to find, and tests between clusters on the features that made them prove nothing.
- k-means runs on millions of points in seconds; methods that compare all pairs need about a minute for 100,000 points, and a table of their distances needs 40 GB.

### Numbers from this chapter

| Result | Value | Source |
| --- | --- | --- |
| Worked example, k = 2 | Cost 76.75 from the centres 2 and 4, 52.75 from 2 and 22 | `worked_example.py` |
| Penguins and species, adjusted Rand index | k-means 0.321 in raw units, 0.799 standardized; Gaussian mixture 0.959 | `choosing.py`, `mixture.py` |
| Choice of k on the penguins | 2 (silhouette, Calinski–Harabasz, stability), 3 (BIC), 5 (gap); 6 fits species and sex best | `choosing.py` |
| Order of the rows and HDBSCAN | scikit-learn agrees with itself only to 0.942 after shuffling, with clusters of at least 5 points | `density.py` |
| Earthquakes | Silhouette 0.49 for k-means, 0.34 for the zones that DBSCAN finds | `earthquakes.py` |
| Aircraft segments after a refit | 83.9% of the labels change, 12.3% after matching the numbers | `segments.py` |
| 25 groups on a grid | All found from 0.0% of random starts, 52.4% of k-means++ starts and 99.8% of greedy starts | `seeding.py` |
| Speed of EM, means 3 standard deviations apart | Error × 0.9290 per round, predicted and measured | `em_rate.py` |
| 400 points, 400 features, two groups | Errors: k-means 29.9%, first principal component 15.2%, known means 7.9% | `high_dimension.py` |
| t-tests between clusters of noise | 100% rejected on the same and on new data; selective p-values 4.2% | `double_dipping.py` |
| k-means with Hamerly’s bounds | 17.0% of the distances, 1.46–1.74 s against 5.26–7.97 s on one thread | `clusters-rs` |
| Ward’s linkage on 100,000 points | 62–73 s from the means; a table of distances would take 40 GB | `clusters-rs` |

### Formula sheet

| Concept | Formula |
| --- | --- |
| k-means cost | J = Σ\_j Σ\_{i∈C\_j} ‖x\_i − μ\_j‖² = Σ\_j Σ\_{i,l∈C\_j} ‖x\_i − x\_l‖² / (2\|C\_j\|) |
| Total = within + between | Σ\_i ‖x\_i − x̄‖² = J + Σ\_j \|C\_j\| ‖μ\_j − x̄‖² |
| k-means++ draw | P(x) = D(x)² / Σ D² |
| Guarantee of the start | E\[J\] ≤ 8(ln k + 2) J\_best; exact worst case about 2 ln k + 3.15 for k ≥ 19 |
| Responsibility | r\_{ij} = π\_j N\_{ij} / Σ\_l π\_l N\_{il} |
| M step | n\_j = Σ\_i r\_{ij}; π\_j = n\_j/n; μ\_j = Σ\_i r\_{ij} x\_i / n\_j; Σ\_j = Σ\_i r\_{ij}(x\_i − μ\_j)(x\_i − μ\_j)ᵀ / n\_j |
| BIC | q ln n − 2ℓ; q = (k − 1) + kp + kp(p + 1)/2 for full covariances |
| Rate of EM | largest eigenvalue of I − I\_complete⁻¹ I\_observed |
| Cost of a Ward merge | ab/(a + b) · ‖μ\_A − μ\_B‖²; height √(2 · cost) |
| Lance–Williams, Ward | D²(A∪B, C) = \[(a + c)D²(A, C) + (b + c)D²(B, C) − cD²(A, B)\] / (a + b + c) |
| Mutual reachability | max{core(a), core(b), d(a, b)} |
| Stability of a cluster | Σ\_x (1/d\_x − 1/d\_birth) |
| Silhouette | s = (b − a) / max(a, b) |
| Adjusted Rand index | (common pairs − expected) / (mean of the pairs in each − expected) |
| Two groups in p dimensions | error → Φ(−√((s² − γ)/(s + γ))) for γ = p/n < s², else ½ |

### Glossary

| Term | Meaning |
| --- | --- |
| Cluster | A set of points that a method puts together; not necessarily a group that exists |
| Centre, centroid | The mean of the points of a cluster |
| Local optimum | A clustering that no single step of the algorithm can improve |
| Component | One of the distributions that a mixture adds up |
| Responsibility | The probability that a component produced a point, given the point |
| Linkage | The rule for the distance between two clusters |
| Dendrogram | The tree of merges, drawn with the height of each merge |
| Core point | A point with at least minPts points within eps, itself included |
| Border point | A point near a core point that is not one itself |
| Noise | Points that belong to no cluster |
| Core distance | The distance from a point to its m-th nearest point |
| Adjusted Rand index | Agreement of two clusterings, 1 for the same, 0 for chance |
| Silhouette | How much closer a point is to its own cluster than to the next one |
| Stability | Agreement of clusterings of different samples; in HDBSCAN, how long a cluster survives as the density threshold rises |
| Double dipping | Using the same data to form a hypothesis and to test it |

### Cheat sheet

| Situation | What to do |
| --- | --- |
| Features in different units | Standardize; logarithms for counts and amounts |
| A first look at a new data set | Ward’s linkage on a sample of some thousand points, and look at the tree |
| A fixed number of segments | k-means with at least 10 starts; store the scaler and the centres |
| Overlapping or stretched groups | A Gaussian mixture; choose the covariance type and k by BIC |
| Strange shapes, noise, few features | HDBSCAN; set the smallest cluster size from what is useful |
| A radius with a meaning | DBSCAN with that radius |
| Hundreds of features | Reduce to some principal components first (12.11) |
| Choosing k | Use first, then several criteria, then stability |
| Comparing two runs | The adjusted Rand index, never label equality |
| New data | Nearest centre, or a classifier trained on the clusters; test the rule |
| “Are the clusters different?” | Compare something that was not a feature; selective inference otherwise |
| Millions of points | k-means, mini-batches or a library for vector search; then linkage on the centres |

## Exercises

Eighteen exercises, three per level. The numbers in the answer sketches are printed by `exercises_check.py` in the [code bundle](code/).

**L1: concepts**

1. Which family of methods fits each task, and why? (a) Five customer segments for five offers. (b) Loading zones in a city, from the places where delivery vans stop. (c) A family tree of 60 languages, from the share of words that each two have in common. (d) Flowers of an unknown number of species whose sizes overlap.
2. Three people: A is 1.60 m tall and weighs 60 kg, B 1.90 m and 61 kg, C 1.61 m and 64 kg. Who is closest to A when the height is in metres, and who when it is in centimetres? What should you do?
3. A point is on average 2 away from the other points of its cluster and 5 away from the points of the nearest other cluster. What is its silhouette? What if the two numbers are swapped, and what does that tell you?

**L2: computing**

4. Run k-means by hand on the points (1, 1), (2, 1), (4, 3), (5, 4), starting from the first two points. Give the labels and the cost at every assignment.
5. The points are 0, 1, 5 and 6, and 0 is the first centre. With which probability does k-means++ choose each of the others next?
6. Two clusterings of ten points give the table (4, 1; 0, 5). Compute the adjusted Rand index.

**L3: deriving**

7. Show that the k-means cost of a cluster C is Σ\_{i,l ∈ C} ‖x\_i − x\_l‖² / (2|C|), a formula without centres. What does it allow you to do?
8. All components of a mixture share one covariance σ²I. Derive the M step for σ². What does it become when the shares are 0 or 1?
9. Write a function for the silhouettes of all points and check it against scikit-learn on the penguins with k = 3.

**L4: proving and estimating**

10. On a line, the clusters of the best k-means clustering are intervals. Use this to find the best clustering of n sorted numbers by dynamic programming. Compare it with scikit-learn on the weights of the penguins, k = 8.
11. Show that a local optimum of Lloyd’s algorithm can be worse than the best clustering by any factor. Four points are enough.
12. Follow the log-likelihood of the seven points of the worked example when one component sits on the point 11 and its standard deviation goes from 1 to 0.001. How fast does it grow, and what do libraries do about it?

**L5: designing**

13. Two million customers with 20 features are to be grouped into a tree of segments. How large is a table of all distances? Design something that works.
14. scikit-learn’s HDBSCAN and DBSCAN cannot label new points. Propose a rule and test it on the earthquakes with a fifth of them held out.
15. The aircraft segments of the practice section go into a monthly report. Write the plan: what is stored, what is monitored, when the model is fitted again, and what happens to the names.

**L6: researching**

16. Two groups have ‖μ‖² = 1. At how many features per point do they vanish, and what error does theory predict at p/n = 0.5? Check it by simulation.
17. Why can cross-validation of the k-means cost not choose k, while cross-validation of a mixture’s log-likelihood can? Try both on the penguins.
18. Cluster the digits on the graph of their 10 nearest neighbours with spectral clustering, and compare with k-means. What has changed, and what does it cost?

### Answer sketches

**1.** (a) k-means: the number is given, and every customer must get an offer. (b) DBSCAN or HDBSCAN: zones have any shape, and most stops are not in one; here the radius has a meaning, in metres. (c) Hierarchical clustering with average linkage: only distances are given, and a tree is wanted. (d) A Gaussian mixture, with the number of components chosen by BIC: overlapping clouds, and a share for each doubtful flower.

**2.** In metres, B (distance 1.04, against 4.00 to C). In centimetres, C (4.12, against 30.02 to B). The unit decides, so standardize, or choose the weights on purpose.

**3.** (5 − 2)/5 = 0.6, and −0.6 after the swap: the point is closer to another cluster than to its own.

**4.** Costs 26, 4.778 and 1.5; labels {1, 2}, {3, 4} at the end, with centres (1.5, 1) and (4.5, 3.5). In the first round, only the first point is nearest to the first centre.

**5.** The squares are 1, 25 and 36, together 62: probabilities 0.016, 0.403 and 0.581. The next centre comes from the far pair with probability 61/62 = 98.4%.

**6.** Common pairs 6 + 0 + 0 + 10 = 16; pairs in the rows 10 + 10 = 20, in the columns 6 + 15 = 21; 45 pairs in all, so 20 · 21/45 = 9.33 by chance. ARI = (16 − 9.33)/(20.5 − 9.33) = 0.597.

**7.** Write x\_i − x\_l = (x\_i − μ) − (x\_l − μ) and expand; the cross terms vanish. On the penguins with k = 3, both formulas give 370.7661. The cost needs only distances, so the same goal can be pursued with any kernel (12.7), where no centre can be written down.

**8.** σ² = Σ\_{ij} r\_{ij} ‖x\_i − μ\_j‖² / (np). With hard shares this is the k-means cost divided by np.

**9.** Both give a mean of 0.446193. The distances take memory for n² numbers, which is why the silhouette of a large data set is computed on a sample.

**10.** Let best(j, c) be the lowest cost of the first j numbers in c clusters: best(j, c) = min\_i best(i, c − 1) + cost(i + 1, …, j), with the interval costs from running sums. For the seven points and k = 1 to 4 the optimum is 400.857, 52.75, 16 and 10. On the 333 weights, the optimum is 4.565213 kg²; one hundred runs of `KMeans` with a single start never reach it. The best comes to 4.570237, the median run is 4.4% above the optimum and the worst 39%.

**11.** The corners of a rectangle of height 1 and width t. With the centres (t/2, 0) and (t/2, 1), Lloyd’s algorithm pairs the corners along the long sides and stops, at a cost of t²; the best cost is 1. For t = 10 the run stays at 100.

**12.** −26.80, −24.61, −22.31, −20.01: it grows by ln 10 = 2.30 for every factor of ten, without a limit. Libraries add a ridge to the covariances, let components share a covariance or put a prior on them, and restart.

**13.** n(n − 1)/2 distances of 8 bytes are 16,000 GB. Two steps work: k-means with a few thousand centres, then Ward’s linkage on the centres, weighted by the number of customers in each. The tree is then built on cells, and each customer inherits the segment of the nearest centre.

**14.** Give a new point the cluster of the nearest core point if that is within eps, and call it noise otherwise. In five-fold tests, 99.7% of the held-out earthquakes get the label that they have in a run on all the data.

**16.** At p/n = s² = 1. At 0.5, the error is Φ(−√(0.5/1.5)) = 28.2%, against 15.9% for someone who knows the means. Twenty simulations with n = 2,000 and p = 1,000 give 28.2%.

**17.** More centres always bring some centre closer to a new point too: the held-out cost per bird falls from 4.031 at k = 1 to 0.542 at k = 8 without a turn. A density has to spread a total probability of 1, so extra components that fit noise take it from where new birds fall: the held-out log-likelihood per bird rises to −3.541 at k = 3 and falls after that, to −3.847 at k = 8.

**18.** The adjusted Rand index rises from 0.667 to 0.756. Two images count as similar if a chain of close neighbours joins them, so one digit may have several shapes. The cost is a graph and its eigenvectors, more parameters, and no simple rule for new images.

### Unsolved exercises

Exercise 15 has no sketch; the Architecture section names the parts of such a plan. Three more to try: extend `double_dipping.py` to k-means and compare its power with the exact test of Chen and Witten (2023); add the condensed tree of HDBSCAN to `clusters-rs`, on top of its spanning tree; and find a data set of your own on which three criteria for k agree.

## Interview questions

Typical questions by level, with the points a strong answer makes.

### L2: junior

**How does k-means work, and when does it fail?** Pick k centres, give each point to the nearest, move each centre to the mean of its points, repeat until nothing changes. Every step lowers the sum of squared distances, so it stops, but only at a local optimum: use k-means++ and several starts. It fails on groups that are long, bent or very different in size, on unscaled features, and with outliers, which pull a mean towards them.

**What is the difference between k-means and DBSCAN?** k-means needs the number of clusters, gives every point to one and draws straight borders. DBSCAN needs a radius and a minimum number of points, follows dense regions of any shape, finds their number itself and leaves the rest as noise. It has trouble when densities differ a lot, which HDBSCAN repairs, and with many features.

**How do you choose k?** Start from the use: how many groups can someone act on? Then compare criteria (silhouette, BIC of a mixture, gap statistic, stability on random samples) and say so when they disagree. The cost alone always falls with k and cannot choose.

### L3: mid-level

**What does k-means++ change?** The start only. Each new centre is drawn with probability proportional to the squared distance from the centres so far, so far-away groups get one. The expected cost of the start is within a factor of about 2 ln k of the best possible, where random points have no guarantee. scikit-learn tries several draws for each centre and keeps the best, which works better in practice.

**Explain EM for a Gaussian mixture. Why does the likelihood never fall?** E step: the probability of each component for each point, by Bayes’ rule. M step: weights, means and covariances as averages with those probabilities as weights. The E step makes a lower bound touch the log-likelihood, the M step raises the bound, so the likelihood rises with it. It ends at a local maximum; covariances need a ridge, because a component that shrinks onto one point sends the likelihood to infinity.

**Your nightly job reports that most customers changed their segment. What happened?** Probably only the numbers changed: k-means labels its clusters at random. Match new to old with the assignment problem before comparing; in this chapter’s fleet, 83.9% of changed labels became 12.3%. Better, keep the fitted centres and only assign, and fit again on purpose, not every night.

**How do you evaluate a clustering?** With known classes: the adjusted Rand index, which corrects for chance and ignores the numbering; not accuracy. Without: internal measures such as the silhouette, with their bias to round clusters in mind; stability; and above all whether the clusters differ in something that was not used to make them.

### L4: senior

**k-means with many centres is slow. How do you speed it up without changing the result?** Compute the distances as one matrix product. Or avoid them: keep an upper bound on the distance to the own centre and a lower bound on all others, update both when the centres move, and compute only when they overlap (Hamerly; Elkan keeps k bounds per point). On 200,000 points with 16 features and k = 64, that left 17% of the distances. With hundreds of features the bounds become loose and the matrix product wins.

**Can you run Ward’s linkage on 100,000 points?** Not from a table of distances: that is 40 GB. But Ward’s distance needs only means and sizes, so the nearest-neighbour chain can compute distances as it goes, in O(n²) time and memory for the points. In two dimensions that takes about a minute. For millions, cluster to a few thousand k-means cells first and link those.

**A colleague clusters cells, tests 5,000 genes between two clusters and finds 200 with p < 0.001. What do you say?** The clusters were made to differ in these genes, so small p-values are expected even in noise. Splitting the cells does not repair it if the second half is labelled by the first. Use selective inference, validate on something measured separately, or treat the list as a description.

**What goes wrong with thousands of features?** Distances are dominated by noise. For two groups there is a sharp limit: call s the squared distance of a group from the overall mean, in units of the noise variance; when p/n exceeds s², nothing can be found. Below the limit, k-means on all features gets stuck where the first principal component still works. Reduce or select features first.

### L5: staff and principal

**Marketing wants “the” customer segments. How do you run the project?** Agree on the decisions the segments will drive and how many can be served. Choose features that describe behaviour one can act on, scale them on purpose, and compare a few k by stability. Name the segments with the people who will use them, check that they differ in outcomes that were not features, and look for groups that stand for something protected. Ship fixed centres with a version, monitor sizes and drift, and measure in an experiment whether acting on the segments helps. If a single number such as yearly spending would do, say so.

**The clusters changed after a library upgrade. Where do you look?** The seed and the defaults (the number of starts, the start itself: scikit-learn 1.10 changed how k-means++ accumulates its probabilities); the order of the rows, on which HDBSCAN depends when distances tie; approximations that are on by default, such as the spanning tree of the Python package hdbscan; and definitions, such as whether `min_samples` counts the point itself. Compare with the adjusted Rand index, not with label equality, and pin versions for anything that reports to people.

**Would you group a million support tickets with a language model?** Start with a good embedding and a classical method; it costs little, and a 2026 benchmark found that it is hard to beat. Spend the language model where it adds something: naming the clusters, judging doubtful pairs, or writing a taxonomy from a sample. Measure against the best classical method, not against plain k-means, and count cost and delay.

## Further reading

One recommendation per need, then everything else this chapter cites.

| Source | Why read it | Level |
| --- | --- | --- |
| scikit-learn user guide, sections 2.1 Gaussian mixture models and 2.3 Clustering (scikit-learn.org) | Every method of this chapter with its parameters, and a well-known picture of ten algorithms on toy data | L2 |
| Hastie, Tibshirani and Friedman, *The Elements of Statistical Learning*, 2nd ed., Springer, 2009, sections 8.5 and 14.3 | EM and cluster analysis from the statistical side, with the gap statistic | L2 |
| Bishop, *Pattern Recognition and Machine Learning*, Springer, 2006, chapter 9 | The clearest path from k-means to mixtures to EM in general | L3 |
| Müllner, “Modern hierarchical, agglomerative clustering algorithms”, arXiv:1109.2378, 2011 | Which algorithm is right for which linkage, with proofs | L3 |
| Schubert, Sander, Ester, Kriegel and Xu, “DBSCAN revisited, revisited: why and how you should (still) use DBSCAN”, ACM Transactions on Database Systems 42(3):19, 2017 | Practical advice from the inventors: choosing eps, what goes wrong, how fast it really is | L3 |
| Arthur and Vassilvitskii, “k-means++: the advantages of careful seeding”, SODA 2007, pp. 1027–1035 | A short, readable proof of a useful guarantee | L4 |
| Campello, Moulavi, Zimek and Sander, “Hierarchical density estimates for data clustering, visualization, and outlier detection”, ACM Transactions on Knowledge Discovery from Data 10(1):5, 2015 | HDBSCAN in full, with outlier scores | L4 |
| von Luxburg, “Clustering stability: an overview”, Foundations and Trends in Machine Learning 2(3):235–274, 2010 | What stability can and cannot say about k | L4 |
| Kleinberg, “An impossibility theorem for clustering”, NIPS 15, 2002, pp. 463–470 | Eight pages that change how one sees the subject | L4 |
| Gao, Bien and Witten, “Selective inference for hierarchical clustering”, Journal of the American Statistical Association 119(545):332–342, 2024 | Why tests after clustering fail, and how to repair them | L5 |
| Even, Giraud and Verzelen, “Computation-information gap in high-dimensional clustering”, COLT 2024, PMLR 247:1646–1712 | What fast algorithms cannot find | L6 |

Also cited: Lloyd, “Least squares quantization in PCM”, IEEE Transactions on Information Theory 28(2):129–137, 1982; Dempster, Laird and Rubin, “Maximum likelihood from incomplete data via the EM algorithm”, Journal of the Royal Statistical Society B 39(1):1–38, 1977; Wu, “On the convergence properties of the EM algorithm”, Annals of Statistics 11(1):95–103, 1983; Ward, “Hierarchical grouping to optimize an objective function”, Journal of the American Statistical Association 58(301):236–244, 1963; Lance and Williams, “A general theory of classificatory sorting strategies: 1. Hierarchical systems”, The Computer Journal 9(4):373–380, 1967; Ester, Kriegel, Sander and Xu, “A density-based algorithm for discovering clusters in large spatial databases with noise”, KDD 1996, pp. 226–231; Gan and Tao, “DBSCAN revisited: mis-claim, un-fixability, and approximation”, SIGMOD 2015, pp. 519–530; Campello, Moulavi and Sander, “Density-based clustering based on hierarchical density estimates”, PAKDD 2013, LNCS 7819; Hubert and Arabie, “Comparing partitions”, Journal of Classification 2:193–218, 1985; Rousseeuw, “Silhouettes: a graphical aid to the interpretation and validation of cluster analysis”, Journal of Computational and Applied Mathematics 20:53–65, 1987; Caliński and Harabasz, “A dendrite method for cluster analysis”, Communications in Statistics 3:1–27, 1974; Tibshirani, Walther and Hastie, “Estimating the number of clusters in a data set via the gap statistic”, Journal of the Royal Statistical Society B 63:411–423, 2001; Hamerly, “Making k-means even faster”, SDM 2010, pp. 130–140; Elkan, “Using the triangle inequality to accelerate k-means”, ICML 2003, pp. 147–153; Bahmani, Moseley, Vattani, Kumar and Vassilvitskii, “Scalable k-means++”, Proceedings of the VLDB Endowment 5(7):622–633, 2012; Aloise, Deshpande, Hansen and Popat, “NP-hardness of Euclidean sum-of-squares clustering”, Machine Learning 75(2):245–248, 2009; Makarychev, Reddy and Shan, “Improved guarantees for k-means++ and k-means++ parallel”, arXiv:2010.14487, 2020; Reddy, “The exact approximation ratio of k-means++”, arXiv:2611.14573, 2026; Pollard, “Strong consistency of k-means clustering”, Annals of Statistics 9(1):135–140, 1981; Kuroda, Dreveton, Grossglauser and Thiran, “Hierarchical clustering can jointly satisfy richness, consistency, and scale invariance”, arXiv:2609.11173, 2026; Benaych-Georges and Nadakuditi, “The singular values and vectors of low rank perturbations of large rectangular random matrices”, Journal of Multivariate Analysis 111:120–135, 2012; Chen and Witten, “Selective inference for k-means clustering”, JMLR 24(152):1–41, 2023; Yun and Barber, “Selective inference for clustering with unknown variance”, arXiv:2301.12999, 2023; Kuffo, Hepkema and Boncz, “A super fast k-means for indexing vector embeddings”, arXiv:2603.20009, 2026; Bessa et al., “e-means: outperforming k-means (in one-tenth the epochs)”, arXiv:2611.09501, 2026; Caron, Bojanowski, Joulin and Douze, “Deep clustering for unsupervised learning of visual features”, ECCV 2018, pp. 132–149; Grootendorst, “BERTopic: neural topic modeling with a class-based TF-IDF procedure”, arXiv:2203.05794, 2022; Diaz-Rodriguez, “Summaries as centroids for interpretable and scalable text clustering”, ICLR 2026; Zlámal, “Do LLM clustering methods outperform classical baselines? A controlled, cost-aware benchmark”, ITAT 2026, CEUR Workshop Proceedings 4323; Cohen-Addad, Esfandiari, Mirrokni and Narayanan, “Improved approximations for Euclidean k-means and k-median, via nested quasi-independent sets”, STOC 2022; Byrka et al., “k-clustering via iterative randomized rounding”, arXiv:2604.06046, 2026; Gorman, Williams and Fraser, “Ecological sexual dimorphism and environmental variability within a community of Antarctic penguins (genus *Pygoscelis*)”, PLoS ONE 9(3):e90081, 2014.

**Companion code.** The [code bundle](code/) holds the scripts of this chapter in `python/` and two Rust crates: `clusters-rs`, without dependencies, and `clusters-ext`, which checks four published crates against it, scikit-learn and SciPy. The README gives the run order, the versions and the machine.

---

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.9 Ensembles](../09-ensembles/README.md) · [12.11 Dimensionality reduction →](../11-dimensionality-reduction/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
