"""The numbers in the answer sketches of the exercises."""

import numpy as np
from scipy.spatial import KDTree
from scipy.stats import norm
from sklearn.cluster import KMeans, SpectralClustering
from sklearn.datasets import load_digits
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.mixture import GaussianMixture
from sklearn.model_selection import KFold

from data import Array, penguins, quakes, standardize
from density import dbscan
from high_dimension import error, predicted
from kmeans import lloyd, squared_distances


def silhouette(x: Array, labels: Array) -> Array:
    """(b - a) / max(a, b): a is the mean distance to the others in the own cluster, b the
    lowest mean distance to the points of another cluster."""
    d = np.sqrt(squared_distances(x, x))
    sizes = np.bincount(labels)
    sums = np.column_stack([d[:, labels == c].sum(axis=1) for c in range(len(sizes))])
    own = np.arange(len(x)), labels
    a = sums[own] / (sizes[labels] - 1)
    means = sums / sizes
    means[own] = np.inf
    b = means.min(axis=1)
    return (b - a) / np.maximum(a, b)


def intervals(x: Array, k: int) -> list[float]:
    """The lowest k-means cost of sorted numbers for 1 to k clusters. best[j] is the lowest
    cost of the first j numbers; the last cluster is an interval that ends at j."""
    n, x = len(x), np.sort(x)
    s = np.append(0, np.cumsum(x))
    q = np.append(0, np.cumsum(x * x))
    i, j = np.meshgrid(np.arange(n), np.arange(1, n + 1))
    with np.errstate(divide="ignore", invalid="ignore"):
        one = np.where(i < j, q[j] - q[i] - (s[j] - s[i]) ** 2 / (j - i), np.inf)
    best, costs = np.append(0, np.full(n, np.inf)), []
    for _ in range(k):
        best = np.append(np.inf, (best[:-1] + one).min(axis=1))
        costs.append(float(best[-1]))
    return costs


if __name__ == "__main__":
    people = np.array([[1.60, 60], [1.90, 61], [1.61, 64]])
    for unit, factor in (("m", 1), ("cm", 100)):
        d = np.linalg.norm(people * [factor, 1] - people[0] * [factor, 1], axis=1)
        print(f"2.  heights in {unit}: A to B {d[1]:.2f}, A to C {d[2]:.2f}")
    print(f"3.  silhouettes {(5 - 2) / 5} and {(2 - 5) / 5}")

    x = np.array([[1, 1], [2, 1], [4, 3], [5, 4]], dtype=float)
    run = lloyd(x, x[:2])
    print(
        f"4.  costs {[round(c, 3) for c in run.costs]}, labels {run.labels}, centres {run.centres.tolist()}"
    )
    squares = np.array([0, 1, 25, 36])
    print(
        f"5.  probabilities {(squares / squares.sum()).round(3)}, 5 or 6: {61 / 62:.3f}"
    )
    a, b = np.repeat([0, 0, 1], [4, 1, 5]), np.repeat([0, 1, 1], [4, 1, 5])
    print(f"6.  adjusted Rand index {adjusted_rand_score(a, b):.3f}")

    raw = penguins()[1]
    birds = standardize(raw)
    model = KMeans(3, n_init=50, random_state=0).fit(birds)
    pairs = sum(
        squared_distances(birds[model.labels_ == c], birds[model.labels_ == c]).sum()
        / (2 * np.sum(model.labels_ == c))
        for c in range(3)
    )
    print(
        f"7.  penguins, k = 3: cost {model.inertia_:.4f}, from pairs of points {pairs:.4f}"
    )
    own, theirs = (
        silhouette(birds, model.labels_).mean(),
        silhouette_score(birds, model.labels_),
    )
    print(f"9.  silhouette from scratch {own:.6f}, scikit-learn {theirs:.6f}")

    line = np.array([2, 4, 6, 11, 18, 20, 22], dtype=float)
    print(f"10. seven points, k = 1 to 4: {[round(c, 3) for c in intervals(line, 4)]}")
    mass = raw[:, 3] / 1000
    best = intervals(mass, 8)[-1]
    found = [
        KMeans(8, n_init=1, random_state=s).fit(mass[:, None]).inertia_
        for s in range(100)
    ]
    print(
        f"    body mass in kg, k = 8: optimum {best:.6f}; scikit-learn, 100 seeds: best {min(found):.6f},"
        f" median {np.median(found) / best:.3f} times the optimum, worst {max(found) / best:.3f}"
    )
    corners = np.array([[0, 0], [0, 1], [10, 0], [10, 1]], dtype=float)
    bad = lloyd(corners, np.array([[5, 0], [5, 1]], dtype=float)).costs[-1]
    print(
        f"11. rectangle 1 x 10: stuck at {bad:g}, optimum {lloyd(corners, corners[::2]).costs[-1]:g}"
    )
    print("12. log-likelihood with a component on the point 11:", end="")
    for sigma in (1, 0.1, 0.01, 0.001):
        density = 0.5 * norm.pdf(line, 11, sigma) + 0.5 * norm.pdf(
            line, line.mean(), line.std()
        )
        print(f" sd {sigma}: {np.log(density).sum():.2f}", end="")
    print()

    for n in (100_000, 2_000_000):
        print(
            f"13. {n:,} points: a table of distances takes {n * (n - 1) / 2 * 8 / 1e9:,.0f} GB"
        )
    places = quakes()[1]
    full = dbscan(places, 250, 5)[0]
    same = []
    for train, test in KFold(5, shuffle=True, random_state=0).split(places):
        labels, core = dbscan(places[train], 250, 5)
        distance, nearest = KDTree(places[train][core]).query(places[test])
        guess = np.where(distance <= 250, labels[core][nearest], -1)
        both = np.append(labels, guess), full[np.append(train, test)]
        table = [
            np.bincount(both[1][both[0] == c] + 1).argmax() - 1
            for c in range(labels.max() + 1)
        ]
        same.append(np.mean(np.array([*table, -1])[guess] == full[test]))
    print(
        f"14. held-out earthquakes with the label of the full run: {np.mean(same):.1%}"
    )

    print(
        f"16. s = 1, p / n = 0.5: predicted {predicted(1, 0.5):.3f}, known means {norm.cdf(-1):.3f}",
        end="",
    )
    y, errors = np.repeat([0, 1], 1000), []
    for seed in range(20):
        noisy = np.random.default_rng(seed).normal(size=(2000, 1000))
        noisy[:, 0] += 2 * y - 1
        noisy -= noisy.mean(axis=0)
        first = np.linalg.eigh(noisy @ noisy.T)[1][:, -1]
        errors.append(error((first > 0).astype(int), y))
    print(f", first component {np.mean(errors):.3f} (n = 2,000, 20 data sets)")

    print(
        "17. penguins, 10 folds: held-out cost per bird of k-means, held-out log-likelihood per bird"
    )
    folds = list(KFold(10, shuffle=True, random_state=0).split(birds))
    for k in range(1, 9):
        cost = [
            -KMeans(k, n_init=10, random_state=0).fit(birds[a]).score(birds[b])
            for a, b in folds
        ]
        fits = [
            GaussianMixture(k, n_init=5, random_state=0).fit(birds[a]) for a, _ in folds
        ]
        gain = [
            m.score_samples(birds[b]).sum()
            for m, (_, b) in zip(fits, folds, strict=True)
        ]
        print(
            f"    k = {k}   {sum(cost) / len(birds):6.3f}   {sum(gain) / len(birds):7.3f}"
        )

    digits, digit = load_digits(return_X_y=True)
    plain = KMeans(10, n_init=50, random_state=0).fit_predict(digits)
    graph = SpectralClustering(
        10, affinity="nearest_neighbors", random_state=0
    ).fit_predict(digits)
    scores = [adjusted_rand_score(digit, labels) for labels in (plain, graph)]
    print(
        f"18. digits, adjusted Rand index: k-means {scores[0]:.3f}, spectral clustering {scores[1]:.3f}"
    )
