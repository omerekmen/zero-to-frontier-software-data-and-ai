"""Where nearest neighbours break and where they are guaranteed to work: distance
concentration in high dimensions, irrelevant features, and the Cover-Hart bound."""

import csv
from math import exp, log, pi, sqrt

import numpy as np
from numpy.typing import NDArray
from scipy.integrate import quad
from scipy.special import expit, ndtr
from sklearn.neighbors import KNeighborsClassifier

Array = NDArray[np.float64]
rng = np.random.default_rng(0)

print("1. Distance concentration: 1,000 uniform points in [0, 1]^d, 100 query points")
print("       d   nearest  farthest  (farthest - nearest) / nearest")
for d in (1, 2, 5, 10, 20, 50, 100, 1000):
    pts, queries = rng.random((1000, d)), rng.random((100, d))
    dist = np.sqrt(
        np.maximum(
            (queries**2).sum(1)[:, None]
            + (pts**2).sum(1)[None, :]
            - 2 * queries @ pts.T,
            0,
        )
    )
    near, far = dist.min(axis=1), dist.max(axis=1)
    contrast = np.median((far - near) / near)
    print(f"   {d:5}  {near.mean():8.4f}  {far.mean():8.4f}  {contrast:12.3f} (median)")

print("\n2. Edge of the cube that holds a fraction r of uniform data: r ** (1/d)")
print("       d    r = 0.001   r = 0.01   r = 0.1")
for d in (1, 2, 3, 10, 100):
    print(
        f"   {d:5}  {0.001 ** (1 / d):10.3f}  {0.01 ** (1 / d):9.3f}  {0.1 ** (1 / d):8.3f}"
    )

print("\n3. Irrelevant features: the 2-D problem of knn.py plus p pure-noise features")
SCALE = 3.0
t = 2 * SCALE**2 * log(SCALE**2) / (SCALE**2 - 1)
bayes2 = 0.5 * (exp(-t / 2) + 1 - exp(-t / (2 * SCALE**2)))
print(
    f"   Bayes error {bayes2:.4f} for every p; 500 training points, 10,000 test points"
)


def sample(n: int, p: int) -> tuple[Array, NDArray[np.int64]]:
    y = np.repeat([0, 1], n // 2)
    signal = rng.normal(size=(n, 2))
    signal[y == 1] *= SCALE
    return np.hstack([signal, rng.normal(size=(n, p))]), y


print("       p   15-NN error   15-NN on the 2 relevant features only")
rows = []
for p in (0, 2, 4, 8, 16, 32, 64, 128):
    errs, errs_sel = [], []
    for _ in range(10):
        x_tr, y_tr = sample(500, p)
        x_te, y_te = sample(10_000, p)
        m = KNeighborsClassifier(15, algorithm="brute").fit(x_tr, y_tr)
        errs.append((m.predict(x_te) != y_te).mean())
        m2 = KNeighborsClassifier(15, algorithm="brute").fit(x_tr[:, :2], y_tr)
        errs_sel.append((m2.predict(x_te[:, :2]) != y_te).mean())
    print(f"   {p:5}  {np.mean(errs):11.4f}  {np.mean(errs_sel):11.4f}")
    rows.append([str(p), f"{np.mean(errs):.5f}"])
with open("irrelevant.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["noise_features", "error"])
    w.writerows(rows)

print("\n4. Cover and Hart: N(-1, 1) against N(1, 1) in one dimension, equal priors")
bayes = float(ndtr(-1.0))


def density(x: float) -> float:
    return 0.5 * (exp(-((x + 1) ** 2) / 2) + exp(-((x - 1) ** 2) / 2)) / sqrt(2 * pi)


def eta(x: float) -> float:  # P(y = 1 | x)
    return float(expit(2 * x))


r1 = quad(lambda x: 2 * eta(x) * (1 - eta(x)) * density(x), -np.inf, np.inf)[0]
print(f"   Bayes error R* = Phi(-1)                 {bayes:.4f}")
print(f"   asymptotic 1-NN error E[2 eta (1 - eta)] {r1:.4f}")
print(f"   Cover-Hart upper bound 2 R* (1 - R*)     {2 * bayes * (1 - bayes):.4f}")


def sample1(n: int) -> tuple[Array, NDArray[np.int64]]:
    y = rng.integers(0, 2, size=n)
    return rng.normal(size=n) + 2.0 * y - 1.0, y


def one_nn(x_tr: Array, y_tr: NDArray[np.int64], x_te: Array) -> NDArray[np.int64]:
    """1-NN in one dimension: sort once, then binary search each query."""
    order = np.argsort(x_tr)
    xs, ys = x_tr[order], y_tr[order]
    i = np.clip(np.searchsorted(xs, x_te), 1, len(xs) - 1)
    left_closer = np.abs(x_te - xs[i - 1]) <= np.abs(xs[i] - x_te)
    return np.where(left_closer, ys[i - 1], ys[i])


x_te, y_te = sample1(200_000)
print("          n   1-NN error   k = sqrt(n) error   (mean of 20 training sets)")
ch_rows = []
for n in (10, 100, 1_000, 10_000, 100_000):
    e1, ek = [], []
    k = max(1, round(sqrt(n)))
    k += k % 2 == 0  # odd k: no ties between two classes
    for _ in range(20):
        x_tr, y_tr = sample1(n)
        e1.append((one_nn(x_tr, y_tr, x_te) != y_te).mean())
        m = KNeighborsClassifier(k).fit(x_tr[:, None], y_tr)
        ek.append((m.predict(x_te[:, None]) != y_te).mean())
    print(f"   {n:8,}   {np.mean(e1):10.4f}   {np.mean(ek):10.4f} (k = {k})")
    ch_rows.append([str(n), f"{np.mean(e1):.5f}", f"{np.mean(ek):.5f}", str(k)])
with open("cover_hart.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["n", "error_1nn", "error_sqrt_n", "k"])
    w.writerows(ch_rows)
