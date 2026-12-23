"""Testing clusters on the data that made them: noise has no groups, yet a t-test finds that the
clusters differ almost every time. Splitting the sample does not help; conditioning on the
clustering does (Gao, Bien and Witten, 2024), here by simple Monte Carlo."""

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.stats import chi, norm, ttest_ind

from data import Array


def ward(x: Array, k: int) -> Array:
    return fcluster(linkage(x, "ward"), k, "maxclust") - 1


def selective_p(
    x: Array, labels: Array, a: int, b: int, draws: int, rng: np.random.Generator
) -> float:
    """The p-value for equal means of clusters a and b among all data sets for which Ward's
    method gives the same two clusters. Move the clusters apart or together to a random
    distance phi, cluster again, and keep the draws in which both clusters come back. The
    noise has variance 1; draws are weighted because they are centred at the distance seen."""
    k, q = labels.max() + 1, x.shape[1]
    in_a, in_b = labels == a, labels == b
    shift = x[in_a].mean(axis=0) - x[in_b].mean(axis=0)
    seen = np.linalg.norm(shift)
    scale = np.sqrt(1 / in_a.sum() + 1 / in_b.sum())
    move = np.where(in_a, in_b.sum(), 0) - np.where(in_b, in_a.sum(), 0)
    step = np.outer(move / (in_a.sum() + in_b.sum()), shift / seen)
    kept = total = 0.0
    for phi in np.append(rng.normal(seen, scale, draws), seen):
        if phi <= 0:
            continue
        again = ward(x + (phi - seen) * step, k)
        if all(np.array_equal(again == again[c.argmax()], c) for c in (in_a, in_b)):
            weight = chi.pdf(phi / scale, q) / norm.pdf(phi, seen, scale)
            total += weight
            kept += weight * (phi >= seen)
    return kept / total


if __name__ == "__main__":
    n, k, repeats = 60, 3, 1000
    print(
        f"{repeats} data sets of {n} points from one normal distribution in the plane, k = {k}"
    )
    print("Tests of equal means of two clusters at the 5% level")
    rng = np.random.default_rng(0)
    p = np.empty((repeats, 3))
    for i in range(repeats):
        x = rng.normal(size=(n, 2))
        labels = ward(x, k)
        a, b = rng.choice(k, 2, replace=False)
        direction = x[labels == a].mean(axis=0) - x[labels == b].mean(axis=0)
        p[i, 0] = ttest_ind(
            x[labels == a] @ direction, x[labels == b] @ direction
        ).pvalue

        fresh = rng.normal(
            size=(n, 2)
        )  # new points, put into the cluster of the nearest mean
        means = np.array([x[labels == c].mean(axis=0) for c in range(k)])
        near = ((fresh[:, None] - means) ** 2).sum(axis=2).argmin(axis=1)
        side = [fresh[near == c] @ direction for c in (a, b)]
        p[i, 1] = ttest_ind(*side).pvalue if min(map(len, side)) > 1 else 1.0

        p[i, 2] = selective_p(x, labels, a, b, 200, rng)
    names = ("t-test on the same data", "t-test on fresh data", "selective p-value")
    print("                           rejected   median p-value")
    for name, column in zip(names, p.T, strict=True):
        print(f"   {name:24s}{np.mean(column < 0.05):8.1%}   {np.median(column):.2g}")
