"""Distances from the middle: one column at a time, all columns together, and a version that
strange rows cannot spoil."""

import numpy as np
from scipy.stats import chi2

type Array = np.ndarray


def robust_z(x: Array) -> Array:
    """Like a z-score, with the median for the mean and the median distance from it for the
    standard deviation. 1.4826 makes the two agree for a normal distribution."""
    away = x - np.median(x, axis=0)
    return away / (1.4826 * np.median(np.abs(away), axis=0))


def mahalanobis(x: Array, mean: Array, cov: Array) -> Array:
    """Squared distances from the mean, in units of the spread in each direction."""
    gap = x - mean
    return np.einsum("ij,ij->i", gap @ np.linalg.pinv(cov, hermitian=True), gap)


def densest_half(x: Array, starts: int = 200, seed: int = 0) -> Array:
    """The half of the rows with the smallest ellipse around them (Rousseeuw's minimum
    covariance determinant). From many small random groups, always on to the closest rows."""
    n, d = x.shape
    rng, half = np.random.default_rng(seed), (n + d + 1) // 2
    best, smallest = np.arange(n), np.inf
    for _ in range(starts):
        chosen = rng.choice(n, d + 1, replace=False)
        for _ in range(20):  # every step makes the ellipse smaller
            distance = mahalanobis(x, x[chosen].mean(0), np.cov(x[chosen].T))
            closest = np.argsort(distance)[:half]
            if set(closest) == set(chosen):
                break
            chosen = closest
        size = float(np.linalg.det(np.cov(x[chosen].T)))
        if size < smallest:
            best, smallest = chosen, size
    return best


def robust_covariance(x: Array) -> tuple[Array, Array]:
    """Mean and covariance of the densest half, and then of all rows that fit to it."""
    d, use = x.shape[1], densest_half(x)
    for _ in range(2):
        mean, cov = x[use].mean(0), np.cov(x[use].T)
        cov = cov * np.median(mahalanobis(x, mean, cov)) / chi2.ppf(0.5, d)
        use = np.flatnonzero(mahalanobis(x, mean, cov) < chi2.ppf(0.975, d))
    return mean, cov
