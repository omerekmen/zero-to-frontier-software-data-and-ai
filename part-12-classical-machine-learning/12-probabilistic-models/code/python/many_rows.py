"""A logistic regression with 27 weights on more and more flights: sampling, a normal
approximation around the best weights (Laplace), and only the best weights."""

import time
from functools import partial

import numpy as np
from scipy.special import expit

from flights_data import load
from mcmc import NUTS

type Array = np.ndarray


def target(x: Array, late: Array, w: Array) -> tuple[float, Array]:
    """Log posterior and gradient; every weight has the prior N(0, 1)."""
    score = x @ w
    height = late @ score - np.logaddexp(0, score).sum() - 0.5 * w @ w
    return float(height), x.T @ (late - expit(score)) - w


def laplace(
    x: Array, late: Array, centre: Array, precision: Array
) -> tuple[Array, Array]:
    """The normal approximation of the posterior: the best weights by Newton steps, and
    the curvature there. The prior is normal, given by its centre and its precision."""

    def loss(w: Array) -> float:
        score, gap = x @ w, w - centre
        return np.logaddexp(0, score).sum() - late @ score + 0.5 * gap @ precision @ gap

    w, now = centre, loss(centre)
    while True:
        p = expit(x @ w)
        after = x.T @ (x * (p * (1 - p))[:, None]) + precision
        step = np.linalg.solve(after, x.T @ (late - p) - precision @ (w - centre))
        while loss(w + step) > now + 1e-9 * abs(now):
            step = step / 2
        w, now = w + step, loss(w + step)
        if abs(step).max() < 1e-8:
            return w, after


def log_loss(late: Array, p: Array) -> float:
    return float(-np.log(np.where(late == 1, p, 1 - p)).mean())


def average(new: Array, draws: Array) -> Array:
    """The mean probability over the draws, in slices to save memory."""
    return np.mean(
        [expit(new @ part.T).mean(1) for part in np.split(draws, 10)], axis=0
    )


if __name__ == "__main__":
    x, late, _ = load()
    order = np.random.default_rng(0).permutation(len(x))
    x, late = x[order], late[order]
    new, truth, x, late = x[:50_000], late[:50_000], x[50_000:], late[50_000:]
    share = late.mean()
    print(f"log loss without features {log_loss(truth, np.full(50_000, share)):.4f}")
    print("    rows   best weights   average, normal   average, sampled")
    for n in (100, 300, 1_000, 10_000, 30_000):
        a, b = x[:n], late[:n]
        t = time.perf_counter()
        w, curvature = laplace(a, b, np.zeros(x.shape[1]), np.eye(x.shape[1]))
        cov = np.linalg.inv(curvature)
        quick = time.perf_counter() - t
        rng = np.random.default_rng(1)
        near = rng.multivariate_normal(w, cov, 1_000)
        t = time.perf_counter()
        sampler = NUTS(partial(target, a, b), len(w), rng)
        draws, _ = sampler.sample(w, 1_000, (50, 25, 50, 100, 200, 50))
        slow = time.perf_counter() - t
        losses = [log_loss(truth, p) for p in (expit(new @ w), average(new, near))]
        losses.append(log_loss(truth, average(new, draws)))
        sd = draws.std(0)
        shift = abs(draws.mean(0) - w) / sd
        ratio = np.sqrt(np.diag(cov)) / sd
        print(f"{n:8,d} {losses[0]:13.4f} {losses[1]:16.4f} {losses[2]:18.4f}")
        print(
            f"         normal against sampled: centres differ by {np.median(shift):.2f} "
            f"standard deviations (median), spread {np.median(ratio):.2f} times as large"
        )
        print(
            f"time {n:8,d} rows   normal {quick:.3f} s   sampled {slow:.1f} s",
            flush=True,
        )
