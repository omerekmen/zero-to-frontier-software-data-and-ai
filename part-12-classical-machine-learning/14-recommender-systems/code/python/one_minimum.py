"""The penalty on short vectors is a penalty on the whole table: the same optimum from every
start, if the vectors are long enough."""

import numpy as np
from threadpoolctl import threadpool_limits

from data import ratings
from stars import fit_offsets

type Array = np.ndarray

PENALTY = 20.0


def sample() -> tuple[Array, Array]:
    """300 readers and 200 books with many ratings: what the offsets leave over."""
    known = ratings()
    model = fit_offsets(known)
    rest = known.matrix(known.stars - model.predict(known.user, known.book))
    seen = known.matrix()
    books = np.argsort(-np.bincount(known.book))[:200]
    readers = np.argsort(-np.asarray(seen[:, books].sum(1)))[:300]
    return seen[readers][:, books].toarray() > 0, rest[readers][:, books].toarray()


def convex(known: Array, values: Array, rounds: int = 1000) -> tuple[float, Array]:
    """min ½ Σ (value - x)² + penalty · (sum of the singular values of X): fill the gaps with
    the last answer, shrink the singular values, repeat (Mazumder, Hastie, Tibshirani, 2010)."""
    x = np.zeros_like(values)
    for _ in range(rounds):
        u, s, v = np.linalg.svd(np.where(known, values, x), full_matrices=False)
        s = np.maximum(s - PENALTY, 0)
        x = (u * s) @ v
    return float(0.5 * np.sum((known * (values - x)) ** 2) + PENALTY * s.sum()), s[
        s > 1e-6
    ]


def factorized(
    known: Array, values: Array, k: int, seed: int, sweeps: int = 500
) -> float:
    """min ½ Σ (value - p·q)² + ½ penalty (Σ |p|² + Σ |q|²), by alternating least squares."""
    q = np.random.default_rng(seed).normal(0, 1, (known.shape[1], k))
    identity = PENALTY * np.eye(k)

    def best(mask: Array, y: Array, fixed: Array) -> Array:
        pairs = (fixed[:, :, None] * fixed[:, None, :]).reshape(len(fixed), -1)
        systems = (mask @ pairs).reshape(len(mask), k, k) + identity
        return np.linalg.solve(systems, (y @ fixed)[:, :, None])[:, :, 0]

    mask, y = known.astype(float), known * values
    for _ in range(sweeps):
        p = best(mask, y, q)
        q = best(mask.T, y.T, p)
    return float(
        0.5 * np.sum((mask * (y - p @ q.T)) ** 2)
        + PENALTY / 2 * (np.sum(p**2) + np.sum(q**2))
    )


def main() -> None:
    known, values = sample()
    print(
        f"{known.shape[0]} readers, {known.shape[1]} books, {known.mean():.0%} of the pairs rated"
    )
    with threadpool_limits(1):
        optimum, singular = convex(known, values)
        print(f"Convex problem: {optimum:.3f}, a table of rank {len(singular)}")
        print("Factorized, ten random starts: above the convex optimum")
        for k in (1, 2, 4, 6, 8, 16):
            ends = [
                factorized(known, values, k, seed) / optimum - 1 for seed in range(10)
            ]
            print(
                f"  {k:2d} numbers per vector: {min(ends):.4%} to {max(ends):.4%}",
                flush=True,
            )


if __name__ == "__main__":
    main()
