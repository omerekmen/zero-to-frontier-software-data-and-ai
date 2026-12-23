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


if __name__ == "__main__":
    table, x = penguins()
    x, species = standardize(x), table["species"]
    k = 3
    tries = [plus_plus(x, k, np.random.default_rng(s), tries=3) for s in range(20)]
    seeds = min(tries, key=lambda centres: lloyd(x, centres).costs[-1])
    hard = lloyd(x, seeds)
    start = m_step(x, np.eye(k)[hard.labels])

    print(
        "1. EM against scikit-learn, 3 components on the penguins, both starting from"
    )
    print("   the clusters of k-means, 200 rounds")
    m, history = em(x, start, 200)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        sk = GaussianMixture(
            k,
            weights_init=start.weights,
            means_init=start.means,
            precisions_init=np.linalg.inv(start.covariances),
            tol=0,
            max_iter=200,
        ).fit(x)
    r, log_likelihood = e_step(x, m)
    labels = r.argmax(axis=1)
    print(
        f"   log-likelihood: ours {log_likelihood:.6f}, scikit-learn {sk.score(x) * len(x):.6f}"
    )
    print(f"   BIC: ours {bic(x, m):.4f}, scikit-learn {sk.bic(x):.4f}")
    gap = max(
        np.abs(m.means - sk.means_).max(),
        np.abs(m.covariances - sk.covariances_).max(),
        np.abs(m.weights - sk.weights_).max(),
    )
    print(f"   largest gap in weights, means and covariances: {gap:.1e}")

    print("\n2. The log-likelihood rises in every round")
    marks = (1, 2, 3, 5, 10, 20, 50, 200)
    print("   round           " + "".join(f"{t:>10d}" for t in marks))
    print("   log-likelihood  " + "".join(f"{history[t - 1]:10.3f}" for t in marks))
    steps = np.array([b - a for a, b in pairwise(history)])
    print(f"   largest step down in 200 rounds: {-steps.min():.0e} (rounding)")

    print("\n3. What the components are")
    print(
        f"   k-means: adjusted Rand index with the species {adjusted_rand_score(species, hard.labels):.3f}"
    )
    print(
        f"   mixture: adjusted Rand index with the species {adjusted_rand_score(species, labels):.3f}"
    )
    counts = pd.crosstab(species, labels)
    for name, row in counts.iterrows():
        print(f"   {name!s:10s}" + "".join(f"{c:6d}" for c in row))
    top = r.max(axis=1)
    owner = counts.idxmax(axis=0)
    wrong = owner.loc[labels.tolist()].to_numpy() != species.to_numpy()
    for low, high in ((0.99, 1.01), (0.9, 0.99), (0.0, 0.9)):
        there = (top >= low) & (top < high)
        print(
            f"   largest responsibility {low:4.2f} to {min(high, 1):4.2f}: {there.sum():3d} birds,"
            f" {np.sum(wrong & there)} in a component of another species"
        )

    print(
        "\n4. Components that shrink: EM with one fixed variance against Lloyd, same start"
    )
    print("   variance   largest gap between the means and the centres of k-means")
    for variance in (1.0, 0.1, 0.01, 0.001, 0.0001):
        gap = np.abs(soft_kmeans(x, seeds, variance) - hard.centres).max()
        print(f"   {variance:8.4f}   {gap:.1e}")
