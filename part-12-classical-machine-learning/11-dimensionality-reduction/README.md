# 12.11 Dimensionality reduction

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.10 Clustering](../10-clustering/README.md) · [12.12 Probabilistic models →](../12-probabilistic-models/README.md) · [Code](code/)

Dimensionality reduction replaces many features by a few. This chapter covers the methods that matter in practice: PCA with its probabilistic and kernel versions, ICA, which un-mixes signals, and the neighbour maps t-SNE and UMAP. It shows what each of them keeps, what it throws away, and how to read a map without seeing things that are not in the data.

## Level map

Read up to your level, then skim the next one. Each layer assumes the ones before it.

| Level | Read | You will be able to |
| --- | --- | --- |
| L1 | The big idea | Explain what is lost when many features become two, the three aims behind these methods, and what a map of dots can and cannot tell you |
| L2 | Formal setup, worked example, Python | Compute PCA, whitening, ICA and one step of t-SNE by hand, measure what a map keeps, and implement PCA, FastICA, t-SNE and UMAP so that they match scikit-learn and umap-learn |
| L3 | Derivations, in practice, Rust | Derive probabilistic PCA, the last rotation of ICA and the gradient of t-SNE; choose the number of components, reduce before a model, take signals apart and read maps without being fooled; build PCA, FastICA and a fast t-SNE in Rust |
| L4 | Theory and proofs, at scale | Say when a component is real, what ICA can identify, which distances and neighbours no flat map can keep, and why t-SNE cannot show how strong clusters are; plan time and memory for 70,000 pictures and more |
| L5 | Architecture and trade-offs | Choose a method and a library, decide how new points get their place, version and monitor a reduction, and say when not to reduce |
| L6 | Frontier | Discuss embeddings that can be cut short, ICA and sparse autoencoders inside language models, the dispute about maps in biology, and what can be identified beyond linear mixtures |

**Prerequisites**

| Chapter | Used in | From level |
| --- | --- | --- |
| [1.2 Vectors and matrices](../../part-01-mathematical-foundations/02-vectors-and-matrices.md) | Points, distances and projections | L1 |
| [1.3 Linear algebra in depth](../../part-01-mathematical-foundations/03-linear-algebra-in-depth.md) | Eigenvectors, the SVD, PCA as the direction of largest variance | L2 |
| [1.7 Probability](../../part-01-mathematical-foundations/07-probability.md) | Independence, the normal distribution | L2 |
| [1.10 Information theory](../../part-01-mathematical-foundations/10-information-theory.md) | Entropy and relative entropy | L2 |
| [1.5 Matrix calculus](../../part-01-mathematical-foundations/05-matrix-calculus.md) | The gradient of t-SNE | L3 |
| [1.8 Statistics and inference](../../part-01-mathematical-foundations/08-statistics-and-inference.md) | Maximum likelihood | L3 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |
| [3.5 Feature engineering](../../part-03-data/05-feature-engineering.md) | Scaling, and pipelines without leakage | L3 |
| [12.7 SVMs and kernel methods](../07-svms-and-kernel-methods/README.md) | Kernels | L3 |
| [12.10 Clustering](../10-clustering/README.md) | The silhouette, the adjusted Rand index and HDBSCAN | L3 |
| [1.11 High-dimensional geometry](../../part-01-mathematical-foundations/11-high-dimensional-geometry.md) | Random projections and concentration | L4 |

## [L1] The big idea

Hold your hand in front of a lamp. The hand has three dimensions, its shadow on the wall has two. Turn the hand and the shadow changes: from one side it is a thin line, from another you can count the fingers. **Dimensionality reduction** is the search for a good shadow. It describes things that come with many numbers by a few, and tries to keep what matters.

Data often have more numbers than they need. A small grey picture of a digit, 8 pixels wide and 8 high, has 64 of them. But neighbouring pixels mostly say the same thing, and the way people write a digit varies in perhaps ten ways: the slant, the width, the size of a loop. A reduction removes the repetition, and some of the noise with it.

**Three aims, three families of methods.**

- **Keep the spread.** **PCA** looks for the widest shadow: a few new features, each a weighted sum of the old ones. It is fast, it can be undone, and it says how much it has lost.
- **Take a mixture apart.** Two people talk at once, and two microphones each record both voices. **ICA** finds the voices, using only the assumption that they have nothing to do with each other.
- **Keep the neighbours.** **t-SNE** and **UMAP** draw a map on which points that were close stay close. The axes of such a map mean nothing; the neighbourhoods do.

![The same digits overlap on the plane of PCA and separate on the two maps. digits_maps.csv from maps.py · 900 of the 1,797 digits, 64 features each](images/1-the-same-digits-overlap-on-the.png)

*digits\_maps.csv from maps.py · 900 of the 1,797 digits, 64 features each*

The same 1,797 handwritten digits, three times: the shadow that PCA casts is crowded. It keeps 28.5% of the variance, and only 12% of the ten nearest neighbours of a digit are still among its ten nearest. t-SNE keeps 58% of them and UMAP 45%, and the ten digits fall apart into islands, although neither method has seen a label.

**Every flat map gives something up.** A flat map of the Earth keeps the angles or the areas, never both, and tears the globe somewhere. A map of data with 64 dimensions is worse off. t-SNE and UMAP give up sizes and distances in order to keep neighbours. In this chapter’s experiments, a group five times as wide as another is drawn exactly as wide, a gap five times as long as another looks the same, and clean islands appear for data in which the groups hardly differ. The map is a good place to find a question and a bad place to find the answer.

**Two questions before you start.** What is the reduction for: to save time and memory, to remove noise, to find sources, or to look? Each aim has its own method. And how will you check it: does the model get better, does the signal get cleaner, do the groups on the map show up in something that the map did not use?

**Where it is used.** To make the embeddings of texts and pictures small enough for a fast search; to speed up and steady a model that gets hundreds of related measurements; to take a heartbeat out of a noisy recording; to see tens of thousands of cells, documents or customers on one page; and inside other methods, many of which reduce the data first without telling you.

## [L2] Formal setup

**The data** are n points x₁, …, x\_n ∈ ℝᵖ with mean x̄. A reduction gives every point k < p new numbers z\_i ∈ ℝᵏ, called its scores, its embedding, or, for k = 2, its place on the map.

**PCA** (Pearson, 1901; Hotelling, 1933) uses k directions at right angles, the rows of V. The scores are z = V(x − x̄), and x̄ + Vᵀz puts the point together again. PCA takes the directions for which the least is lost:

```math
\min_{V V^\top = I} \; \sum_{i=1}^{n} \bigl\lVert (x_i - \bar x) - V^\top V (x_i - \bar x) \bigr\rVert^2
```

The answer comes from the singular value decomposition of the centred data (1.3): the first k right singular vectors, with the variances λ\_j = s\_j²/(n − 1). The share of the variance that is kept is (λ₁ + … + λ\_k) / (λ₁ + … + λ\_p). Dividing every score by √λ\_j is called **whitening**: all directions then have variance 1 and no correlation.

**Probabilistic PCA** (Tipping and Bishop, 1999) is the same map with a model behind it. Each point is x = x̄ + Wz + ε with normal scores z and normal noise ε of variance σ² in every feature. The most likely σ² is the mean of the variances that were dropped. A model has a density, so numbers of components can be compared on held-out points. **Factor analysis** gives every feature its own noise variance.

**Kernel PCA** (Schölkopf, Smola and Müller, 1998) needs only the n × n matrix K of inner products, or of any kernel (12.7): centre it, and take the largest eigenvectors, each times the root of its eigenvalue. Put −½ times the squared distances in place of K and it is **classical multidimensional scaling** (Torgerson, 1952), which draws a map from a table of distances. For ordinary distances, the map is that of PCA.

**ICA** (Comon, 1994) assumes that the data are a mixture x = As of k independent sources, with an unknown matrix A, and looks for the W that gives back s = Wx. The order, the signs and the scales of the sources are lost in the mixing. **FastICA** (Hyvärinen, 1999) whitens the data to z and then turns them until the coordinates are as far from normal as possible. For every direction w it repeats the step below with g = tanh, and sets the directions at right angles again after each round:

```math
w \;\leftarrow\; \mathbb{E}\bigl[ z\, g(w^\top z) \bigr] - \mathbb{E}\bigl[ g'(w^\top z) \bigr]\, w
```

**t-SNE** (van der Maaten and Hinton, 2008) turns distances into probabilities. In the data, point i picks a neighbour j with the probability p\_{j|i}, which falls like a normal curve; on the map, pairs get probabilities q from a curve with a long tail:

```math
p_{j|i} = \frac{\exp(-\lVert x_i - x_j \rVert^2 / 2\sigma_i^2)}{\sum_{l \neq i} \exp(-\lVert x_i - x_l \rVert^2 / 2\sigma_i^2)}, \qquad p_{ij} = \frac{p_{j|i} + p_{i|j}}{2n}
```

```math
q_{ij} = \frac{(1 + \lVert y_i - y_j \rVert^2)^{-1}}{\sum_{k \neq l} (1 + \lVert y_k - y_l \rVert^2)^{-1}}
```

The width σ\_i is chosen for every point, so that the entropy of its choice is log(**perplexity**): the perplexity is the number of neighbours that count, 30 by default. The places y\_i start from PCA and move by gradient descent to make the relative entropy KL(P ‖ Q) = Σ p\_ij log(p\_ij / q\_ij) small.

**UMAP** (McInnes, Healy and Melville, 2018) starts from the k nearest neighbours of every point. With ρ\_i the distance to the nearest one, neighbour j gets the weight w\_{j|i} = exp(−(d\_ij − ρ\_i)/σ\_i), with σ\_i such that the weights of a point add up to log₂ k. Two points that hold each other with the weights a and b are tied by a + b − ab. On the map, points at the distance d are tied by v = 1/(1 + a d^{2b}), where the numbers a and b follow from the setting min\_dist. UMAP makes the ties of the map match those of the data in the sense of

```math
-\sum_{i \lt j} \Bigl[ w_{ij} \log v_{ij} + (1 - w_{ij}) \log (1 - v_{ij}) \Bigr]
```

and does so by sampling: a tie pulls its two ends together, and each time a few points drawn at random are pushed away.

**Measuring a map.** Four numbers answer different questions:

- **Neighbours kept:** the share of the 10 nearest neighbours of a point that are still among its 10 nearest on the map.
- **Trustworthiness** (Venna and Kaski, 2001): can the neighbours on the map be believed? Intruders cost more the farther away they are in the data, where r(i, j) is the rank of j among the neighbours of i:

```math
T(k) = 1 - \frac{2}{n k (2n - 3k - 1)} \sum_{i=1}^{n} \; \sum_{j \text{ near } i \text{ on the map}} \max\bigl( 0, \; r(i, j) - k \bigr)
```

- **Distances kept:** the rank correlation between all distances in the data and on the map.
- **The next step:** the accuracy of a model, or the quality of a search, that uses the new numbers.

**Library naming.**

| Idea | Python | Rust crates | This chapter’s code |
| --- | --- | --- | --- |
| PCA | scikit-learn: `PCA(n_components, svd_solver)`, `IncrementalPCA`; `TruncatedSVD` does not centre | linfa-reduction: `Pca`; petal-decomposition (needs LAPACK) | `pca.py`, `pca::Pca` |
| Probabilistic PCA | `PCA.score`, `noise_variance_`; `FactorAnalysis` |  | `pca.py` |
| PCA from distances or kernels | `ClassicalMDS`, `KernelPCA` |  | `pca.py` |
| ICA | `FastICA(whiten="unit-variance")` | linfa-ica: `FastIca` | `ica.py`, `ica::Ica` |
| t-SNE | `TSNE(perplexity, init="pca")`; openTSNE, with a place for new points | bhtsne, linfa-tsne, manifolds-rs | `tsne.py`, `tsne::fit` |
| UMAP | umap-learn: `UMAP(n_neighbors, min_dist, compatibility_layout)` | manifolds-rs | `umap_scratch.py` |
| Trustworthiness | `sklearn.manifold.trustworthiness` |  | `maps.py` |

Version 0.6 of umap-learn (November 2026) has two programs inside. By default it still runs the one of version 0.5 and warns that this will change; `compatibility_layout=False` selects the new one, with another start and another optimizer. Set the parameter, so that an update does not change your maps. In this chapter, UMAP means the new program unless 0.5 is mentioned.

## [L2] Worked example

Two people toss a coin each and say what they see: s = 1 for heads and −1 for tails. Two microphones record both voices, and each stands closer to one person: x₁ = 2s₁ + s₂ and x₂ = s₁ + 2s₂. The four outcomes, all equally likely, give four points. Everything below can be checked by hand, and `worked_example.py` prints it.

| Coins s₁, s₂ | 1, 1 | 1, −1 | −1, 1 | −1, −1 |
| --- | --- | --- | --- | --- |
| Microphones x₁, x₂ | 3, 3 | 1, −1 | −1, 1 | −3, −3 |

**1. PCA.** The means are 0. Dividing by n = 4, both variances are (9 + 1 + 1 + 9)/4 = 5, and the covariance is (9 − 1 − 1 + 9)/4 = 4. The matrix (5, 4; 4, 5) has the eigenvectors (1, 1)/√2 and (1, −1)/√2, with the eigenvalues 5 + 4 = 9 and 5 − 4 = 1. The first component keeps 9 of the 10 units of variance.

| Point | 3, 3 | 1, −1 | −1, 1 | −3, −3 |
| --- | --- | --- | --- | --- |
| First score | 4.243 | 0 | 0 | −4.243 |
| Second score | 0 | 1.414 | −1.414 | 0 |

Keep only the first score, and the two middle points fall on the same place, although both coins differ between them. Each of the two loses a squared distance of 2, together 4, which is n times the variance that was dropped. PCA has found what the microphones share, not who said what.

**2. Whitening.** Divide the scores by their standard deviations 3 and 1. The points become (1.414, 0), (0, 1.414), (0, −1.414) and (−1.414, 0): a square that stands on a corner. Every direction now has variance 1, and PCA has nothing more to say.

**3. ICA.** Turning the square keeps the data white, so every angle is still possible. ICA takes the one at which the coordinates are farthest from normal. Measure that by the excess kurtosis, the mean of y⁴ minus 3, which is 0 for a normal variable:

| Turn | 0° | 15° | 30° | 45° |
| --- | --- | --- | --- | --- |
| Excess kurtosis of the first coordinate | −1 | −1.25 | −1.75 | −2 |

At 45 degrees the square lies flat, and its corners are (1, 1), (1, −1), (−1, 1) and (−1, −1): the two coins. The matrix that takes the mixture apart is the inverse of the mixing, (2, −1; −1, 2)/3. ICA has found it from the recordings alone, up to the order and the signs of the two people.

![PCA finds the widest spread, ICA finds the two coins. Numbers from worked_example.py · left: the points as recorded · right: the same points with the two coins](images/2-pca-finds-the-widest-spread-ica.png)

*Numbers from worked\_example.py · left: the points as recorded · right: the same points with the two coins*

**4. One step of t-SNE.** Three points on a line: A = 0, B = 1 and C = 4. Each has only two neighbours, so the perplexity alone fixes the shares: at 1.649, the nearer neighbour gets 0.8 and the farther one 0.2, however far they are. The joint probabilities are p\_AB = (0.8 + 0.8)/6 = 0.267, p\_BC = (0.2 + 0.8)/6 = 0.167 and p\_AC = (0.2 + 0.2)/6 = 0.067. Start with the map 0, 1, 2. The weights 1/(1 + d²) of the three pairs are 1/2, 1/2 and 1/5, and each pair counts twice in the sum, 2.4.

| Pair | p in the data | q on the map | What happens |
| --- | --- | --- | --- |
| A, B | 0.267 | 0.208 | p is larger: they attract each other |
| B, C | 0.167 | 0.208 | p is smaller: they repel each other |
| A, C | 0.067 | 0.083 | p is smaller: they repel each other |

The gradient at a point is 4 Σ\_j (p\_ij − q\_ij)(y\_i − y\_j)/(1 + d\_ij²): −0.09 for A, 0.20 for B and −0.11 for C. One step against it moves the map to 0.09, 0.80 and 2.11, and the divergence falls from 0.0275 to 0.0043. B now stands closer to A than to C, as it should. How much closer the two are in the data, t-SNE never knew: it only saw who is nearer.

**5. The weights of UMAP** for the same points, with k = 3, which counts the point itself. The nearest neighbour has the weight 1, and both weights must add up to log₂ 3 = 1.585, so the other one gets 0.585. A and B hold each other with 1 and 1, and B and C with 0.585 and 1. Both ties become 1, because a + b − ab is 1 as soon as one of the two is. A and C get 0.585 + 0.585 − 0.585² = 0.828. Like t-SNE, UMAP gives every point a ruler of its own.

## [L2] Python

Four scripts build the methods from scratch and check them against scikit-learn or umap-learn, and a fifth measures what the maps keep. The listings show the methods; the last part of each script, which prints the comparison, is in the [code bundle](code/).

| Script | What it shows |
| --- | --- |
| `pca.py` | PCA from the singular value decomposition, its density, and the same map from distances and from a kernel |
| `ica.py` | Whitening and FastICA |
| `tsne.py` | t-SNE with all pairs and the exact gradient |
| `umap_scratch.py` | UMAP: the neighbour graph, a spectral start, a layout by sampling |
| `maps.py` | Six maps of the digits, and four measures for them |

**The data.** The digits (1,797 pictures of 8 × 8 pixels, used throughout this part); 70,000 pictures of clothes in ten kinds, 28 × 28 pixels each (Fashion-MNIST; Xiao, Rasul and Vollgraf, 2017); and the recording of a heartbeat that comes with SciPy. `data.py` downloads the last two.

### PCA: `pca.py`

```python
"""Principal component analysis from the singular value decomposition, its probabilistic form,
and the same map from distances and from a kernel; checked against scikit-learn."""

from dataclasses import dataclass

import numpy as np
from sklearn.datasets import make_circles
from sklearn.decomposition import PCA, KernelPCA
from sklearn.linear_model import LogisticRegression
from sklearn.manifold import ClassicalMDS

from data import Array, digits


@dataclass
class Model:
    mean: Array
    components: Array  # one direction per row
    variances: Array  # along every direction, also the ones that were dropped

    def transform(self, x: Array) -> Array:
        return (x - self.mean) @ self.components.T

    def inverse(self, z: Array) -> Array:
        return self.mean + z @ self.components


def fit(x: Array, k: int) -> Model:
    """The k directions with the largest variance."""
    mean = x.mean(axis=0)
    _, s, vt = np.linalg.svd(x - mean, full_matrices=False)
    return Model(mean, vt[:k], s**2 / (len(x) - 1))


def log_likelihood(model: Model, x: Array) -> float:
    """Mean log-density under probabilistic PCA (Tipping and Bishop, 1999): the kept directions
    have their own variances, all the others share the mean of theirs."""
    k, p = len(model.components), len(model.mean)
    kept, noise = model.variances[:k], model.variances[k:].sum() / (p - k)
    z = model.transform(x)
    rest = ((x - model.mean) ** 2).sum(axis=1) - (z**2).sum(axis=1)
    distance = (z**2 / kept).sum(axis=1) + rest / noise
    determinant = np.log(kept).sum() + (p - k) * np.log(noise)
    return float(-(p * np.log(2 * np.pi) + determinant + distance.mean()) / 2)


def centre(gram: Array) -> Array:
    """Inner products of the points after their mean has been subtracted."""
    row = gram.mean(axis=0)
    return gram - row - row[:, None] + row.mean()


def from_gram(gram: Array, k: int) -> Array:
    """The scores from inner products alone: eigenvectors times root of the eigenvalue."""
    values, vectors = np.linalg.eigh(centre(gram))
    return vectors[:, ::-1][:, :k] * np.sqrt(values[::-1][:k])


def squared_distances(a: Array, b: Array) -> Array:
    d2 = (a**2).sum(axis=1)[:, None] + (b**2).sum(axis=1) - 2 * a @ b.T
    return np.maximum(d2, 0)


def gap(a: Array, b: Array) -> float:
    """The largest difference between two maps, once the signs of the columns agree."""
    return float(np.abs(a - b * np.sign((a * b).sum(axis=0))).max())
```

Output (about 4 seconds):

```text
1. The digits, 10 of 64 components, against scikit-learn: largest gaps
   scores              2.9e-13
   reconstruction      5.7e-14
   mean log-density    2.8e-14, at -159.9937
   variance 1202.15 = kept 887.46 + lost 314.69; kept 73.8%

2. The same scores without the features
   from inner products 4.2e-13
   from distances      4.2e-13
   ClassicalMDS        4.4e-13

3. Two rings, one inside the other: a line that separates them
   kernel PCA against scikit-learn: gap 5.5e-15
   PCA, both components             50.2% right
   kernel PCA, components 1 and 2   51.2% right
   kernel PCA, component 3 alone    100.0% right
```

**Reading it.**

- **The same numbers as scikit-learn,** for the scores, the reconstruction and the density. Ten of 64 components keep 73.8% of the variance.
- **Distances are enough.** The map drawn from a table of distances is the map of PCA. This form needs an n × n matrix, so it is the cheaper one when there are fewer points than features, and the only one when nothing but distances is known.
- **Components are sorted by variance, not by use.** Kernel PCA does straighten the two rings out. But its first two components only say where on its ring a point lies; the third one tells the rings apart, without a mistake.

### ICA: `ica.py`

```python
"""Independent component analysis from scratch: whitening, then the fixed point of FastICA
(Hyvärinen, 1999) with symmetric orthogonalization, checked against scikit-learn."""

from dataclasses import dataclass

import numpy as np
from scipy.stats import kurtosis
from sklearn.decomposition import FastICA

from data import Array


@dataclass
class Unmixing:
    mean: Array
    matrix: Array  # sources = matrix @ (x - mean)
    rounds: int

    def sources(self, x: Array) -> Array:
        return (x - self.mean) @ self.matrix.T


def whitening(x: Array) -> tuple[Array, Array]:
    """The mean, and a matrix that gives the data unit variance in every direction."""
    mean = x.mean(axis=0)
    _, s, vt = np.linalg.svd(x - mean, full_matrices=False)
    vt = vt * np.sign(vt[:, :1])  # the sign is free; this is scikit-learn's choice
    return mean, vt / s[:, None] * np.sqrt(len(x))


def orthonormal(w: Array) -> Array:
    """The nearest matrix with orthonormal rows: (w w')^(-1/2) w."""
    u, _, vt = np.linalg.svd(w)
    return u @ vt


def fast_ica(x: Array, start: Array, tol: float = 1e-10, rounds: int = 200) -> Unmixing:
    """Rotate the whitened data until its coordinates are as far from normal as possible."""
    mean, white = whitening(x)
    z = (x - mean) @ white.T
    w = orthonormal(start)
    for step in range(1, rounds + 1):
        g = np.tanh(z @ w.T)
        new = orthonormal(g.T @ z / len(z) - (1 - g**2).mean(axis=0)[:, None] * w)
        change = np.abs(np.abs((new * w).sum(axis=1)) - 1).max()
        w = new
        if change < tol:
            break
    return Unmixing(mean, w @ white, step)


def match(found: Array, true: Array) -> Array:
    """For every true source the largest absolute correlation with a found one: order and
    sign are lost in the mixing."""
    k = found.shape[1]
    return np.abs(np.corrcoef(found.T, true.T)[:k, k:]).max(axis=0)
```

Output (about 2 seconds):

```text
1. Three sources, three mixtures, 10,000 points
   8 rounds, scikit-learn 8
   largest gap between the sources: 1.2e-14

2. Correlation with the true sources   uniform  Laplace  exponential
   the mixtures                        0.4173   0.8939   0.8423
   principal components                0.9467   0.9606   0.9196
   independent components              0.9998   0.9998   0.9999
   excess kurtosis of the sources     [-1.21  2.78  5.67]

3. The same with three normal sources
   start 0: 1000 rounds, correlations 0.87  0.92  0.85
   start 1: 1000 rounds, correlations 0.88  0.92  0.88
   start 2: 1000 rounds, correlations 0.79  0.90  0.86
```

**Reading it.**

- **Eight rounds are enough,** and from the same start the sources are those of scikit-learn.
- **Uncorrelated is not independent.** The principal components have no correlation with each other, and still each of them carries a bit of every source (0.92 to 0.96). The independent components are the sources (0.9998).
- **Normal sources cannot be found.** With three normal sources, FastICA wanders for 1,000 rounds without settling, and every start ends somewhere else. That is not a weakness of the algorithm: there is nothing left to tell the directions apart (Theory, result 2).

### t-SNE: `tsne.py`

Far neighbours have tiny weights, and exp(−β d²) becomes 0 for all of them if β is large. Taking the smallest squared distance off a whole row first avoids that and changes no share, because the common factor cancels. The Theory section comes back to this small trick.

```python
"""t-SNE from scratch (van der Maaten and Hinton, 2008): exact affinities, exact gradient, and
the usual schedule of 1,000 steps; checked against scikit-learn from the same start."""

from dataclasses import dataclass

import numpy as np
from sklearn.manifold import TSNE, trustworthiness

from data import Array, digits
from pca import fit, squared_distances


@dataclass
class Map:
    points: Array
    divergence: list[float]  # one value every 50 steps


def affinities(d2: Array, perplexity: float) -> Array:
    """The joint probabilities p_ij. Every point gets the bandwidth at which its neighbours
    count as `perplexity` many: a binary search on beta = 1 / (2 sigma^2)."""
    n = len(d2)
    d2 = np.where(np.eye(n, dtype=bool), np.inf, d2)
    nearest = d2.min(axis=1, keepdims=True)
    low, high, beta = np.zeros((n, 1)), np.full((n, 1), np.inf), np.ones((n, 1))
    for _ in range(100):
        # a constant taken off all squared distances of a row changes nothing below
        p = np.exp(-beta * (d2 - nearest))
        p /= p.sum(axis=1, keepdims=True)
        logs = np.log(p, out=np.zeros_like(p), where=p > 0)
        entropy = -(p * logs).sum(axis=1, keepdims=True)
        wide = entropy > np.log(perplexity)
        low, high = np.where(wide, beta, low), np.where(wide, high, beta)
        beta = np.where(np.isinf(high), 2 * beta, (low + high) / 2)
    return (p + p.T) / (2 * n)


def kernel(y: Array) -> Array:
    """Student's t with one degree of freedom for every pair of points of the map."""
    t = 1 / (1 + squared_distances(y, y))
    np.fill_diagonal(t, 0)
    return t


def divergence(y: Array, p: Array) -> float:
    """KL(P || Q): what the map loses."""
    t = kernel(y)
    pairs = p > 0
    return float((p[pairs] * np.log(p[pairs] * t.sum() / t[pairs])).sum())


def gradient(y: Array, p: Array) -> Array:
    """The gradient of the divergence with respect to the places y of the points."""
    t = kernel(y)
    pull = (p - t / t.sum()) * t
    return 4 * (pull.sum(axis=1)[:, None] * y - pull @ y)


def tsne(p: Array, y: Array, steps: int = 1000, early: int = 250) -> Map:
    """Gradient descent with momentum and a gain for every coordinate. During the early steps
    the attraction is 12 times too strong, which lets clusters form and pass each other."""
    rate = max(len(y) / 48, 50)
    update, gains, history = np.zeros_like(y), np.ones_like(y), []
    for step in range(steps):
        first = step < early
        g = gradient(y, p * (12 if first else 1))
        if step == early:
            update, gains = np.zeros_like(y), np.ones_like(y)
        gains = np.where(update * g < 0, gains + 0.2, gains * 0.8).clip(0.01)
        update = (0.5 if first else 0.8) * update - rate * gains * g
        y = y + update
        if (step + 1) % 50 == 0:
            history.append(divergence(y, p))
    return Map(y, history)


def start(x: Array) -> Array:
    """The first two principal components, shrunk to almost a point."""
    z = fit(x, 2).transform(x)
    return z / z[:, 0].std() * 1e-4
```

Output (about 2 minutes, most of them for scikit-learn’s exact method):

```text
1. The digits, perplexity 30: KL divergence and trustworthiness
   this code            0.6812  0.9924
   scikit-learn, exact  0.6813  0.9924

2. The divergence after 50, 100, ... steps
     50 to  250: 3.198  2.782  2.711  2.685  2.673
    300 to  500: 1.315  1.002  0.881  0.817  0.778
    550 to  750: 0.752  0.734  0.721  0.711  0.703
    800 to 1000: 0.697  0.692  0.688  0.684  0.681
```

**Reading it.**

- **As good as scikit-learn’s map,** by the divergence and by the trustworthiness. The coordinates differ after a while, because tiny rounding errors grow over 1,000 steps.
- **The first 250 steps look wasted.** The divergence stays near 2.7, because the attraction is 12 times too strong: the points gather in tight clumps that still find their places. As soon as the factor is taken away, the divergence drops by half.
- **Every step compares all pairs.** That is fine for 1,797 points and hopeless for 70,000. The Rust section has the version that scales.

### UMAP: `umap_scratch.py`

```python
"""UMAP from scratch (McInnes, Healy and Melville, 2018): the weighted neighbour graph, a
spectral start, and a layout by sampling edges; checked against umap-learn 0.6."""

import numba
import numpy as np
from scipy.optimize import curve_fit
from scipy.sparse import csr_array
from sklearn.manifold import trustworthiness
from umap import UMAP
from umap.umap_ import fuzzy_simplicial_set

from data import Array, digits
from pca import squared_distances


def neighbour_graph(x: Array, k: int) -> csr_array:
    """Every point is tied to its k nearest points, itself included. The nearest other point
    gets the weight 1, and a bandwidth is chosen so that the weights add up to log2(k)."""
    n = len(x)
    d = np.sqrt(squared_distances(x, x))
    np.fill_diagonal(d, 0)
    order = np.argsort(d, axis=1, kind="stable")[:, 1:k]
    d = np.take_along_axis(d, order, axis=1)
    beyond = d - d[:, :1]
    low, high, sigma = np.zeros((n, 1)), np.full((n, 1), np.inf), np.ones((n, 1))
    for _ in range(64):
        weight = np.exp(-beyond / sigma)
        much = weight.sum(axis=1, keepdims=True) > np.log2(k)
        low, high = np.where(much, low, sigma), np.where(much, sigma, high)
        sigma = np.where(np.isinf(high), 2 * sigma, (low + high) / 2)
    a = csr_array((weight.ravel(), (np.arange(n).repeat(k - 1), order.ravel())), (n, n))
    return a + a.T - a * a.T  # the chance that at least one of the two holds the other


def curve(min_dist: float) -> tuple[float, float]:
    """a and b for the weight 1 / (1 + a d^(2b)) of two points of the map: close to 1 up to
    min_dist, and falling like exp(min_dist - d) beyond."""
    d = np.linspace(0, 3, 300)
    target = np.exp(-np.maximum(d - min_dist, 0))
    (a, b), _ = curve_fit(lambda d, a, b: 1 / (1 + a * d ** (2 * b)), d, target)
    return float(a), float(b)


def spectral(graph: csr_array) -> Array:
    """The second and third eigenvector of the graph's normalized Laplacian, on 0 to 10."""
    root = 1 / np.sqrt(graph.sum(axis=0))
    _, vectors = np.linalg.eigh(np.eye(len(root)) - root[:, None] * graph * root)
    z = vectors[:, 1:3]
    return 10 * (z - z.min(axis=0)) / (z.max(axis=0) - z.min(axis=0))


@numba.njit
def layout(
    y: Array, edges: Array, weights: Array, a: float, b: float, epochs: int, seed: int
) -> Array:
    """In every epoch, each edge is used with a probability equal to its weight: it pulls its
    ends together, and pushes the first end away from five points drawn at random."""
    np.random.seed(seed)
    for epoch in range(epochs):
        rate = 1 - epoch / epochs
        for (i, j), weight in zip(edges, weights):
            if np.random.random() > weight:
                continue
            d = y[i] - y[j]
            d2 = (d**2).sum() + 1e-12
            pull = 2 * a * b * d2 ** (b - 1) / (1 + a * d2**b)
            step = rate * np.clip(pull * d, -4, 4)
            y[i] -= step
            y[j] += step
            for _ in range(5):
                d = y[i] - y[np.random.randint(len(y))]
                d2 = (d**2).sum()
                push = 2 * b / ((0.001 + d2) * (1 + a * d2**b))
                y[i] += rate * np.clip(push * d, -4, 4)
    return y


def umap(x: Array, k: int = 15, min_dist: float = 0.1, seed: int = 0) -> Array:
    graph = neighbour_graph(x, k).tocoo()
    edges = np.column_stack([graph.row, graph.col])
    a, b = curve(min_dist)
    return layout(spectral(graph.tocsr()), edges, graph.data, a, b, 500, seed)
```

Output (about 30 seconds):

```text
1. The graph of the digits, 15 neighbours, against umap-learn
   34,236 and 34,236 weights
   largest gap 2.2e-06
   the curve for min_dist 0.1: a = 1.577, b = 0.895

2. The map: trustworthiness
   this code                    0.9877
   umap-learn, pipeline of 0.5  0.9892
   umap-learn, pipeline of 0.6  0.9864
```

**Reading it.**

- **The same graph as umap-learn,** weight by weight.
- **The layout is random,** so the maps can only be compared by their quality, and it is the same. An edge of weight 0.3 is used in 30% of the epochs. The five random points stand in for all the points that should stay away; without them everything would fall into one heap.
- **Loops, compiled.** Points move one after the other, which NumPy cannot do quickly. Numba turns the loop into machine code, and umap-learn is built the same way.

### Measuring the maps: `maps.py`

The two measures of neighbourhoods need nothing but the ranks of the distances:

```python
def ranks(x: Array) -> Array:
    """ranks[i, j] = r when j is the r-th nearest point of i, which itself has rank 0."""
    d2 = squared_distances(x, x)
    np.fill_diagonal(d2, -1)
    return rankdata(d2, method="ordinal", axis=1) - 1


def recall(x: Array, z: Array, k: int = 10) -> float:
    """The share of the k nearest neighbours that are still among the k nearest on the map."""
    near, close = ranks(x), ranks(z)
    return float(
        ((near > 0) & (near <= k) & (close > 0) & (close <= k)).sum() / len(x) / k
    )


def trust(x: Array, z: Array, k: int = 10) -> float:
    """1 minus a penalty for neighbours on the map that are far apart in the data."""
    n, near, close = len(x), ranks(x), ranks(z)
    excess = np.where((close > 0) & (close <= k), np.maximum(near - k, 0), 0).sum()
    return float(1 - 2 * excess / (n * k * (2 * n - 3 * k - 1)))
```

| Map of the digits | Neighbours kept | Trustworthiness | Distances kept | Silhouette of the ten digits |
| --- | --- | --- | --- | --- |
| None: all 64 pixels | 1 | 1 | 1 | 0.163 |
| PCA | 0.118 | 0.830 | 0.582 | 0.105 |
| Isomap | 0.181 | 0.838 | 0.504 | 0.174 |
| t-SNE | 0.583 | 0.993 | 0.505 | 0.555 |
| UMAP | 0.451 | 0.986 | 0.518 | 0.628 |
| UMAP, as in 0.5 | 0.493 | 0.989 | 0.369 | 0.619 |
| PaCMAP | 0.438 | 0.982 | 0.493 | 0.647 |

**Isomap** (Tenenbaum, de Silva and Langford, 2000) measures distances along the neighbour graph and draws a map from them as PCA would. **PaCMAP** (Wang, Huang, Rudin and Shaposhnik, 2021) is a relative of UMAP that also ties some points at middle distances.

- **Each map is best at what it was made for.** t-SNE keeps the most neighbours, five times as many as PCA, and PCA keeps the distances best.
- **Read the last column with care.** In the data, the silhouette of the ten digits is 0.163: the groups touch and overlap. On the maps it is 0.56 to 0.65. The maps show the groups as far more separate than they are, and the Theory section shows that they must.

## [L3] Derivations

Eight short derivations: three for PCA, two for ICA, and three for the maps.

### 1. What is kept and what is lost add up

Let the points be centred, and let the rows of V be k directions at right angles. The shadow VᵀVx and the rest x − VᵀVx are perpendicular, so ‖x‖² = ‖Vx‖² + ‖x − VᵀVx‖². Added over all points, the total variance is the variance of the scores plus the mean squared error. The total does not depend on V: the widest shadow is also the one from which the points can be put together best.

Which directions are they? Write the covariance matrix as S = Σ\_j λ\_j u\_j u\_jᵀ, with the largest eigenvalue first. The variance of the scores is

```math
\mathop{\mathrm{tr}}(V S V^\top) = \sum_{j=1}^{p} \lambda_j c_j, \qquad c_j = \lVert V u_j \rVert^2 \in [0, 1], \qquad \sum_{j=1}^{p} c_j = k
```

A weighted sum with weights of at most 1 that add up to k is largest when the k largest λ\_j get the weight 1. So the best directions are the first k eigenvectors, and what is lost is λ\_{k+1} + … + λ\_p.

### 2. The same map from distances

Let X hold the centred points in its rows, with the decomposition X = USVᵀ. The inner products of the points are G = XXᵀ = US²Uᵀ. So the eigenvectors of G, each times the root of its eigenvalue, are US = XV, the scores of PCA. If only distances are known, use ‖x\_i − x\_j‖² = ‖x\_i‖² + ‖x\_j‖² − 2 x\_i · x\_j. Take away the mean of every row and of every column and add the mean of all entries: because the points add up to 0, only −2 x\_i · x\_j is left. Minus one half of the result is G.

### 3. The noise of probabilistic PCA is the mean of what was dropped

The model says that x is normal with the covariance C = WWᵀ + σ²I. Its eigenvalues are σ² in all but k directions. For n points with the covariance S, the log-likelihood is −n/2 times p ln 2π + ln |C| + tr(C⁻¹S). At the maximum, C has the eigenvectors of S (Tipping and Bishop, 1999), and then each direction with the variance λ in the data and c in the model adds ln c + λ/c. This is smallest at c = λ: the k kept directions get their own variances. The other p − k share one number, and

```math
(p - k) \ln \sigma^2 + \frac{1}{\sigma^2} \sum_{j \gt k} \lambda_j \quad \text{is smallest at} \quad \sigma^2 = \frac{1}{p - k} \sum_{j \gt k} \lambda_j
```

The model also corrects the reconstruction. Along a kept direction, the part σ² of the variance λ\_j is noise, so the best guess of the noise-free point multiplies the score by (λ\_j − σ²)/λ\_j. Plain PCA keeps the score as it is, noise included.

### 4. After whitening, only a rotation is left

Let x = As with independent sources of variance 1. Whitening gives z = Kx with covariance I. So z = Rs with R = KA, and I = Cov(z) = R Cov(s) Rᵀ = RRᵀ: the matrix R is a rotation, perhaps with a reflection. A mixing matrix has k² unknown numbers, a rotation only k(k − 1)/2. PCA does one half of the work and ICA the other.

This also shows the limit. If the sources are normal, the density of s depends only on its length ‖s‖, and Rs has the same distribution for every rotation R. Nothing in the data tells the true one from the others.

### 5. The step of FastICA

We look for a unit vector w at which E\[G(wᵀz)\] has an extreme value. With a multiplier β for the length, the condition is F(w) = E\[z g(wᵀz)\] − βw = 0, where g is the derivative of G. Newton’s method needs the derivative of F. Because the data are white, E\[zzᵀ g′(wᵀz)\] is approximately E\[zzᵀ\] E\[g′(wᵀz)\], which is a number times the unit matrix. The step becomes

```math
w_{\text{new}} = w - \frac{\mathbb{E}[z\, g(w^\top z)] - \beta w}{\mathbb{E}[g'(w^\top z)] - \beta} \;\; \propto \;\; \mathbb{E}[z\, g(w^\top z)] - \mathbb{E}[g'(w^\top z)]\, w
```

Multiplying by the denominator has removed β. The length is set back to 1 anyway, and there is no step size to choose. That is why eight rounds were enough.

### 6. The gradient of t-SNE

Write t\_ij = 1/(1 + ‖y\_i − y\_j‖²) and Z for the sum of t over all ordered pairs, so that q\_ij = t\_ij/Z. The p\_ij add up to 1, so the divergence is a constant − Σ p\_ij ln t\_ij + ln Z. Take the derivative with respect to δ = ‖y\_i − y\_j‖² for one ordered pair. The derivative of ln t is −t and that of t is −t², which gives p\_ij t\_ij − t\_ij²/Z = (p\_ij − q\_ij) t\_ij. Point i is in two ordered pairs with j, and the derivative of δ with respect to y\_i is 2(y\_i − y\_j). Together:

```math
\frac{\partial\, \mathrm{KL}}{\partial y_i} = 4 \sum_{j \ne i} (p_{ij} - q_{ij})\, \frac{y_i - y_j}{1 + \lVert y_i - y_j \rVert^2}
```

The p\_ij attract, and only between neighbours, because p is practically 0 elsewhere. The q\_ij repel, between all pairs. The two forces in a pair are equal and opposite.

### 7. Why the map needs a long tail

A space with many dimensions has room for many points at a middle distance from a given one; the plane has not. If the map used the normal curve too, the middle distances of the data would have to become the middle distances of the plane, and the points would crowd in the centre. Student’s t lets them move out. Compare the distances at which a weight has fallen to a given share of its maximum:

| Weight, share of the maximum | Normal curve, σ = 1 | Student’s t |
| --- | --- | --- |
| 1/100 | 3.0 | 9.9 |
| 1/10,000 | 4.3 | 100 |

Pairs that are a little less similar than others may stand much farther apart on the map. This is where the empty space between the islands comes from.

### 8. What UMAP’s sampling really minimizes

In the formula, a pair without a tie has the weight 1 − w = 1 on its repulsion, and there are about n²/2 such pairs. The program never visits them all. It uses each tie in proportion to its weight and then draws m random points, 5 by default. If the ties of point i add up to d\_i, any other point is drawn against it with the expected weight m d\_i/n in each epoch. For 70,000 points and ties that add up to 6, that is 0.0004 instead of 1. So the loss that is really minimized is

```math
-\sum_{i \lt j} \Bigl[ w_{ij} \log v_{ij} + \frac{m\,(d_i + d_j)}{2n} \log(1 - v_{ij}) \Bigr]
```

up to a constant factor (Damrich and Hamprecht, 2021). The repulsion is far weaker than the formula says, and the groups on a UMAP map are tighter for this reason, not because of the theory from which the formula was derived.

## [L3] In practice

Every method here is one line of code. The questions are how many components to keep, whether the reduction helps what comes next, and what may be read from a picture.

### 1. How many components? `components.py`

Many rules exist, and they do not ask the same question. The first two columns come from 100 simulated data sets with five components in 40 features: how often does the rule say five? In the first column the noise is equal in all features, in the second it differs. The other columns show what each rule says about real data, with the number of features in brackets:

| Rule | Right, equal noise | Right, unequal noise | Digits (61) | Breast cancer (30) | Wine (13) |
| --- | --- | --- | --- | --- | --- |
| 90% of the variance | 0% | 0% | 21 | 7 | 8 |
| Variance above 1 after standardizing (Kaiser) | 91% | 0% | 17 | 6 | 3 |
| Above shuffled columns (Horn, 1965) | 44% | 80% | 9 | 5 | 3 |
| Above the noise (Gavish and Donoho, 2014) | 100% | 64% | 21 | 13 | 3 |
| Most probable under probabilistic PCA (Minka, 2000) | 100% | 4% | 60 | 29 | 12 |
| Best density for held-out points | 100% | 62% | 57 | 29 | 12 |

- **The 90% rule is never right.** It asks how much variance to keep, not how much structure there is. Where every feature carries noise, it keeps noise: typically 22 components where five are real.
- **The last three rules rest on a model in which all features have the same noise.** They are perfect when this holds. When it does not, Minka’s rule typically says 36.
- **Shuffling assumes nothing about the noise.** Shuffle every column on its own: each feature keeps its values, and what ties the features together is gone. A real component must be stronger than what is left. This rule errs on the low side, and it is the most reliable of the six when the noise is unequal.
- **Real data have no true number.** For the digits the answers run from 9 to 60, because their components fade out and have no edge.

scikit-learn does not have Horn’s rule, but it is short:

```python
def parallel(x: Array, rng: np.random.Generator, copies: int = 50) -> int:
    """Horn (1965): components with more variance than those of data whose columns have been
    shuffled, which keeps every feature and destroys what ties them together."""
    null = [
        variances(np.column_stack([rng.permutation(c) for c in x.T]))
        for _ in range(copies)
    ]
    above = variances(x) > np.percentile(null, 95, axis=0)
    return len(above) if above.all() else int(np.argmin(above))
```

**How to decide.** The aim chooses the rule:

| Aim | How many |
| --- | --- |
| A model comes next | Treat the number as a setting and cross-validate it |
| Describe the structure | As many as are stronger than in shuffled columns |
| Compress | Fix the error you accept; the variance left out is that error |
| Draw a picture | Two, and say how much variance they hold |

With five nearest neighbours on the digits, for example, 2 components classify 63.2% correctly, 5 components 92.3%, 9 components 97.4%, and from 15 on the curve is flat at about 98.2%, the value of all 64 pixels. Any number on the plateau is fine, and the smallest is the cheapest.

### 2. Fewer features before a model: `before_a_model.py`

The 60,000 training pictures of clothes, 50,000 to learn and 10,000 to check. Share right for two models after PCA:

| Components | Variance kept | 5 nearest neighbours | Logistic regression |
| --- | --- | --- | --- |
| 2 | 46.8% | 0.509 | 0.513 |
| 5 | 61.6% | 0.738 | 0.704 |
| 10 | 72.0% | 0.813 | 0.765 |
| 20 | 78.5% | 0.846 | 0.807 |
| 50 | 86.3% | 0.856 | 0.834 |
| 100 | 91.2% | 0.861 | 0.849 |
| 200 | 95.4% | 0.862 | 0.856 |
| All 784 pixels | 100% | 0.852 | 0.856 |

- **Nearest neighbours gain twice.** The search costs less (2.1–3.2 s for 10,000 pictures with 200 components, 7.5–10.6 s with all pixels), and the result is better, because the last components are mostly noise, and noise blurs distances (12.6). On the 10,000 test pictures, 200 components reach 0.862 and all pixels 0.855.
- **Logistic regression gains only speed.** Its penalty already shrinks directions that do not help. With 200 components it is fitted in 5.2–7.9 s, with all pixels in 17–23 s.
- **Trees rarely gain.** They pick their features themselves, and every component blends useful features with useless ones.

**When there are labels, use them.** PCA never sees the classes. Linear discriminant analysis (12.6) does: it finds the directions in which the class means lie far apart compared with the spread inside the classes, at most one fewer than there are classes. With nine numbers per picture, five nearest neighbours reach 0.800 after PCA and 0.822 after the discriminant directions.

**Variance is not importance.** In a data set with 20 features whose two classes differ only in the direction with the least variance, 19 of 20 principal components keep 99.7% of the variance, and logistic regression is right in 53.4% of the cases, little better than a coin. A single discriminant direction gives 99.4%. Principal component regression, a classic method, has the same weakness: its components are chosen without a look at the target.

### 3. A heartbeat freed from noise: `heartbeat.py`

Three electrodes record three signals at once: a heartbeat, the 50 Hz hum of the mains and the slow rhythm of the breath. The heartbeat is one minute of a real recording from SciPy; the hum, the breath and the weights are made up. Every electrode adds a little noise of its own.

![Three electrodes record a mixture, and ICA gives the heartbeat back alone. heartbeat.csv from heartbeat.py · seconds 32 to 34 of the minute · all traces on the same scale](images/3-three-electrodes-record-a-mixture-and.png)

*heartbeat.csv from heartbeat.py · seconds 32 to 34 of the minute · all traces on the same scale*

How close the best channel comes to each true signal, as a correlation, without noise and with noise of 0.4 standard deviations:

| Channels | Heart | Hum | Breath | Heart, with noise | Hum, with noise | Breath, with noise |
| --- | --- | --- | --- | --- | --- | --- |
| Electrodes | 0.698 | 0.730 | 0.847 | 0.670 | 0.693 | 0.803 |
| Principal components | 0.835 | 0.719 | 0.695 | 0.803 | 0.689 | 0.671 |
| Independent components | 0.997 | 1.000 | 0.993 | 0.945 | 0.948 | 0.940 |

PCA sorts by variance, and none of the three signals is the direction with the most variance. ICA uses what sets them apart: the heart rests and then jumps (excess kurtosis 6.5), the two waves never do (−1.5).

- **Name the components by what you know.** Order, sign and scale are arbitrary. The hum is the component that peaks at 50 Hz, the heart the one with the largest kurtosis.
- **To remove a signal,** set its component to 0 and mix the rest back with `inverse_transform`. In recordings of the brain, blinks and heartbeats are removed this way.
- **Give it time.** From 10 seconds of recording, the match of the heart varies between 0.983 and 0.999 with the random start. From 60 seconds it is 0.997 every time.
- **There must be at least as many channels as signals.** With many more channels, PCA comes first and keeps as many components as there are signals.

### 4. Reading a map: `reading_maps.py`

Three groups of 200 points in 50 dimensions, for which the truth is known. In the first data set, the third group is five times as far from the second as the second is from the first. In the second, the third group is five times as wide as the others.

![Five times as far or five times as wide: on t-SNE and UMAP it looks the same. reading_maps.csv from reading_maps.py · the first of ten data sets · every third point](images/4-five-times-as-far-or-five.png)

*reading\_maps.csv from reading\_maps.py · the first of ten data sets · every third point*

| Question | Truth | PCA | t-SNE | UMAP |
| --- | --- | --- | --- | --- |
| Second distance, compared with the first | 5 | 5.02 | 1.00 | 1.00 |
| Width of the third group, compared with the first | 5 | 6.25 | 1.00 | 1.01 |
| Clusters of 10 or more points in pure noise | 0 | 2 to 4 | 2 to 6 | 2 to 30 |

The numbers are medians, and in the last row the range, of ten data sets. On the maps of t-SNE and UMAP the three groups stand at equal distances and have equal sizes, whatever the truth is. Every point gets the same number of neighbours, and that evens out how dense a group is. The last row is the most dangerous one: in noise without any structure, HDBSCAN (12.10) finds small clusters on every kind of map, and none in the 50 features themselves.

| You see | You may conclude |
| --- | --- |
| Two points side by side | They are probably similar: that is what trustworthiness measures |
| A large group far from the others | That its points belong together. Its area tells how many points it has, not how much they vary, and the gap around it tells nothing |
| A small, dense clump | Nothing about density |
| Many small clumps | Nothing, until a shuffled copy of the data looks different |
| Two groups that touch | A gradual change, or a map without room: look at the original features |

**Clustering on a map** is popular, and it can work very well. HDBSCAN, asked for clusters of at least 50 points, on the digits:

| Input | Clusters | Called noise | Agreement with the digits |
| --- | --- | --- | --- |
| 64 pixels | 2 | 55% | 0.059 |
| 10 principal components | 6 | 68% | 0.091 |
| 10 dimensions of UMAP | 11 | 2% | 0.904 |
| Shuffled pixels | 0 | 100% |  |
| 10 dimensions of UMAP, from shuffled pixels | 3 | 72% |  |

The agreement is the adjusted Rand index. UMAP packs neighbours tightly and leaves gaps, which is what a density method needs. It also packs what does not belong together: the last line finds three clusters in data that have none. So two rules hold for clusters that come from a map. Repeat everything on a copy with shuffled columns, and expect to find nothing there. And check the clusters in the original features before you name them.

### 5. The settings: `settings.py`

The same three measures as in the table of maps above, for the digits:

| Map | Neighbours kept | Trustworthiness | Distances kept |
| --- | --- | --- | --- |
| t-SNE, perplexity 5 | 0.542 | 0.991 | 0.524 |
| t-SNE, perplexity 15 | 0.584 | 0.992 | 0.489 |
| t-SNE, perplexity 30 (default) | 0.583 | 0.993 | 0.505 |
| t-SNE, perplexity 100 | 0.540 | 0.990 | 0.500 |
| t-SNE, perplexity 300 | 0.478 | 0.986 | 0.537 |
| UMAP, 5 neighbours | 0.491 | 0.987 | 0.534 |
| UMAP, 15 neighbours (default) | 0.451 | 0.986 | 0.518 |
| UMAP, 50 neighbours | 0.395 | 0.982 | 0.499 |
| UMAP, 200 neighbours | 0.369 | 0.980 | 0.479 |
| UMAP, 15 neighbours, `min_dist` 0 | 0.428 | 0.985 | 0.525 |
| UMAP, 15 neighbours, `min_dist` 0.99 | 0.423 | 0.979 | 0.541 |

The settings matter less than their reputation suggests. The usual advice says that more neighbours show more of the global arrangement. In this measure they do not: with 200 neighbours UMAP keeps fewer neighbours, and the distances are no better either. `min_dist` changes how tight the clumps look and little else. So keep the defaults, make two or three more maps with other values and other seeds, and believe what all of them show.

### Common mistakes

1. **Raw units.** PCA follows the feature with the largest numbers, as k-means does (12.10). Standardize features with different units. Leave pixels and other features in one unit alone.
2. **Reading sizes and distances from t-SNE or UMAP.** The method makes them equal.
3. **90% of the variance by habit.** The number says nothing about structure, and nothing about the model that comes next.
4. **Reducing before the split.** The test data then help to choose the directions. With discriminant directions, which see the labels, this ruins the evaluation. Put the reduction into the pipeline.
5. **t-SNE as a step before a model.** It has no rule for new points. Use PCA, or UMAP with `transform`.
6. **One map from one seed.** Whatever changes with the seed is not in the data.
7. **A random start.** Start from PCA, the default in scikit-learn (Theory, result 5).
8. **Clusters on a map without a control.** Shuffle the columns and run the same steps again.
9. **`TruncatedSVD` in place of PCA.** It does not subtract the mean, so its first component mostly points at the mean. For sparse data, `PCA(svd_solver="arpack")` centres without filling the matrix.
10. **Updating umap-learn in the middle of a project.** The pipeline of 0.6 draws other maps than that of 0.5. Set `compatibility_layout` explicitly and pin the version.

## [L3–L4] Rust

Two crates. `reduce-rs` has no dependencies: PCA that computes only the components it needs, FastICA, and t-SNE with a tree that spares most of the pairs. `reduce-ext` runs the published crates on the same data. Both read the files that `export_for_rust.py` writes.

| Crate | Version | Role here |
| --- | --- | --- |
| `reduce-rs` | this chapter | PCA, FastICA, t-SNE; 7 tests, timings |
| `linfa-reduction`, `linfa-ica`, `linfa-tsne` | 0.9.0 | PCA, FastICA, t-SNE after Barnes and Hut |
| `bhtsne` | 0.7.14 | t-SNE with a tree or with the Fourier transform |
| `manifolds-rs` | 0.13.0 | t-SNE and UMAP |

### The library

`lib.rs` holds the matrix, the inner product and a small random number generator.

```rust
//! Dimensionality reduction without dependencies: PCA, FastICA and t-SNE.

use std::{fs, io, ops::Range, path::Path};

pub mod ica;
pub mod pca;
pub mod tsne;

/// A matrix, stored row by row.
#[derive(Clone, Debug, PartialEq)]
pub struct Matrix {
    pub data: Vec<f64>,
    pub cols: usize,
}

impl Matrix {
    pub fn new(data: Vec<f64>, cols: usize) -> Self {
        assert!(cols > 0 && data.len().is_multiple_of(cols));
        Self { data, cols }
    }

    pub fn zeros(rows: usize, cols: usize) -> Self {
        Self::new(vec![0.0; rows * cols], cols)
    }

    pub fn rows(&self) -> usize {
        self.data.len() / self.cols
    }

    pub fn row(&self, i: usize) -> &[f64] {
        &self.data[i * self.cols..][..self.cols]
    }

    pub fn row_mut(&mut self, i: usize) -> &mut [f64] {
        &mut self.data[i * self.cols..][..self.cols]
    }

    pub fn iter(&self) -> impl Iterator<Item = &[f64]> {
        self.data.chunks_exact(self.cols)
    }

    pub fn head(&self, rows: usize) -> Self {
        Self::new(self.data[..rows * self.cols].to_vec(), self.cols)
    }

    /// The product with the transpose of `other`: all inner products of two rows.
    pub fn dots(&self, other: &Matrix) -> Matrix {
        let data = self
            .iter()
            .flat_map(|a| other.iter().map(move |b| dot(a, b)));
        Matrix::new(data.collect(), other.rows())
    }

    /// The matrix product.
    pub fn times(&self, other: &Matrix) -> Matrix {
        let mut out = Matrix::zeros(self.rows(), other.cols);
        for (i, a) in self.iter().enumerate() {
            for (&factor, b) in a.iter().zip(other.iter()) {
                add_scaled(out.row_mut(i), factor, b);
            }
        }
        out
    }

    /// Reads numbers separated by commas, one row per line, without a header.
    pub fn read_csv(path: impl AsRef<Path>) -> io::Result<Self> {
        let text = fs::read_to_string(path)?;
        let cols = text
            .lines()
            .next()
            .map_or(1, |line| line.split(',').count());
        let numbers = text
            .split(['\n', ','])
            .filter(|t| !t.is_empty())
            .map(str::parse);
        let data = numbers
            .collect::<Result<_, _>>()
            .map_err(io::Error::other)?;
        Ok(Self::new(data, cols))
    }

    /// Reads little-endian 32-bit floats.
    pub fn read_f32(path: impl AsRef<Path>, cols: usize) -> io::Result<Self> {
        let bytes = fs::read(path)?;
        let numbers = bytes.as_chunks::<4>().0.iter();
        let data = numbers.map(|b| f64::from(f32::from_le_bytes(*b)));
        Ok(Self::new(data.collect(), cols))
    }
}

/// Adds in eight lanes, which lets the compiler use vector instructions.
pub fn dot(a: &[f64], b: &[f64]) -> f64 {
    let (a, b) = (a.as_chunks::<8>(), b.as_chunks::<8>());
    let mut sums = [0.0; 8];
    for (x, y) in a.0.iter().zip(b.0) {
        for ((s, x), y) in sums.iter_mut().zip(x).zip(y) {
            *s += x * y;
        }
    }
    let rest: f64 = a.1.iter().zip(b.1).map(|(x, y)| x * y).sum();
    sums.iter().sum::<f64>() + rest
}

pub fn add_scaled(out: &mut [f64], factor: f64, x: &[f64]) {
    for (o, x) in out.iter_mut().zip(x) {
        *o += factor * x;
    }
}

/// Cuts 0..n into ranges of nearly equal length, one for each thread.
pub fn share(n: usize, threads: usize) -> Vec<Range<usize>> {
    (0..threads)
        .map(|t| n * t / threads..n * (t + 1) / threads)
        .collect()
}

/// A small generator of random numbers (SplitMix64).
pub struct Rng(pub u64);

impl Rng {
    /// Uniform between 0 and 1.
    pub fn uniform(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
    }

    /// Normal with mean 0 and variance 1 (Box and Muller).
    pub fn normal(&mut self) -> f64 {
        let radius = (-2.0 * (1.0 - self.uniform()).ln()).sqrt();
        radius * (std::f64::consts::TAU * self.uniform()).cos()
    }
}
```

`pca.rs` works in two steps. The covariance matrix costs about n·p²/2 multiplications, so they are arranged with care: 128 rows at a time are turned on their side, and every entry becomes an inner product of two short stretches of memory. Each thread adds up its own share of the rows. Of the eigenvectors only k are needed. A random subspace, multiplied by the matrix again and again, turns towards the largest ones, and Jacobi’s method solves the small problem that is left inside the subspace.

```rust
//! Principal component analysis: the covariance matrix, and its largest eigenvalues by
//! repeated multiplication of a random subspace.

use crate::{Matrix, Rng, add_scaled, dot, share};
use std::thread;

pub struct Pca {
    pub mean: Vec<f64>,
    /// One direction per row, the one with the largest variance first.
    pub components: Matrix,
    pub variances: Vec<f64>,
    /// The sum of the variances of all features.
    pub total: f64,
}

impl Pca {
    pub fn fit(x: &Matrix, k: usize, threads: usize) -> Self {
        let mut mean = vec![0.0; x.cols];
        for row in x.iter() {
            add_scaled(&mut mean, 1.0 / x.rows() as f64, row);
        }
        let covariance = covariance(x, &mean, threads);
        let total = (0..x.cols).map(|j| covariance.row(j)[j]).sum();
        let (variances, components) = largest_eigen(&covariance, k);
        Self {
            mean,
            components,
            variances,
            total,
        }
    }

    pub fn transform(&self, x: &Matrix) -> Matrix {
        let shift: Vec<f64> = self.components.iter().map(|c| dot(c, &self.mean)).collect();
        let mut z = x.dots(&self.components);
        for row in z.data.chunks_exact_mut(shift.len()) {
            add_scaled(row, -1.0, &shift);
        }
        z
    }

    pub fn inverse(&self, z: &Matrix) -> Matrix {
        let mut x = z.times(&self.components);
        for row in x.data.chunks_exact_mut(self.mean.len()) {
            add_scaled(row, 1.0, &self.mean);
        }
        x
    }
}

/// Every thread adds up its share of the rows, 128 at a time: a block is turned on its side,
/// so that every entry of the matrix is an inner product of two short stretches of memory.
fn covariance(x: &Matrix, mean: &[f64], threads: usize) -> Matrix {
    const BLOCK: usize = 128;
    let p = x.cols;
    let part = |rows: std::ops::Range<usize>| {
        let (mut sum, mut side) = (Matrix::zeros(p, p), vec![0.0; p * BLOCK]);
        for first in rows.clone().step_by(BLOCK) {
            let len = BLOCK.min(rows.end - first);
            for r in 0..len {
                for (j, (v, m)) in x.row(first + r).iter().zip(mean).enumerate() {
                    side[j * BLOCK + r] = v - m;
                }
            }
            let column = |j: usize| &side[j * BLOCK..][..len];
            for i in 0..p {
                for (j, s) in sum.row_mut(i).iter_mut().enumerate().skip(i) {
                    *s += dot(column(i), column(j));
                }
            }
        }
        sum
    };
    let mut sum = Matrix::zeros(p, p);
    thread::scope(|scope| {
        let parts = share(x.rows(), threads)
            .into_iter()
            .map(|rows| scope.spawn(|| part(rows)));
        for handle in parts.collect::<Vec<_>>() {
            add_scaled(&mut sum.data, 1.0, &handle.join().unwrap().data);
        }
    });
    for i in 0..p {
        for j in i..p {
            let value = sum.data[i * p + j] / (x.rows() - 1) as f64;
            (sum.data[i * p + j], sum.data[j * p + i]) = (value, value);
        }
    }
    sum
}

/// The k largest eigenvalues of a symmetric matrix and their vectors. A random subspace that is
/// multiplied by the matrix again and again turns towards the largest ones; inside it, a small
/// matrix is solved exactly.
pub fn largest_eigen(a: &Matrix, k: usize) -> (Vec<f64>, Matrix) {
    let size = (2 * k + 10).min(a.cols);
    let mut rng = Rng(1);
    let random = (0..size * a.cols).map(|_| rng.normal()).collect();
    let mut q = orthogonal_rows(Matrix::new(random, a.cols));
    for _ in 0..500 {
        let image = q.dots(a);
        let (values, turn) = eigen(q.dots(&image));
        let (vectors, images) = (turn.times(&q), turn.times(&image));
        let worst = (0..k).map(|i| {
            let mut rest = images.row(i).to_vec();
            add_scaled(&mut rest, -values[i], vectors.row(i));
            dot(&rest, &rest).sqrt()
        });
        if worst.fold(0.0, f64::max) < 1e-11 * values[0] {
            let mut vectors = vectors.head(k);
            vectors
                .data
                .chunks_exact_mut(a.cols)
                .for_each(point_forward);
            return (values[..k].to_vec(), vectors);
        }
        q = orthogonal_rows(images);
    }
    panic!("no convergence")
}

/// Makes the entry with the largest size positive, as scikit-learn does.
fn point_forward(v: &mut [f64]) {
    if v.iter()
        .fold(0.0, |a: f64, &b| if b.abs() > a.abs() { b } else { a })
        < 0.0
    {
        v.iter_mut().for_each(|v| *v = -*v);
    }
}

/// Gram and Schmidt, twice for the sake of rounding errors.
fn orthogonal_rows(mut q: Matrix) -> Matrix {
    for i in 0..q.rows() {
        let (done, rest) = q.data.split_at_mut(i * q.cols);
        let v = &mut rest[..q.cols];
        for _ in 0..2 {
            for u in done.chunks_exact(q.cols) {
                add_scaled(v, -dot(u, v), u);
            }
        }
        let length = dot(v, v).sqrt();
        v.iter_mut().for_each(|v| *v /= length);
    }
    q
}

/// All eigenvalues of a small symmetric matrix, the largest first, and their vectors in rows:
/// Jacobi's method, which turns two axes at a time until nothing is left off the diagonal.
pub fn eigen(mut a: Matrix) -> (Vec<f64>, Matrix) {
    let n = a.cols;
    let mut v = Matrix::zeros(n, n);
    (0..n).for_each(|i| v.data[i * n + i] = 1.0);
    let scale = dot(&a.data, &a.data).sqrt();
    for _ in 0..60 {
        let mut turned = false;
        for i in 0..n {
            for j in i + 1..n {
                let off = a.data[i * n + j];
                if off.abs() <= 1e-17 * scale {
                    continue;
                }
                turned = true;
                let ratio = (a.data[j * n + j] - a.data[i * n + i]) / (2.0 * off);
                let t = ratio.signum() / (ratio.abs() + ratio.hypot(1.0));
                let c = 1.0 / t.hypot(1.0);
                let s = t * c;
                for r in 0..n {
                    let (x, y) = (a.data[r * n + i], a.data[r * n + j]);
                    (a.data[r * n + i], a.data[r * n + j]) = (c * x - s * y, s * x + c * y);
                }
                turn_rows(&mut a, i, j, c, s);
                turn_rows(&mut v, i, j, c, s);
            }
        }
        if !turned {
            break;
        }
    }
    let mut order: Vec<usize> = (0..n).collect();
    order.sort_by(|&i, &j| a.row(j)[j].total_cmp(&a.row(i)[i]));
    let vectors = order.iter().flat_map(|&i| v.row(i).to_vec()).collect();
    (
        order.iter().map(|&i| a.row(i)[i]).collect(),
        Matrix::new(vectors, n),
    )
}

fn turn_rows(m: &mut Matrix, i: usize, j: usize, c: f64, s: f64) {
    let (upper, lower) = m.data.split_at_mut(j * m.cols);
    let rows = upper[i * m.cols..][..m.cols]
        .iter_mut()
        .zip(&mut lower[..m.cols]);
    for (x, y) in rows {
        (*x, *y) = (c * *x - s * *y, s * *x + c * *y);
    }
}
```

`ica.rs` whitens with PCA and then repeats the fixed-point step of the formal setup for all directions at once. After every round, the directions are made orthonormal together, so that no direction is favoured over another.

```rust
//! Independent component analysis by the fixed point of FastICA.

use crate::{
    Matrix, add_scaled, dot,
    pca::{Pca, eigen},
};

pub struct Ica {
    pub mean: Vec<f64>,
    /// Sources are the products of its rows with a centred point.
    pub unmixing: Matrix,
    pub rounds: usize,
}

impl Ica {
    /// As many sources as `start` has rows. Stops when no direction turns any more.
    pub fn fit(x: &Matrix, start: &Matrix, tolerance: f64) -> Self {
        let (n, k) = (x.rows() as f64, start.cols);
        let pca = Pca::fit(x, k, 1);
        let mut whitening = pca.components;
        for (row, variance) in whitening.data.chunks_exact_mut(x.cols).zip(&pca.variances) {
            let scale = row[0].signum() / (variance * (n - 1.0) / n).sqrt();
            row.iter_mut().for_each(|v| *v *= scale);
        }
        let z = project(x, &pca.mean, &whitening);
        let (mut w, mut rounds) = (orthonormal(start), 0);
        loop {
            rounds += 1;
            let (mut new, mut slope) = (Matrix::zeros(k, k), vec![0.0; k]);
            for row in z.iter() {
                for (j, slope) in slope.iter_mut().enumerate() {
                    let g = dot(w.row(j), row).tanh();
                    *slope += (1.0 - g * g) / n;
                    add_scaled(new.row_mut(j), g / n, row);
                }
            }
            for (j, slope) in slope.iter().enumerate() {
                add_scaled(new.row_mut(j), -slope, w.row(j));
            }
            let new = orthonormal(&new);
            let turned = new
                .iter()
                .zip(w.iter())
                .map(|(a, b)| (dot(a, b).abs() - 1.0).abs());
            let largest = turned.fold(0.0, f64::max);
            w = new;
            if largest < tolerance || rounds == 1000 {
                let unmixing = w.times(&whitening);
                return Self {
                    mean: pca.mean,
                    unmixing,
                    rounds,
                };
            }
        }
    }

    pub fn sources(&self, x: &Matrix) -> Matrix {
        project(x, &self.mean, &self.unmixing)
    }
}

fn project(x: &Matrix, mean: &[f64], directions: &Matrix) -> Matrix {
    let mut z = x.dots(directions);
    let shift = Matrix::new(mean.to_vec(), mean.len()).dots(directions);
    z.data
        .chunks_exact_mut(shift.cols)
        .for_each(|row| add_scaled(row, -1.0, &shift.data));
    z
}

/// The nearest matrix with orthonormal rows: (w w')^(-1/2) w.
fn orthonormal(w: &Matrix) -> Matrix {
    let (values, vectors) = eigen(w.dots(w));
    let mut scaled = vectors.clone();
    for (row, value) in scaled.data.chunks_exact_mut(w.rows()).zip(values) {
        row.iter_mut().for_each(|v| *v /= value.sqrt());
    }
    let transposed = |m: &Matrix| {
        let data = (0..m.cols)
            .flat_map(|j| m.iter().map(move |row| row[j]))
            .collect();
        Matrix::new(data, m.rows())
    };
    transposed(&vectors).times(&scaled).times(w)
}
```

`tsne.rs` makes the two sums of the gradient cheap. **The attraction** acts only between a point and its 3 · perplexity nearest neighbours; beyond them the shares are nearly 0. **The repulsion** acts between all pairs, but a far group of points pushes almost like one heavy point at its centre (Barnes and Hut, 1986; van der Maaten, 2014). A tree divides the map into squares and each square into quarters. When a square of width w is farther away than w/θ, its centre stands for all its points; otherwise the walk goes on to its parts. The work falls from n² to about n · log n. With θ = 0 every pair is computed, which is how the tests check the rest.

Each cell stores where the next cell outside of it begins, so the walk through the tree is a single loop over an array, without recursion and without a stack.

```rust
//! t-SNE with the approximation of Barnes and Hut (van der Maaten, 2014): the attraction acts
//! between neighbours only, and the repulsion of a far group of points is that of its centre.

use crate::{Matrix, share};
use std::{cmp::Ordering, collections::BinaryHeap, thread};

type Point = [f64; 2];

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Neighbour {
    pub d2: f64,
    pub index: usize,
}

impl Eq for Neighbour {}

impl PartialOrd for Neighbour {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

impl Ord for Neighbour {
    fn cmp(&self, other: &Self) -> Ordering {
        self.d2
            .total_cmp(&other.d2)
            .then(self.index.cmp(&other.index))
    }
}

/// The k nearest points of point i, by comparing it with all others. A sum of squares is given
/// up once it exceeds the worst neighbour so far: after PCA the first features hold most of it.
pub fn nearest(x: &Matrix, i: usize, k: usize) -> Vec<Neighbour> {
    let (point, mut heap) = (x.row(i), BinaryHeap::with_capacity(k + 1));
    let mut worst = f64::INFINITY;
    for (index, other) in x.iter().enumerate().filter(|&(j, _)| j != i) {
        let mut d2 = 0.0;
        for (a, b) in point.chunks(8).zip(other.chunks(8)) {
            d2 += a.iter().zip(b).map(|(a, b)| (a - b) * (a - b)).sum::<f64>();
            if d2 >= worst {
                break;
            }
        }
        if d2 < worst {
            heap.push(Neighbour { d2, index });
            if heap.len() > k {
                heap.pop();
            }
            if heap.len() == k {
                worst = heap.peek().map_or(worst, |n| n.d2);
            }
        }
    }
    heap.into_sorted_vec()
}

/// Shares of the neighbours that count as `perplexity` many: a binary search on the bandwidth.
fn shares(near: &[Neighbour], perplexity: f64) -> Vec<f64> {
    let (mut low, mut high, mut beta) = (0.0, f64::INFINITY, 1.0);
    let mut p = Vec::new();
    for _ in 0..100 {
        p = near
            .iter()
            .map(|n| (-beta * (n.d2 - near[0].d2)).exp())
            .collect();
        let sum: f64 = p.iter().sum();
        p.iter_mut().for_each(|p| *p /= sum);
        let logs = p.iter().filter(|&&p| p > 0.0).map(|p| -p * p.ln());
        let entropy: f64 = logs.sum();
        if (entropy - perplexity.ln()).abs() < 1e-10 {
            break;
        }
        if entropy > perplexity.ln() {
            low = beta
        } else {
            high = beta
        }
        beta = if high.is_finite() {
            (low + high) / 2.0
        } else {
            2.0 * beta
        };
    }
    p
}

/// The joint probabilities p_ij, for every point i the pairs (j, p_ij).
pub struct Affinities(pub Vec<Vec<(usize, f64)>>);

impl Affinities {
    pub fn new(x: &Matrix, perplexity: f64, threads: usize) -> Self {
        let n = x.rows();
        let k = (3.0 * perplexity) as usize + 1;
        let near = in_parallel(n, threads, |i| {
            let near = nearest(x, i, k.min(n - 1));
            let shares = shares(&near, perplexity);
            near.iter()
                .zip(shares)
                .map(|(n, p)| (n.index, p))
                .collect::<Vec<_>>()
        });
        let mut joint = vec![Vec::new(); n];
        for (i, row) in near.iter().enumerate() {
            for &(j, p) in row {
                joint[i].push((j, p / (2 * n) as f64));
                joint[j].push((i, p / (2 * n) as f64));
            }
        }
        for row in &mut joint {
            row.sort_by_key(|&(j, _)| j);
            row.dedup_by(|b, a| {
                a.0 == b.0 && {
                    a.1 += b.1;
                    true
                }
            });
        }
        Self(joint)
    }
}

/// A square of the map: the centre and the number of its points, and the place of the next
/// cell that is not a part of it. The parts of a cell follow it directly.
struct Cell {
    centre: Point,
    count: f64,
    width2: f64,
    next: usize,
}

struct Tree(Vec<Cell>);

impl Tree {
    fn new(mut points: Vec<Point>) -> Self {
        let bounds = |axis: usize| {
            let values = || points.iter().map(|p| p[axis]);
            (
                values().fold(f64::INFINITY, f64::min),
                values().fold(f64::NEG_INFINITY, f64::max),
            )
        };
        let ((left, right), (bottom, up)) = (bounds(0), bounds(1));
        let mut tree = Self(Vec::with_capacity(2 * points.len()));
        tree.fill(
            &mut points,
            [left, bottom],
            (right - left).max(up - bottom) * 1.000_001,
        );
        tree
    }

    /// Adds a cell and divides it into quarters, until a cell holds a single point, or several
    /// at the same place.
    fn fill(&mut self, points: &mut [Point], [x, y]: Point, width: f64) {
        let (at, count) = (self.0.len(), points.len() as f64);
        let sum = points
            .iter()
            .fold([0.0; 2], |s, p| [s[0] + p[0], s[1] + p[1]]);
        let centre = sum.map(|s| s / count);
        let single = points.len() == 1 || width < 1e-12;
        let width2 = if single { 0.0 } else { width * width };
        self.0.push(Cell {
            centre,
            count,
            width2,
            next: at + 1,
        });
        if single {
            return;
        }
        let half = width / 2.0;
        let middle = split(points, 1, y + half);
        let (below, above) = points.split_at_mut(middle);
        for (row, y) in [(below, y), (above, y + half)] {
            let middle = split(row, 0, x + half);
            let (left, right) = row.split_at_mut(middle);
            for (part, x) in [(left, x), (right, x + half)] {
                if !part.is_empty() {
                    self.fill(part, [x, y], half);
                }
            }
        }
        self.0[at].next = self.0.len();
    }

    /// The repulsion that acts on p, and the sum of Student's t over all other points.
    fn repulsion(&self, p: Point, theta: f64) -> (Point, f64) {
        let (mut force, mut sum) = ([0.0; 2], -1.0); // the point itself adds 1 below
        let mut at = 0;
        while let Some(cell) = self.0.get(at) {
            let d = [p[0] - cell.centre[0], p[1] - cell.centre[1]];
            let d2 = d[0] * d[0] + d[1] * d[1];
            if cell.width2 <= theta * theta * d2 {
                let t = 1.0 / (1.0 + d2);
                sum += cell.count * t;
                force[0] += cell.count * t * t * d[0];
                force[1] += cell.count * t * t * d[1];
                at = cell.next;
            } else {
                at += 1;
            }
        }
        (force, sum)
    }
}

/// Moves the points with a smaller coordinate to the front and returns their number.
fn split(points: &mut [Point], axis: usize, value: f64) -> usize {
    let mut front = 0;
    for i in 0..points.len() {
        if points[i][axis] < value {
            points.swap(i, front);
            front += 1;
        }
    }
    front
}

pub struct Settings {
    pub steps: usize,
    /// 0 compares all points; a cell counts as one point if its width is less than theta times
    /// its distance.
    pub theta: f64,
    pub threads: usize,
}

/// The gradient of KL(P || Q), with an attraction that is `strength` times too strong.
pub fn gradient(y: &[Point], p: &Affinities, strength: f64, set: &Settings) -> Vec<Point> {
    let tree = Tree::new(y.to_vec());
    let parts = in_parallel(y.len(), set.threads, |i| {
        let mut pull = [0.0; 2];
        for &(j, p) in &p.0[i] {
            let d = [y[i][0] - y[j][0], y[i][1] - y[j][1]];
            let t = p / (1.0 + d[0] * d[0] + d[1] * d[1]);
            pull = [pull[0] + t * d[0], pull[1] + t * d[1]];
        }
        (pull, tree.repulsion(y[i], set.theta))
    });
    let total: f64 = parts.iter().map(|(_, (_, sum))| sum).sum();
    let force = |(pull, (push, _)): (Point, (Point, f64))| {
        [0, 1].map(|a| 4.0 * (strength * pull[a] - push[a] / total))
    };
    parts.into_iter().map(force).collect()
}

/// The divergence KL(P || Q).
pub fn divergence(y: &[Point], p: &Affinities, set: &Settings) -> f64 {
    let tree = Tree::new(y.to_vec());
    let sums = in_parallel(y.len(), set.threads, |i| tree.repulsion(y[i], set.theta).1);
    let total: f64 = sums.iter().sum();
    let pairs =
        p.0.iter()
            .enumerate()
            .flat_map(|(i, row)| row.iter().map(move |r| (i, r)));
    let loss = pairs.map(|(i, &(j, p))| {
        let d2 = (y[i][0] - y[j][0]).powi(2) + (y[i][1] - y[j][1]).powi(2);
        p * (p * total * (1.0 + d2)).ln()
    });
    loss.sum()
}

/// Gradient descent with momentum and a gain for every coordinate, from the places `y`.
pub fn fit(p: &Affinities, mut y: Vec<Point>, set: &Settings) -> Vec<Point> {
    const EARLY: usize = 250;
    let rate = (y.len() as f64 / 48.0).max(50.0);
    let mut state = vec![[(0.0, 1.0); 2]; y.len()];
    for step in 0..set.steps {
        let (strength, momentum) = if step < EARLY {
            (12.0, 0.5)
        } else {
            (1.0, 0.8)
        };
        if step == EARLY {
            state.fill([(0.0, 1.0); 2]);
        }
        let g = gradient(&y, p, strength, set);
        for ((y, state), g) in y.iter_mut().zip(&mut state).zip(&g) {
            for ((y, (update, gain)), g) in y.iter_mut().zip(state).zip(g) {
                let turned = *update * g < 0.0;
                *gain = if turned {
                    *gain + 0.2
                } else {
                    f64::max(*gain * 0.8, 0.01)
                };
                *update = momentum * *update - rate * *gain * g;
                *y += *update;
            }
        }
    }
    y
}

/// Calls `f` for every number below n on several threads; the results stay in order.
pub fn in_parallel<T: Send>(n: usize, threads: usize, f: impl Fn(usize) -> T + Sync) -> Vec<T> {
    let work = |rows: std::ops::Range<usize>| rows.map(&f).collect::<Vec<_>>();
    thread::scope(|scope| {
        let parts = share(n, threads)
            .into_iter()
            .map(|rows| scope.spawn(|| work(rows)));
        let parts: Vec<_> = parts.collect();
        parts
            .into_iter()
            .flat_map(|part| part.join().unwrap())
            .collect()
    })
}
```

### Tests

Seven tests of the public interface: the two coins of the worked example come out of the two microphones; the principal components of the digits agree with scikit-learn’s to 10⁻⁸, with one thread and with three; from the same start, FastICA finds scikit-learn’s three signals in the mixture; the eigenvectors of a random matrix put it together again; the search finds the same neighbours as a full sort; the gradient of t-SNE is the slope of its divergence, and the tree with θ = 0.5 changes it by less than 5%; and the map of the digits is as good as scikit-learn’s.

```text
running 7 tests
test eigenvectors_put_a_matrix_together_again ... ok
test ica_matches_scikit_learn_on_the_heartbeat ... ok
test the_gradient_is_the_slope_of_the_divergence ... ok
test pca_matches_scikit_learn_on_the_digits ... ok
test the_search_finds_the_nearest_points ... ok
test two_coins_come_out_of_two_microphones ... ok
test the_map_of_the_digits_is_as_good_as_scikit_learns ... ok

test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 2.01s
```

### What the Rust runs show

**PCA** of 70,000 pictures with 784 features, down to 50 components; ranges over four runs:

| Program | One thread | Two threads |
| --- | --- | --- |
| `reduce-rs`, 64-bit numbers | 5.5–7.6 s | 3.8–5.5 s |
| scikit-learn, `covariance_eigh`, 32-bit numbers |  | 0.49–0.65 s |

Both keep 86.3% of the variance, and the scores of the digits agree with scikit-learn’s to 10⁻¹⁰. scikit-learn is about eight times faster, because the covariance matrix is a single matrix product, and the library below NumPy has been tuned for exactly that: wide vector instructions, blocks that fit the caches, and numbers of half the size. `linfa-reduction` finds the same variances to 10⁻¹³.

**ICA.** From the same start, the three signals of the heartbeat example come out like scikit-learn’s to 10⁻⁸, after 7 rounds. `linfa-ica` draws its own start and finds the same signals for each of three seeds.

**t-SNE,** perplexity 30 and 1,000 steps, and one UMAP for comparison. Each entry gives the share of the ten nearest neighbours kept, and the time:

| Program | 1,797 digits | 10,000 pictures | 70,000 pictures |
| --- | --- | --- | --- |
| `reduce-rs`, all pairs (θ = 0) | 0.585 in 9.4–10.2 s |  |  |
| `reduce-rs`, tree (θ = 0.5) | 0.585 in 1.9 s | 0.476 in 16–18 s | 0.391 in 229–250 s |
| `linfa-tsne`, tree | 0.58–0.59 in 6.5–7.2 s | 0.46 in 44–49 s |  |
| `manifolds-rs`, tree | 0.589 in 1.7–2.1 s | 0.475 in 14–16 s |  |
| `manifolds-rs`, Fourier | 0.586 in 2.9–3.5 s | 0.472 in 7.6–8.6 s | 0.372 in 30–38 s |
| `bhtsne`, tree | 0.54 in 1.2–1.5 s | 0.32 in 8.6–10.1 s |  |
| `bhtsne`, Fourier | 0.54 in 1.6–2.2 s | 0.32 in 5.5–6.5 s | 0.15 in 70–82 s |
| `manifolds-rs`, UMAP | 0.387 in 0.15–0.22 s | 0.264 in 0.74–0.79 s | 0.120 in 3.3–4.2 s |

The two times of `reduce-rs` for the digits leave out the search for neighbours, a fraction of a second.

- **The tree costs nothing but a little code.** On the digits it keeps as many neighbours as the computation with all pairs, in a fifth of the time.
- **Three times as fast as scikit-learn** at 10,000 points, where scikit-learn’s own tree takes 50–53 s, with the same neighbours kept as the best of the crates.
- **At 70,000 points the grid wins.** The Fourier transform of `manifolds-rs` needs about a seventh of the time of our tree, and keeps a little less (0.372 against 0.391).

**`bhtsne` 0.7.14 stops too early,** and one line repairs it. Its maps keep far fewer neighbours than all others, and the gap grows with the data. The reason is the learning rate. Recent versions set it to n/48, which is scikit-learn’s formula. But scikit-learn’s gradient contains the factor 4 of derivation 6 and the crate’s does not, so every step is four times too small. The gains, which speed up steady movements, may not exceed 2 either. After 1,000 steps the map is not finished. `learning_rate.rs` tries larger rates; the table gives the neighbours kept:

| Points | Automatic rate: n/48, at least 50 | n/12 | n/3 | n |
| --- | --- | --- | --- | --- |
| 1,797 digits | 0.538 | 0.566 | 0.586 | 0.585 |
| 10,000 pictures | 0.325 | 0.407 | 0.454 | 0.472 |
| 70,000 pictures | 0.150 | 0.228 | 0.311 | 0.365 |

So set `learning_rate(n)` yourself. openTSNE, whose gradient lacks the factor too, uses n/12 in the first phase and n after it. `linfa-tsne` is not affected: it builds on version 0.5.12 of the crate, with a fixed rate of 200. The development version of `bhtsne` still had the formula on December 22, 2026, and a search of its issue tracker that day found no report of it.

## [L4] Theory and proofs

Six results about what these methods can promise. Each one comes with an experiment; the scripts are in the [code bundle](code/).

### 1. When is a component real?

PCA always returns components, also from pure noise. How strong must a true direction be before it shows? Take noise of variance 1 in p features and one direction with the extra variance s. When n and p grow together with the ratio γ = p/n, the first component has a sharp threshold at s = √γ (Baik, Ben Arous and Péché, 2005; Paul, 2007). Its variance λ₁ and its angle θ to the true direction tend to

```math
\lambda_1 \to (1 + s)\Bigl(1 + \frac{\gamma}{s}\Bigr), \qquad \cos^2\theta \to \frac{1 - \gamma/s^2}{1 + \gamma/s} \qquad (s \gt \sqrt{\gamma})
```

```math
\lambda_1 \to (1 + \sqrt{\gamma})^2, \qquad \cos^2\theta \to 0 \qquad (s \leq \sqrt{\gamma})
```

Below the threshold, the first component is noise. It points nowhere near the true direction, and its variance is the one that pure noise gives as well: 4 for as many features as points, although every single direction has the variance 1. Above the threshold two errors remain: the direction is off, and the variance is reported too large. With 400 points, 400 features and s = 2, the true variance is 3 and `spiked.py` finds 4.56 (predicted 4.50), with cos²θ = 0.505 (predicted 0.500).

![Below the threshold, the first component has nothing to do with the true direction. spiked.csv and spiked_curve.csv from spiked.py · means of 10 to 160 data sets](images/5-below-the-threshold-the-first-component.png)

*spiked.csv and spiked\_curve.csv from spiked.py · means of 10 to 160 data sets*

The smallest extra variance that can be seen is therefore √(p/n):

| Points | Features | Smallest visible extra variance |
| --- | --- | --- |
| 10,000 | 100 | 0.10 |
| 1,000 | 100 | 0.32 |
| 400 | 400 | 1 |
| 100 | 10,000 | 10 |

The last line is the usual shape of a study with 100 patients and 10,000 genes. A direction must carry ten times the variance of the noise before PCA has any chance to see it.

### 2. ICA finds the sources, unless two of them are normal

Comon (1994) proved that a mixture of independent sources determines the mixing matrix up to order, sign and scale, provided that at most one source is normal. When the kurtosis of the sources is not 0, the proof is short. Let κ(y) = E\[y⁴\] − 3 for a variable with mean 0 and variance 1. Expand the fourth power of a weighted sum of independent sources; all terms with an odd power vanish, and for weights with Σ w\_j² = 1 the rest is

```math
\kappa\Bigl( \sum_j w_j s_j \Bigr) = \sum_j w_j^4 \, \kappa(s_j), \qquad \text{so} \qquad \Bigl| \kappa\Bigl( \sum_j w_j s_j \Bigr) \Bigr| \le \max_j |\kappa(s_j)| \sum_j w_j^4 \le \max_j |\kappa(s_j)|
```

The second step uses w\_j⁴ ≤ w\_j². Equality needs Σ w\_j⁴ = 1, which means that a single weight is ±1 and all others are 0. So the direction with the most extreme kurtosis is a source, and every true mixture is closer to normal than the most extreme of its parts. Take this source away and repeat the argument at right angles to it. With two normal sources, κ is 0 for both and for all their mixtures, and the argument has nothing to hold on to. ∎

How much data does it take? `identifiability.py` mixes two sources of the same shape and measures how many degrees FastICA is off. A guess would be off by 22.5 degrees on average:

| Shape of the sources | Excess kurtosis | 1,000 points | 10,000 points | 100,000 points |
| --- | --- | --- | --- | --- |
| Uniform | −1.20 | 1.22° | 0.34° | 0.12° |
| Laplace | 3.00 | 1.41° | 0.60° | 0.14° |
| Closer to normal | 0.23 | 12.25° | 2.98° | 0.92° |
| Closer still | 0.11 | 16.78° | 7.93° | 2.24° |
| Normal | 0 | 20.99° | 24.31° | 21.55° |

Ten times as many points make the error about three times smaller, as for any mean. The closer the sources are to normal, the more points it takes, and for normal sources no number is enough.

### 3. What no flat map can keep

**Distances.** Take n points at equal distances from each other. In many dimensions this is common: points of pure noise come close to it (1.11). Draw them on a flat map, and let 1 be the smallest distance on the map and D the largest. Discs of radius 1/2 around the points do not overlap, and all of them lie inside a set of diameter D + 1. No flat set of a given diameter is larger than the disc, so the area is at most π(D + 1)²/4. The n discs have the area nπ/4 together. So n ≤ (D + 1)², or

```math
\frac{\text{largest distance}}{\text{smallest distance}} \;\ge\; \sqrt{n} - 1
```

For 1,000 points at equal distances, every flat map has some distances at least 30 times as long as others. ∎

**Neighbours.** Let the point c be the nearest neighbour of both a and b. Then the side ab is the longest of the triangle, so its opposite angle at c is at least 60 degrees. Six such angles fill a circle: on a flat map, no point can be the nearest neighbour of more than six others. ∎ In many dimensions there is room for many more:

| Data | Most points that share a nearest neighbour | Nearest neighbours that every flat map must lose |
| --- | --- | --- |
| 1,797 digits | 6 | none |
| 10,000 pictures of clothes | 29 | at least 2.2% |
| 5,000 points of noise, 50 features | 43 | at least 13.7% |
| 5,000 points of noise, 500 features | 136 | at least 36.6% |

### 4. t-SNE cannot show how strong the clusters are

For every data set with groups there are others with the same groups, but as weak as you like, that have exactly the same t-SNE maps (Bergam, Snoeck and Verma, 2025). The proof fits into a few lines. Add a constant c to all squared distances. In the probabilities p\_{j|i}, the factor exp(−c/2σ\_i²) then appears in the numerator and in every term of the denominator, and cancels. So for every width σ\_i the probabilities and their entropy are what they were, the perplexity selects the same widths, and everything that follows from P is unchanged: the loss, its gradient, the map. The new distances exist: give every point one more feature of its own, with the value √(c/2) for this point and 0 for all others. As c grows, all distances become alike and the silhouette sinks to 0. ∎

`same_map.py` does this to the digits:

| Constant c | Distances in the data | Silhouette in the data | On the map of t-SNE | On the map of UMAP | Variance that PCA reports to keep |
| --- | --- | --- | --- | --- | --- |
| 0 | 5.3 to 77.0 | 0.163 | 0.555 | 0.644 | 28.5% |
| 1,000 | 32.1 to 83.3 | 0.097 | 0.555 | 0.672 | 20.2% |
| 10,000 | 100.1 to 126.2 | 0.022 | 0.555 | 0.668 | 5.6% |

The three pictures of t-SNE are the same, whether the digits differ clearly or are all nearly equally far from each other. UMAP uses distances and not their squares, so its picture moves a little, but it looks just as convincing. (Its first value is not the 0.628 of the table of maps, because the 1,797 private features, all 0 for c = 0, are enough to move its points a little.) PCA draws the same picture three times as well, because a private feature for every point adds the same variance to every direction. The difference is that PCA says so: it reports to keep 5.6% of the variance instead of 28.5%.

The same paper shows that outliers are hidden too. However far away a point is in the data, its distance from the rest of the map is bounded, and in practice it usually stands right beside the others.

### 5. The start decides where groups land

Between two groups that lie well apart, all p\_ij are practically 0. The loss then holds no information on which groups are close to each other: only the repulsion acts between them, and it does not depend on their distance in the data. Their arrangement must come from somewhere else, and it comes from the start (Kobak and Linderman, 2021). `start_matters.py` puts ten groups in a row and compares the distances of their centres with those on the map, for ten data sets:

| Method | Random start | Default start | Start from PCA |
| --- | --- | --- | --- |
| t-SNE, scikit-learn | −0.05 | 0.43 (PCA) | 0.43 |
| UMAP | 0.02 | 0.82 (recursive) | 0.96 |
| UMAP, as in 0.5 | 0.03 | 0.32 (spectral) | 0.61 |

The numbers are median rank correlations. From a random start, the arrangement of the groups has nothing to do with the data. From PCA, a good part of it survives.

The first phase of t-SNE is no accident either. While the attraction is too strong, gradient descent behaves like repeated multiplication by the matrix of the neighbour graph, which is spectral clustering (Linderman and Steinerberger, 2019). For groups that are well separated, there is a proof that this phase finds them (Arora, Hu and Kothari, 2018).

### 6. One family with one dial

t-SNE, UMAP and older spectral methods look very different on paper. In practice they differ mostly in the balance between attraction and repulsion (Böhm, Berens and Kobak, 2022; Damrich, Böhm, Hamprecht and Kobak, 2023). `spectrum.py` multiplies the attraction in t-SNE by a constant. The last column compares the map with a **Laplacian eigenmap** (Belkin and Niyogi, 2003), which uses two eigenvectors of the neighbour graph and nothing else:

| Map of the digits | Neighbours kept | Trustworthiness | Silhouette | Correlation with the eigenmap |
| --- | --- | --- | --- | --- |
| t-SNE | 0.586 | 0.993 | 0.557 | 0.604 |
| t-SNE, attraction × 2 | 0.498 | 0.990 | 0.629 | 0.770 |
| UMAP, as in 0.5 | 0.492 | 0.989 | 0.619 | 0.788 |
| t-SNE, attraction × 4 | 0.403 | 0.981 | 0.656 | 0.823 |
| t-SNE, attraction × 32 | 0.285 | 0.938 | 0.435 | 0.902 |
| Laplacian eigenmap | 0.280 | 0.937 | 0.375 | 1 |

With twice the attraction, t-SNE has the numbers of UMAP. With 32 times, it is nearly the eigenmap. No setting is the right one: little attraction shows fine detail, much attraction shows the coarse outline and gradual changes.

## [L4] At scale and in production

What does a reduction cost when the data grow, and what happens when new data arrive? `timings.py` and the two crates measure the first on the pictures of clothes, up to 70,000 with 784 features each. Times are ranges over four runs on a machine with two cores.

### PCA: the shape of the table decides

With many more rows than columns, the covariance matrix is small and costs a single matrix product. With tens of thousands of columns, that matrix alone would take gigabytes (3.2 GB for 20,000 features), and only the wanted components are worth computing. The solver `auto` of scikit-learn decides by the shape: the covariance matrix for up to 1,000 features and more than ten times as many rows, otherwise the randomized method (1.3) for large tables and few components.

| Solver in scikit-learn | What it computes | 70,000 × 784 | 2,000 × 20,000 |
| --- | --- | --- | --- |
| `covariance_eigh` | The covariance matrix, then all its eigenvectors | 0.49–0.65 s |  |
| `randomized` | A random subspace, refined a few times | 1.9–2.5 s | 1.1–1.3 s |
| `arpack` | Only the wanted components, by iteration | 4.5–5.6 s | 2.7–3.2 s |
| `full` | All components | 4.8–6.2 s | 13.8–15.0 s |
| `IncrementalPCA` | One batch of 2,000 rows after the other | 13.3–15.7 s |  |

Fifty components in every case, and every solver keeps the same share of the variance to within 0.04 percentage points. `IncrementalPCA` is the slowest, but it never holds more than one batch in memory.

### A sample is enough: `sample_size.py`

Fifty components from a sample of the pictures, and the variance of 10,000 new pictures that they keep:

| Pictures to fit | 100 | 300 | 1,000 | 3,000 | 10,000 | 60,000 |
| --- | --- | --- | --- | --- | --- | --- |
| Variance kept | 79.1% | 83.0% | 85.1% | 85.8% | 86.1% | 86.2% |

Beyond some ten rows per feature, more data hardly change the result. So data that do not fit into memory are rarely a problem for PCA: draw a sample at random. If every row must count, the covariance matrix is a sum over the rows, and each machine can add up its own part, as each thread does in `pca.rs`.

### Maps: how they avoid n²

A map maker has two jobs that naively compare all pairs: finding the neighbours in the data, and pushing all points apart on the map.

| Job | t-SNE | UMAP |
| --- | --- | --- |
| Neighbours in the data | 90 per point (3 times the perplexity): exact in scikit-learn, approximate in openTSNE for large data | 15 per point: exact below 4,096 points, approximate from there on |
| Pushing apart | A tree, about n log n (Rust section), or interpolation on a grid with the Fourier transform, about n (Linderman et al., 2019) | A few random points for every tie, about n |
| Rounds | 750 in openTSNE, 1,000 in scikit-learn | 500 up to 10,000 points, 200 beyond |

scikit-learn uses the tree at every size. openTSNE changes to the grid at 10,000 points.

Maps of the pictures of clothes, all from their first 50 principal components:

![The new UMAP maps 70,000 pictures in four seconds, t-SNE needs minutes. fit_times.csv from runs/fit_times.py · fastest of the four runs · t-SNE in reduce-rs includes the search for neighbours](images/6-the-new-umap-maps-70-000.png)

*fit\_times.csv from runs/fit\_times.py · fastest of the four runs · t-SNE in reduce-rs includes the search for neighbours*

- **UMAP 0.6 is the fastest by far.** It maps 70,000 pictures in 4.1–6.0 s, seven to nine times faster than the pipeline of 0.5 with 33–41 s.
- **t-SNE costs minutes.** openTSNE needs 124–154 s for 70,000 pictures. scikit-learn needs 50–53 s for 10,000 already; `reduce-rs` takes 16–18 s for these, and 229–250 s for all.
- **PaCMAP** lies in between, with 21–34 s.

### The larger the data, the less a map keeps: `new_points.py`

Maps of 60,000 pictures, and 10,000 new pictures placed on them:

| Map | Neighbours kept | New pictures: their ten nearest name the right kind |
| --- | --- | --- |
| 50 components, no map | 1 | 0.858 |
| 2 components | 0.020 | 0.529 |
| t-SNE, openTSNE | 0.394 | 0.815 |
| UMAP, as in 0.5 | 0.140 | 0.765 |
| UMAP | 0.155 | 0.772 |

Of the ten nearest neighbours of a digit, t-SNE kept 58% among 1,797 points. Among 60,000 it keeps 39%, and UMAP less than half of that. The plane does not grow with the data. The groups still come out: for more than three quarters of the new pictures, the ten nearest on a map name the right kind. A large map is a picture of groups, no longer one of neighbours.

### New points and an alarm: `drift.py`

A fitted PCA is a mean and k directions, here 51 × 784 numbers, and a new point is one multiplication. The maps have no formula. To place a point, UMAP and openTSNE search its neighbours among all the old points and then move it until it fits, so the whole training set has to be kept and served. For 10,000 new pictures on a map of 70,000, that takes UMAP 0.4–0.5 s and openTSNE 2.7–3.8 s. The multiplication of PCA takes 0.02 s.

PCA also comes with an alarm that needs no labels: the squared distance of a point to the plane of the components, the part of it that the model cannot express. `drift.py` fits 50 components on nine kinds of clothes and leaves out the bags. The limits are those that 99% of the training data stay below, for one picture and for the mean of 100 pictures:

| What arrives | Mean loss | Single pictures above the limit | Batches of 100 above the limit |
| --- | --- | --- | --- |
| New pictures of the nine kinds | 8.7 | 1.0% | 2.2% |
| Bags, never seen before | 19.0 | 9.2% | 100% |
| Pictures moved by two pixels | 16.0 | 5.3% | 100% |
| Pictures a tenth brighter | 10.5 | 2.2% | 83.3% |
| Pictures with a little noise | 16.0 | 3.5% | 100% |

A single picture says little. A hundred of them say a lot, even about a change that hardly shows to the eye.

## [L5] Architecture and trade-offs

A reduction is rarely the product. It stands in front of a model, a search index or a chart, and when it changes, everything behind it changes too. That matters more than which method it is.

### Do you need one at all?

| What you want | Often better than a reduction |
| --- | --- |
| A tree model on hundreds of features | Nothing: trees pick their features themselves (12.8, 12.9) |
| A linear model on many features | A penalty (12.2), which leaves every feature its name |
| To know which features matter | A sparse model, or importance measures (12.9): a component mixes them all |
| To show that groups exist | Clustering in the original features, with a check of its stability (12.10) |
| To show how two quantities are related | A scatter plot of these two |
| To save time or memory, to remove noise, to find sources, or to look at many features at once | A reduction |

### Which method?

| Situation | Choose | Why |
| --- | --- | --- |
| A model or a search comes next | PCA | One multiplication, can be undone, tells you what is lost |
| The same, and there are classes | Discriminant analysis, or let the model learn its own reduction | Keeps what separates the classes |
| Word counts and other sparse tables | `TruncatedSVD`, or PCA with the solver `arpack` | The zeros stay unstored |
| Several sensors record a mixture | ICA | The only one that aims at sources |
| Only distances are known | Classical multidimensional scaling | Needs no features |
| Lengths must hold for data that are not there yet | A random projection (1.11) | Nothing to fit, and a guarantee |
| A map of a few thousand points | t-SNE, started from PCA | Keeps the most neighbours |
| A map of many points, or one that new points will join | UMAP, or openTSNE | Fast, with a rule for new points |
| Gradual changes rather than groups | PCA first, then UMAP | More attraction shows the large outline (Theory, result 6) |

### Which library?

| Need | Python | Rust |
| --- | --- | --- |
| PCA | scikit-learn; `IncrementalPCA` when every row counts and memory does not suffice | `reduce-rs` or `linfa-reduction` |
| ICA | scikit-learn, with several seeds | `linfa-ica`, with several seeds |
| t-SNE | openTSNE; scikit-learn for small data without new points | `manifolds-rs`; `bhtsne` only with `learning_rate(n)`; `reduce-rs` up to some 10,000 points |
| UMAP | umap-learn with `compatibility_layout=False` for new projects, `True` for old ones | `manifolds-rs` |

### Decisions around the reduction

- **Fit once, or again?** The axes of a reduction are an interface. After a new fit, component 3 means something else, and every model, threshold and index behind it has to be made again. Fit again on purpose, when the alarm of `drift.py` says so, and version the reduction together with what follows it.
- **Where does it live?** Inside the pipeline of the model that uses it. A shared table of “the 50 components” looks thrifty until one team fits it again and five others notice.
- **How much may be lost?** Set the limit in the currency of the next step, such as recall at ten or the accuracy, not as a share of the variance.
- **Can the result be explained?** A decision that rests on component 7 rests on every feature. Where people are owed reasons, keep the features.
- **Maps in a product.** Keep the map fixed, place new points on it, and draw it anew only on purpose, starting from the old places (exercise 14).
- **Maps in a report.** State the method, the settings, the number of points and the share of neighbours kept. Show a second map from another seed. Draw no conclusion from distances, sizes or density, and confirm every group in the original features.

### Running it

- **Save** the mean, the components, the scaling, the order of the features, the number type and the versions of the libraries. For a map, save the training points too: without them, no new point finds its place.
- **Test** that a hundred stored points get the same scores after every update, to six digits. The sign of a component may flip between solvers and versions, and a model behind it will not forgive that.
- **Monitor** the squared distance to the plane, per batch. It moves before the accuracy does, and it needs no labels.
- **Do not call it anonymous.** `inverse_transform` turns the scores back into something very close to the original. On a map, a lone dot is a person.

## [L6] Frontier

Four questions are open and busy: what a map may be used for, how short an embedding can be, what linear directions say about neural networks, and when independent parts can be found at all. Several results below are preprints of 2026; treat their numbers as claims of their authors.

### Maps on trial

Maps made with t-SNE and UMAP fill the journals of cell biology, and since 2023 their use has been disputed. Chari and Pachter (2023) find the distortions so large that such maps do harm in exploratory work; one may as well press the data into the shape of an elephant. Lause, Berens and Kobak (2024) answer that the wrong thing was measured: the maps do not keep distances, but they do keep neighbours and known classes, and that is useful. The numbers of this chapter fit both sides.

Theory has since drawn a line: a map of t-SNE cannot tell strong groups from weak ones, and it hides outliers (Bergam, Snoeck and Verma, 2025; Theory, result 4). And two new tools show which parts of a map to trust:

- **Leave one out.** Liu, Ma and Zhong (2025) take one point out, keep the rest of the map, and ask where any point put in its place would land. That turns the map into a function of the whole space, and this function jumps. One kind of jump exaggerates the gaps between clusters, the other creates small structures that do not exist. Two scores for every point show who is affected.
- **Ghosts.** GhostUMAP2 (Jung, Fujiwara and Jo, 2026) gives points several copies that start in slightly different places. Where the copies end far apart, the position is mostly chance.

A review by 21 authors, among them the makers of UMAP and openTSNE, collects good practice for low-dimensional maps (de Bodt et al., arXiv, 2025).

### UMAP is being rebuilt

Version 0.6 of umap-learn (November 2026) holds two pipelines. Unless you ask for the new one with `compatibility_layout=False`, it runs the old one and warns that this will change. The new pipeline builds the start from coarse to fine, anchored to a PCA of the data, moves the points with the Adam optimizer, and aims the repulsion at points that are close on the map. It runs in parallel and still gives the same map for the same seed.

In this chapter’s tests it is several times faster (At scale) and arranges groups more faithfully, 0.82 against 0.32 (Theory, result 5). It also keeps fewer neighbours, 0.451 against 0.493. Do not compare maps from the two pipelines side by side.

### How short can an embedding be?

Search engines store embeddings of several hundred to a few thousand numbers, by the million and by the billion. Half the length means half the memory and about half the time. Two ways lead there:

- **PCA afterwards:** fit it on a sample of your own vectors and multiply.
- **Training for it:** Matryoshka representation learning (Kusupati et al., 2022) trains a model so that the first 64, 128 or 256 numbers are good embeddings on their own. Whoever needs less cuts off the rest.

Kuffo and Boncz (arXiv, July 2026) compare both inside a search index, where the vectors are clustered into cells (12.10). Components that hold 60 to 70% of the variance were enough to find cells within 1% of the best quality. At the same length, PCA beat cutting for all three models that had been trained to be cut. With 64 of the 1,536 numbers of OpenAI’s embeddings, a search through 1% of the data found 94.1% of the true neighbours when the cells came from PCA, 91.1% when they came from cutting, and 95.2% when they came from all the numbers. A general model cannot know how your documents are spread; a PCA of your own data does. The experiment shortens the vectors only to build the cells. For the final ranking, more numbers are needed.

### ICA looks into networks

Inside a language model, every neuron takes part in many features. Sparse autoencoders (Cunningham et al., 2023) learn a large dictionary of directions of which only a few are active at a time, and many of these directions can be named. ICA has had the same aim for 30 years: a source that is silent most of the time has a high kurtosis.

Liu, Han, Wiegreffe and Huang (arXiv, October 2026) fit FastICA to the activations of three language models with up to 9 billion weights, in 1 to 13 minutes each. Of 150 components that they checked, 80 to 84% could be described with high confidence. In tasks that allow only a few directions, the components beat those of PCA and come close to sparse autoencoders. One limit remains: ICA finds at most as many directions as the activations have numbers, while a dictionary can be many times larger. The authors recommend it as a first look, not as a replacement.

### Independent parts of a nonlinear mixture

The guarantee of ICA (Theory, result 2) needs a linear mixture. For an arbitrary one there are always infinitely many solutions (Hyvärinen and Pajunen, 1999). The same obstacle stands in the way of networks that promise to find “the” factors behind pictures without any labels (Locatello et al., 2019).

More information removes it. If the sources also depend on something that is observed, such as the time or a class, they can be recovered from nonlinear mixtures as well (Hyvärinen, Sasaki and Turner, 2019), for example with a variational autoencoder (Khemakhem et al., 2020).

### Open questions

- Can a map show its own uncertainty, as error bars do for a mean?
- Which measure of a map agrees with what later turns out to be true?
- When does training for short embeddings beat a PCA of your own data?
- Which directions inside a network belong to the network, and which to the method that found them?

## Summary

### Key results

- Dimensionality reduction describes points by fewer numbers. PCA keeps the spread, ICA takes mixtures apart, t-SNE and UMAP keep neighbours. Decide first what the reduction is for.
- PCA is the singular value decomposition of the centred data. What it keeps and what it loses add up to the total variance, and it is the only method here that tells you how much was lost.
- ICA whitens the data and turns them until the coordinates are as far from normal as possible. It finds the sources up to order, sign and scale, unless two or more of them are normal.
- t-SNE compares probabilities of being neighbours in the data and on the map. UMAP does nearly the same with a weighted graph and random repulsion. The two differ mostly in how strongly neighbours attract each other.
- The number of components depends on the aim: cross-validation before a model, shuffled columns for structure, the accepted error for compression. 90% of the variance is a habit.
- On maps of t-SNE and UMAP, neighbours can mostly be trusted. Distances between groups, their sizes and their density cannot, and small clumps appear even in noise.
- A component is real only if its extra variance exceeds √(p/n) times that of the noise. Below that, PCA returns noise that looks like structure.
- No flat map can keep equal distances or crowded neighbourhoods. t-SNE draws the same map for clear groups and for groups that hardly differ, and where the groups land is decided by the start.
- PCA needs only a sample, places new points with one multiplication, and comes with an alarm for changed data.

### Numbers from this chapter

| Result | Value | Source |
| --- | --- | --- |
| Worked example | Variances 9 and 1; the two coins come back after a turn of 45° | `worked_example.py` |
| The digits on a flat map: neighbours kept | PCA 0.118, UMAP 0.451, t-SNE 0.583 | `maps.py` |
| Silhouette of the ten digits | 0.163 in the data, 0.555 on the map of t-SNE, 0.628 on that of UMAP | `maps.py` |
| Five true components, 90% rule | Never right in 100 data sets; typically 22 | `components.py` |
| Five nearest neighbours on clothes, test pictures | 0.862 with 200 components, 0.855 with all 784 pixels | `before_a_model.py` |
| A heartbeat under hum and breath | Correlation 0.698 at the best electrode, 0.835 after PCA, 0.997 after ICA | `heartbeat.py` |
| A distance or a width that is 5 times as large | About as large as the other on the maps of t-SNE and UMAP (1.00 and 1.01 times) | `reading_maps.py` |
| Extra variance 2, with 400 points and 400 features | cos²θ = 0.505; theory 0.500 | `spiked.py` |
| 5,000 points of noise with 500 features | One is the nearest neighbour of 136 others; a flat map loses at least 36.6% of the nearest neighbours | `flat_maps.py` |
| 10,000 added to all squared distances | Silhouette of the data from 0.163 to 0.022, map of t-SNE unchanged | `same_map.py` |
| Arrangement of ten groups, rank correlation | t-SNE −0.05 from a random start and 0.43 from PCA; UMAP 0.02 and 0.96 | `start_matters.py` |
| 10,000 new pictures on a map of 60,000 | Right kind for 0.815 with t-SNE and 0.772 with UMAP, against 0.858 without a map | `new_points.py` |
| A kind of clothes never seen before | Raises the alarm for 9.2% of single pictures and for every batch of 100 | `drift.py` |
| 50 components of 70,000 pictures | 0.49–0.65 s from the covariance matrix, 4.8–6.2 s with the full decomposition | `timings.py` |
| A map of 70,000 pictures | UMAP 4.1–6.0 s, UMAP as in 0.5 33–41 s, openTSNE 124–154 s | `timings.py` |
| t-SNE of 10,000 pictures | `reduce-rs` 16–18 s, scikit-learn 50–53 s | `reduce-rs`, `timings.py` |
| `bhtsne` on 70,000 pictures, neighbours kept | 0.150 with its automatic learning rate, 0.365 with the rate n | `learning_rate.rs` |

### Formula sheet

| Concept | Formula |
| --- | --- |
| PCA | X = USVᵀ for centred X; scores US, variances λ\_j = s\_j²/(n − 1) |
| Share kept | (λ₁ + … + λ\_k)/(λ₁ + … + λ\_p) |
| Probabilistic PCA | σ² = mean of λ\_{k+1}, …, λ\_p |
| Inner products from distances | G = −½ J D² J with J = I − 11ᵀ/n |
| Whitening | z\_j = score\_j/√λ\_j |
| Step of FastICA | w ← E\[z g(wᵀz)\] − E\[g′(wᵀz)\] w, then length 1; g = tanh |
| Kurtosis of a mixture | κ(Σ w\_j s\_j) = Σ w\_j⁴ κ(s\_j) for Σ w\_j² = 1 |
| t-SNE, data | p\_{j\|i} ∝ exp(−‖x\_i − x\_j‖²/2σ\_i²); p\_ij = (p\_{j\|i} + p\_{i\|j})/2n |
| t-SNE, map | q\_ij ∝ 1/(1 + ‖y\_i − y\_j‖²) |
| Perplexity | exp(entropy of p\_{j\|i} over j) |
| Gradient of t-SNE | 4 Σ\_j (p\_ij − q\_ij)(y\_i − y\_j)/(1 + ‖y\_i − y\_j‖²) |
| UMAP, data | w\_{j\|i} = exp(−(d\_ij − ρ\_i)/σ\_i); tie a + b − ab |
| UMAP, map | v = 1/(1 + a d^{2b}) |
| Trustworthiness | 1 − 2/(nk(2n − 3k − 1)) · Σ max(0, r(i, j) − k) over the neighbours on the map |
| First component, s > √γ, γ = p/n | λ₁ → (1 + s)(1 + γ/s); cos²θ → (1 − γ/s²)/(1 + γ/s) |
| n points at equal distances on a flat map | largest/smallest distance ≥ √n − 1 |

### Glossary

| Term | Meaning |
| --- | --- |
| Component | A direction that PCA or ICA has found |
| Score | The coordinate of a point along a component |
| Embedding | The new numbers of a point, or of all points |
| Whitening | Rescaling the scores so that every direction has variance 1 |
| Source | One of the independent signals behind a mixture |
| Excess kurtosis | The mean fourth power of a standardized variable minus 3; 0 for a normal one |
| Affinity | The weight or probability with which two points count as neighbours |
| Perplexity | The number of neighbours that count, in effect |
| Early exaggeration | The first phase of t-SNE, with an attraction that is several times too strong |
| Trustworthiness | How far the neighbours on a map are neighbours in the data |
| Crowding | The lack of room in the plane for all points at a middle distance |
| Hub | A point that is the nearest neighbour of many others |
| Laplacian eigenmap | A map made of eigenvectors of the neighbour graph |
| Reconstruction error | The squared distance between a point and what the scores give back |
| Matryoshka embedding | An embedding whose first numbers are a good shorter embedding |

### Cheat sheet

| Situation | What to do |
| --- | --- |
| Features in different units | Standardize, then PCA |
| A model comes next | PCA inside the pipeline, the number of components by cross-validation |
| There are labels | Try discriminant directions too |
| “How much structure is there?” | Compare with shuffled columns |
| Fewer rows than features | Believe a component only if its extra variance clearly exceeds √(p/n) times the noise |
| Mixed signals | ICA with several seeds and enough data |
| A picture of the data | Some 50 components of PCA, then t-SNE for a few thousand points, UMAP for more |
| Islands on a map | Repeat with other seeds and with shuffled columns, then check the original features |
| Distances or sizes matter | Measure them in the data, never on a map of t-SNE or UMAP |
| New points on an old map | `transform` of UMAP or openTSNE |
| Too many rows for PCA | Fit on a random sample |
| After the launch | Watch the squared distance to the plane, per batch |

## Exercises

Eighteen exercises, three per level. The numbers in the answer sketches are printed by `exercises_check.py` in the [code bundle](code/).

**L1: concepts**

1. Which method fits each task, and why? (a) 300 sensor readings per machine, as input for a nearest-neighbour model. (b) Four microphones in a room with three speakers. (c) One picture that shows 40,000 customer reviews by topic. (d) A table of travel times between 20 cities, to be drawn as a map.
2. On a UMAP map, group A is twice as wide as group B, and group C stands far away from both. A colleague concludes that A varies more than B, and that C is the most unusual group. What do you say?
3. A table has two unrelated features of variance 1, but the first one is stored in ten columns. What does PCA report, and what does that teach you?

**L2: computing**

4. Do PCA by hand for the points (2, 0), (0, 1), (−2, 0) and (0, −1), dividing by n. Give the variances, the share that one component keeps, and the place where the point (0, 1) comes back.
5. A point chooses its three neighbours with the probabilities 0.5, 0.25 and 0.25. What is the perplexity?
6. Six points are drawn on a map. Five keep their nearest neighbour. The sixth stands next to a point that is only its fourth nearest in the data. Compute the share of neighbours kept and the trustworthiness for k = 1.

**L3: deriving and building**

7. A fifth of all pixels of the digits is missing at random. Fill the gaps with PCA: start with the mean of the pixel, fit k components, replace the gaps by the reconstruction, and repeat. Which k works best?
8. Show that the gradients of t-SNE, added up over all points, give 0. What does that mean for the map?
9. Give new points a place on a finished t-SNE map: the mean place of their five nearest neighbours in the data. Test it on a fifth of the digits.

**L4: proving and estimating**

10. A study measures 5,000 genes in 200 patients. How strong must a direction be, compared with the noise, for PCA to see it? How strong with 2,000 patients? Check the first case by simulation.
11. m independent sources with the same excess kurtosis κ are added with equal weights. What is the excess kurtosis of the sum? Connect the result with the central limit theorem and with ICA.
12. Assume that no two distances are equal. Show that a point is the nearest neighbour of at most 2 others on a line and at most 5 in the plane. What about space?

**L5: designing**

13. One hundred million text embeddings with 768 numbers each are to be cut to 128. How much memory does that save, how do you fit the reduction, what does it cost, and how do you know that it is good enough?
14. A map of all support tickets is drawn anew every week, and its users complain that the islands move. Why do they, and what do you change?
15. An analyst shows a UMAP map with twelve islands and proposes twelve types of customers. Write down what you ask for before anyone acts on these types.

**L6: researching**

16. t-SNE does not notice a constant that is added to all squared distances. Does UMAP? Look at its weights first, then test them.
17. Reduce pictures of clothes to 64 numbers in three ways: PCA, a random projection, and 64 pixels drawn at random. How many of the ten nearest neighbours survive? When would you still take the random projection?
18. Cut squares of 12 × 12 pixels out of photographs and compute 64 principal and 64 independent components. Which are farther from normal? Draw both sets.

### Answer sketches

**1.** (a) PCA inside the pipeline: related measurements, a method that suffers from many features, and new points every day. (b) ICA, after PCA has reduced the four channels to three. (c) An embedding of the texts, PCA to some 50 components, then UMAP or t-SNE. (d) Classical multidimensional scaling: only distances are given.

**2.** Neither follows. UMAP gives every point about the same number of close neighbours, so width says nothing about spread, and where a group lands owes much to the start. Compute the spread and the distances in the original features.

**3.** Variances 10 and 1: the first component seems to hold 90.9% of everything. PCA counts columns, not ideas. Remove copies, or weight groups of features on purpose.

**4.** The variances are 2 along the first axis and 0.5 along the second. One component keeps 80%. The point (0, 1) comes back at (0, 0).

**5.** The entropy is 0.5 ln 2 + 2 · 0.25 ln 4 = 1.5 ln 2, so the perplexity is 2^1.5 = 2.83. Equal shares would give 3.

**6.** Neighbours kept: 5/6 = 0.833. The intruder has rank 4 and costs 4 − 1 = 3, so T(1) = 1 − 2 · 3/(6 · (12 − 3 − 1)) = 0.875.

**7.** k = 10. The root mean squared error of the missing pixels is 4.34 with the means, 3.44 with 5 components, 3.15 with 10, 3.41 with 20 and 4.38 with 40, no better than the means. Too many components copy the guesses that are already there. This is also the idea behind matrix completion in recommender systems (12.14).

**8.** The pair (i, j) contributes 4(p\_ij − q\_ij)(y\_i − y\_j)t\_ij to the gradient of point i and the same with the opposite sign to that of point j. The centre of the map therefore stays where it started. In the program the sum is 3 · 10⁻¹⁸, while single entries reach 9 · 10⁻⁴.

**9.** Five nearest neighbours on the map name 97.2% of the new digits correctly, against 98.1% in 64 dimensions. The rule costs one search. It fails quietly for a point that belongs to none of the groups: it lands somewhere between them.

**10.** The extra variance must exceed √(p/n) times the variance of the noise: 5.0 times with 200 patients, 1.58 times with 2,000. In simulations with 200, cos²θ is 0.00 for an extra variance of 2.5, 0.02 for 5, 0.21 for 10 and 0.42 for 20.

**11.** Each weight is 1/√m, so κ · m · (1/√m)⁴ = κ/m. Sums of 1, 2, 4 and 16 Laplace variables give 2.96, 1.49, 0.76 and 0.19. The central limit theorem says that mixtures look more and more normal. ICA goes the other way.

**12.** If c is the nearest neighbour of a and of b, then ab is strictly the longest side of the triangle, and the angle at c exceeds 60°. On a line two directions exist, in the plane fewer than 360/60 = 6 such angles fit. In space the answer is 12: the corners of an icosahedron are 63.4° apart, and 13 points never have all their angles above 60° (this is the kissing number problem).

**13.** 307 GB become 51 GB with 32-bit numbers. Fit on a random sample: a million vectors are more than enough for 768 features. The multiplication takes 2 · 10¹³ operations, minutes on one large machine. Measure recall: for some thousand queries, the share of the ten true neighbours that the short vectors still find, before and after re-ranking with the full ones. Send queries through the same matrix, and store its version with the index.

**14.** Every run starts anew. Two t-SNE maps of the digits from random starts differ by 0.78 after the best rotation and scaling, on a scale from 0 to 1. A run that starts from the old map ends within 0.001 of it. So start from last week’s places, put new tickets at the mean of their neighbours, and draw the map anew only when it no longer keeps the neighbours.

**16.** Hardly, but it is not blind. The nearest neighbours stay the same. The largest change of any weight is 0.050 for a constant of 1,000, 0.063 for 10,000 and 0.064 for 100,000. It stops growing because √(c + d²) ≈ √c + d²/(2√c): for a large c, UMAP works with squared distances, and those do not see the constant.

**17.** 75.3% with PCA, 60.8% with the random projection, 44.6% with random pixels. The random projection needs no data to fit, keeps its guarantee for whatever arrives later (1.11), and never has to be fitted again.

**18.** The independent components: a mean excess kurtosis of 28.2 against 15.0. Drawn as pictures, principal components are waves across the whole square, while independent ones are short edges at one place and in one direction, a famous result of Bell and Sejnowski (1997).

### Unsolved exercises

Exercise 15 has no sketch; the practice and architecture sections name the parts of an answer. Three more to try: add UMAP to `reduce-rs`, with the graph of `umap_scratch.py` and its layout by sampling; compute the threshold of `spiked.py` for noise that differs between the features and look for a rule that still works; and take a map from a paper in your own field and test one of its claims in the original features.

## Interview questions

Typical questions by level, with the points a strong answer makes.

### L2: junior

**What does PCA do, and how is it computed?** It finds directions at right angles along which the data spread most, and keeps the first k. Centre the data and take the singular value decomposition: the right singular vectors are the directions, and the squared singular values divided by n − 1 are the variances. No other set of k directions rebuilds the data with a smaller squared error. Standardize first when the features have different units.

**When would you use t-SNE or UMAP instead of PCA?** To look at data. They keep neighbours where PCA keeps the spread: on the digits, two components of PCA keep 12% of the ten nearest neighbours, t-SNE 58% and UMAP 45%. As a step before a model, PCA comes first: it is fast, it can be undone, and new points are one multiplication.

**How many components do you keep?** That depends on the aim. Before a model, cross-validate the number. To describe the structure, keep what is stronger than in shuffled columns. To compress, fix the error you accept. 90% of the variance is a habit, not a rule.

### L3: mid-level

**A UMAP map shows five clear islands. What can you conclude?** That points on the same island are mostly neighbours in the data. Not that there are five groups, not how far apart they are, and not how wide they are. I would redraw the map with other seeds and settings, make one from shuffled columns, look for the islands in the original features, and compare them with something that the map did not use.

**What is the difference between PCA and ICA?** PCA finds directions without correlation, in the order of their variance. ICA finds independent sources: it whitens the data first and then rotates them until the coordinates are as far from normal as possible. PCA is for compression, ICA for taking mixtures apart. ICA returns the sources in any order, with any sign and scale, and cannot separate two normal ones.

**Why does t-SNE use a curve with a long tail on the map?** In many dimensions, a point can have a great many others at a medium distance. A plane has no room for them. The long tail of Student’s t lets such pairs move farther apart on the map at little cost, which opens gaps between the groups. With a normal curve on both sides, everything crowds in the middle.

**Where can a reduction leak?** When it is fitted before the data are split: the test points then help to choose the directions. With PCA the damage is usually small, with methods that see the labels, such as discriminant analysis, it is large. Put the reduction into the pipeline, so that each fold fits its own.

### L4: senior

**You have 100 patients and 10,000 genes. What can the first principal component tell you?** Little, unless it is very strong. A direction shows only if its extra variance exceeds √(p/n) = 10 times that of the noise. Below that, the first component is noise, although it looks strong, and above it both its direction and its variance are off. I would compare with shuffled data, look for the date and the laboratory in the scores, and confirm the component in other patients.

**A colleague says that groups far apart on a t-SNE map are the most different. How do you answer?** Between groups that are well separated, all p\_ij are practically 0, so the loss does not know which of them are close. Where they land comes from the start. There is also a proof that strength does not show: add a constant to all squared distances, and the map stays the same while the groups become nearly indistinguishable. Measure the distances in the data.

**How do you place new points on an existing map?** With PCA by one multiplication. UMAP and openTSNE search the neighbours of the new points and move only these, while the old map stays fixed; scikit-learn’s `TSNE` cannot do it. On 10,000 new pictures of clothes, the ten nearest neighbours on the map named the kind correctly for 81.5% with openTSNE and 77.2% with UMAP, against 85.8% in 50 components. Watch for points that belong to no group: the map puts them somewhere anyway.

**When is reducing the features the wrong step?** Before tree models, which choose features themselves; when reasons for single decisions are needed, because a component mixes many features; when the classes differ in a direction with little variance; and when a penalty in the model does the same job.

### L5: staff and principal

**The embeddings behind our search are too large. What do you propose?** First the numbers: memory, delay, and the recall that the product needs. Then compare three ways on real queries: PCA fitted on our own vectors, cutting if the model was trained for it, and fewer bits per number. They can be combined, with a second ranking by the full vectors at the end. Queries and documents must pass through the same matrix, so its version belongs to the index, and changing it means building the index again. Check the recall for small groups of documents too, not only on average.

**The weekly customer map changes every time, and managers ask what happened. What do you change?** Probably nothing happened: every run starts anew. Keep the map fixed, place new customers on it, and start any redrawing from the old places. Better, ask which decision the map serves. If it is about groups, report stable segments with names and sizes (12.10) and keep the map as an illustration.

**A team wants to put PCA in front of a credit model. What are your concerns?** A component mixes dozens of features, so nobody can say why a customer was rejected. A protected attribute can hide in a harmless-looking component. All raw features must still be collected. And a refit changes the meaning of every input. I would first try a penalized model on features with names, and accept the reduction only for a gain that is worth these costs.

## Further reading

One recommendation per need, then everything else this chapter cites. Entries with a linked DOI were checked in PubMed.

| Source | Why read it | Level |
| --- | --- | --- |
| scikit-learn user guide, sections 2.2 Manifold learning and 2.5 Decomposing signals in components (scikit-learn.org) | Every method of this chapter except UMAP, with parameters and pictures | L2 |
| Shlens, “A tutorial on principal component analysis”, arXiv:1404.1100, 2014 | From a spring filmed by three cameras to the singular value decomposition | L2 |
| Wattenberg, Viégas and Johnson, “How to use t-SNE effectively”, Distill, 2016 | Interactive: change the perplexity and watch sizes and distances mislead you | L2 |
| Hyvärinen and Oja, “Independent component analysis: algorithms and applications”, Neural Networks 13(4–5):411–430, 2000, [DOI](<https://doi.org/10.1016/s0893-6080(00)00026-5>) | The clearest way into ICA, from two microphones to FastICA | L3 |
| Kobak and Berens, “The art of using t-SNE for single-cell transcriptomics”, Nature Communications 10:5416, 2019, [DOI](https://doi.org/10.1038/s41467-019-13056-x) | How to set up t-SNE for large data, with reasons | L3 |
| Healy and McInnes, “Uniform manifold approximation and projection”, Nature Reviews Methods Primers 4:82, 2024 | UMAP explained by its authors | L3 |
| Böhm, Berens and Kobak, “Attraction-repulsion spectrum in neighbor embeddings”, Journal of Machine Learning Research 23(95):1–32, 2022 | t-SNE, UMAP and Laplacian eigenmaps on one scale | L4 |
| Johnstone and Paul, “PCA in high dimensions: an orientation”, Proceedings of the IEEE 106(8):1277–1292, 2018, [DOI](https://doi.org/10.1109/JPROC.2018.2846730) | What becomes of PCA when there are as many features as points | L4 |
| Bergam, Snoeck and Verma, “t-SNE exaggerates clusters, provably”, arXiv:2510.07746, 2025 | Why a map cannot show how strong its clusters are | L4 |
| Chari and Pachter, “The specious art of single-cell genomics”, PLoS Computational Biology 19(8):e1011288, 2023, [DOI](https://doi.org/10.1371/journal.pcbi.1011288), with its correction of 2025, [DOI](https://doi.org/10.1371/journal.pcbi.1013655); and the answer of Lause, Berens and Kobak, “The art of seeing the elephant in the room: 2D embeddings of single-cell data do make sense”, 20(10):e1012403, 2024, [DOI](https://doi.org/10.1371/journal.pcbi.1012403) | A dispute worth reading from both sides | L5 |
| de Bodt et al., “Low-dimensional embeddings of high-dimensional data”, arXiv:2508.15929, 2025 | The state of the field, good practice and open problems | L5 |
| Khemakhem, Kingma, Monti and Hyvärinen, “Variational autoencoders and nonlinear ICA: a unifying framework”, AISTATS 2020, PMLR 108:2207–2216 | When a network can find the true factors | L6 |

Also cited:

- **PCA and its relatives.** Pearson, “On lines and planes of closest fit to systems of points in space”, Philosophical Magazine 2(11):559–572, 1901; Hotelling, “Analysis of a complex of statistical variables into principal components”, Journal of Educational Psychology 24:417–441 and 498–520, 1933; Torgerson, “Multidimensional scaling: I. Theory and method”, Psychometrika 17(4):401–419, 1952; Schölkopf, Smola and Müller, “Nonlinear component analysis as a kernel eigenvalue problem”, Neural Computation 10(5):1299–1319, 1998; Tipping and Bishop, “Probabilistic principal component analysis”, Journal of the Royal Statistical Society B 61(3):611–622, 1999; Halko, Martinsson and Tropp, “Finding structure with randomness”, SIAM Review 53(2):217–288, 2011.
- **How many components.** Horn, “A rationale and test for the number of factors in factor analysis”, Psychometrika 30:179–185, 1965, [DOI](https://doi.org/10.1007/BF02289447); Minka, “Automatic choice of dimensionality for PCA”, NIPS 13, 2000, pp. 598–604; Baik, Ben Arous and Péché, “Phase transition of the largest eigenvalue for nonnull complex sample covariance matrices”, Annals of Probability 33(5):1643–1697, 2005; Paul, “Asymptotics of sample eigenstructure for a large dimensional spiked covariance model”, Statistica Sinica 17:1617–1642, 2007; Gavish and Donoho, “The optimal hard threshold for singular values is 4/√3”, IEEE Transactions on Information Theory 60(8):5040–5053, 2014.
- **ICA.** Comon, “Independent component analysis, a new concept?”, Signal Processing 36(3):287–314, 1994; Bell and Sejnowski, “The ‘independent components’ of natural scenes are edge filters”, Vision Research 37(23):3327–3338, 1997, [DOI](<https://doi.org/10.1016/s0042-6989(97)00121-1>); Hyvärinen, “Fast and robust fixed-point algorithms for independent component analysis”, IEEE Transactions on Neural Networks 10(3):626–634, 1999, [DOI](https://doi.org/10.1109/72.761722); Hyvärinen and Pajunen, “Nonlinear independent component analysis: existence and uniqueness results”, Neural Networks 12(3):429–439, 1999, [DOI](<https://doi.org/10.1016/s0893-6080(98)00140-3>); Hyvärinen, Sasaki and Turner, “Nonlinear ICA using auxiliary variables and generalized contrastive learning”, AISTATS 2019; Locatello et al., “Challenging common assumptions in the unsupervised learning of disentangled representations”, ICML 2019; Cunningham et al., “Sparse autoencoders find highly interpretable features in language models”, arXiv:2309.08600, 2023; Liu, Han, Wiegreffe and Huang, “ICA Lens: non-Gaussianity reveals interpretable directions in language models”, arXiv:2606.11722, 2026.
- **Maps.** Barnes and Hut, “A hierarchical O(N log N) force-calculation algorithm”, Nature 324:446–449, 1986; Tenenbaum, de Silva and Langford, “A global geometric framework for nonlinear dimensionality reduction”, Science 290:2319–2323, 2000, [DOI](https://doi.org/10.1126/science.290.5500.2319); Venna and Kaski, “Neighborhood preservation in nonlinear projection methods: an experimental study”, ICANN 2001, pp. 485–491; Belkin and Niyogi, “Laplacian eigenmaps for dimensionality reduction and data representation”, Neural Computation 15(6):1373–1396, 2003; van der Maaten and Hinton, “Visualizing data using t-SNE”, Journal of Machine Learning Research 9:2579–2605, 2008; van der Maaten, “Accelerating t-SNE using tree-based algorithms”, Journal of Machine Learning Research 15:3221–3245, 2014; McInnes, Healy and Melville, “UMAP: uniform manifold approximation and projection for dimension reduction”, arXiv:1802.03426, 2018; Arora, Hu and Kothari, “An analysis of the t-SNE algorithm for data visualization”, COLT 2018 (arXiv:1803.01768); Linderman and Steinerberger, “Clustering with t-SNE, provably”, SIAM Journal on Mathematics of Data Science 1(2):313–332, 2019, [DOI](https://doi.org/10.1137/18m1216134); Linderman, Rachh, Hoskins, Steinerberger and Kluger, “Fast interpolation-based t-SNE for improved visualization of single-cell RNA-seq data”, Nature Methods 16:243–245, 2019, [DOI](https://doi.org/10.1038/s41592-018-0308-4); Kobak and Linderman, “Initialization is critical for preserving global data structure in both t-SNE and UMAP”, Nature Biotechnology 39:156–157, 2021, [DOI](https://doi.org/10.1038/s41587-020-00809-z); Damrich and Hamprecht, “On UMAP’s true loss function”, NeurIPS 2021 (arXiv:2103.14608); Wang, Huang, Rudin and Shaposhnik, “Understanding how dimension reduction tools work”, Journal of Machine Learning Research 22(201):1–73, 2021; Damrich, Böhm, Hamprecht and Kobak, “From t-SNE to UMAP with contrastive learning”, ICLR 2023; Liu, Ma and Zhong, “Assessing and improving reliability of neighbor embedding methods: a map-continuity perspective”, Nature Communications 16:5037, 2025, [DOI](https://doi.org/10.1038/s41467-025-60434-9); Jung, Fujiwara and Jo, “GhostUMAP2: measuring and analyzing (r,d)-stability of UMAP”, IEEE Transactions on Visualization and Computer Graphics 32(1):353–362, 2026, [DOI](https://doi.org/10.1109/TVCG.2025.3633894).
- **Embeddings and data.** Kusupati et al., “Matryoshka representation learning”, NeurIPS 2022 (arXiv:2205.13147); Kuffo and Boncz, “Stop indexing at full precision: revisiting clustering for vector embeddings”, arXiv:2608.14648, 2026; Moody and Mark, “The impact of the MIT-BIH arrhythmia database”, IEEE Engineering in Medicine and Biology Magazine 20(3):45–50, 2001, [DOI](https://doi.org/10.1109/51.932724); Xiao, Rasul and Vollgraf, “Fashion-MNIST: a novel image dataset for benchmarking machine learning algorithms”, arXiv:1708.07747, 2017.

---

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.10 Clustering](../10-clustering/README.md) · [12.12 Probabilistic models →](../12-probabilistic-models/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
