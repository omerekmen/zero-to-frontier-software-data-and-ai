"""Chapter 2.3: broadcasting rules, and pairwise distances four ways."""

import time

import numpy as np
from scipy.spatial.distance import cdist

# 1. The rules in action
a = np.array([[0], [10], [20], [30]])  # shape (4, 1)
b = np.array([0, 1, 2])  # shape (3,)
print("1. (4, 1) + (3,) ->", (a + b).shape)
print((a + b).tolist())
try:
    np.ones((2, 3)) + np.ones(2)
except ValueError as err:
    print("   (2, 3) + (2,):", err)
print(
    "   broadcast_to((3,), (4, 3)) strides:",
    np.broadcast_to(b, (4, 3)).strides,
    "| bytes copied: 0",
)

# 2. Centre and scale each column of a data matrix
rng = np.random.default_rng(0)
X = rng.normal(loc=[0.0, 50.0, -3.0], scale=[1.0, 10.0, 0.1], size=(1000, 3))
Z = (X - X.mean(axis=0)) / X.std(axis=0)  # (1000, 3) op (3,)
print(
    "2. column means after:",
    Z.mean(axis=0).round(12) + 0.0,
    "| stds:",
    Z.std(axis=0).round(12),
)
row_norms = np.linalg.norm(X, axis=1, keepdims=True)  # (1000, 1), ready to broadcast
print(
    "   keepdims shape:",
    row_norms.shape,
    "| unit rows:",
    np.allclose(np.linalg.norm(X / row_norms, axis=1), 1.0),
)

# 3. All pairwise squared distances between two point sets
P = rng.normal(size=(500, 64))
Q = rng.normal(size=(400, 64))


def by_loops(p: np.ndarray, q: np.ndarray) -> np.ndarray:
    out = np.empty((len(p), len(q)))
    for i in range(len(p)):
        for j in range(len(q)):
            out[i, j] = ((p[i] - q[j]) ** 2).sum()
    return out


def by_broadcast(p: np.ndarray, q: np.ndarray) -> np.ndarray:
    # (500, 1, 64) - (1, 400, 64) -> (500, 400, 64)
    diff = p[:, None, :] - q[None, :, :]
    return (diff**2).sum(axis=2)


def by_matmul(p: np.ndarray, q: np.ndarray) -> np.ndarray:
    # |p - q|^2 = |p|^2 + |q|^2 - 2 p.q, using one matrix product
    sq_p = (p**2).sum(axis=1)[:, None]
    sq_q = (q**2).sum(axis=1)[None, :]
    return np.maximum(sq_p + sq_q - 2 * p @ q.T, 0.0)


def by_scipy(p: np.ndarray, q: np.ndarray) -> np.ndarray:
    return cdist(p, q, "sqeuclidean")


reference = by_scipy(P, Q)
print("3. 500 x 400 distances in 64 dimensions:")

for name, fn in [
    ("loops", by_loops),
    ("broadcast", by_broadcast),
    ("matmul", by_matmul),
    ("cdist", by_scipy),
]:
    best = float("inf")
    for _ in range(1 if name == "loops" else 5):
        start = time.perf_counter()
        D = fn(P, Q)
        best = min(best, time.perf_counter() - start)
    max_err = np.abs(D - reference).max()
    print(f"   {name:<9} {best * 1000:8.1f} ms   max error vs scipy {max_err:.1e}")
print(
    f"   the broadcast version builds a temporary of {500 * 400 * 64 * 8 / 2**20:.0f} MiB"
)
