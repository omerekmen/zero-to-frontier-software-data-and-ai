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


if __name__ == "__main__":
    x, labels = digits()
    p = affinities(squared_distances(x, x), 30)
    ours = tsne(p, start(x))
    model = TSNE(method="exact", init=start(x), random_state=0).fit(x)
    print("1. The digits, perplexity 30: KL divergence and trustworthiness")
    for name, z, value in (
        ("this code", ours.points, ours.divergence[-1]),
        ("scikit-learn, exact", model.embedding_, model.kl_divergence_),
    ):
        print(f"   {name:20s} {value:.4f}  {trustworthiness(x, z, n_neighbors=10):.4f}")
    print("\n2. The divergence after 50, 100, ... steps")
    for i in range(0, 20, 5):
        text = "  ".join(f"{v:.3f}" for v in ours.divergence[i : i + 5])
        print(f"   {50 * i + 50:4d} to {50 * i + 250:4d}: {text}")
