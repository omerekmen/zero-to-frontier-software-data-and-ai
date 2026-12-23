"""Chapter 1.11 High-dimensional geometry: volume, concentration, near-orthogonality,
distance concentration, the curse of dimensionality for nearest neighbours, and random projections.

Run:  python3 ch1_11_geometry.py      (about 15 seconds)
Tested with Python 3.15.2, NumPy 2.5.5 and SciPy 1.18.1. Writes ch1_11_contrast.csv.
"""
import math
import time

import numpy as np
from scipy.spatial.distance import pdist
from scipy.special import gammaln

rng = np.random.default_rng(11)

# --- 1. Volume: the ball vanishes inside the cube, and its volume sits near the surface --------
print("1. Unit ball in d dimensions")
print("   d      volume of the ball   share of the cube [-1, 1]^d   Monte Carlo (10^6 points)   "
      "share of the ball within 1% of its surface")
for d in [2, 3, 5, 10, 20, 50, 100]:
    log_vol = (d / 2) * math.log(math.pi) - gammaln(d / 2 + 1)
    share = math.exp(log_vol - d * math.log(2))
    mc = ""
    if d <= 10:
        pts = rng.uniform(-1, 1, size=(1_000_000, d))
        mc = f"{np.mean((pts**2).sum(axis=1) <= 1):.5f}"
    print(f"   {d:3d}   {math.exp(log_vol):18.4e}   {share:27.4e}   {mc:>25}   {1 - 0.99**d:10.4f}")

# --- 2. Gaussian vectors live near a sphere of radius sqrt(d) ---------------------------------
print("\n2. Norm of a standard Gaussian vector, 10,000 samples per dimension")
print("   d        sqrt(d)    mean norm    std of norm   relative spread std/mean")
for d in [1, 10, 100, 1_000, 10_000]:
    norms = np.empty(10_000)
    for start in range(0, 10_000, 500):                        # chunks keep memory small at d = 10,000
        norms[start:start + 500] = np.linalg.norm(rng.normal(size=(500, d)), axis=1)
    print(f"   {d:6,d}   {math.sqrt(d):7.2f}   {norms.mean():10.3f}   {norms.std():11.4f}   {norms.std() / norms.mean():10.4f}")

# --- 3. Random directions are nearly orthogonal ------------------------------------------------
print("\n3. Cosine between two independent random Gaussian vectors, 20,000 pairs")
print("   d        mean cos    std of cos   1/sqrt(d)   share with |cos| > 0.1")
for d in [10, 100, 1_000, 10_000]:
    cos = np.empty(20_000)
    for start in range(0, 20_000, 1_000):
        a, b = rng.normal(size=(1_000, d)), rng.normal(size=(1_000, d))
        cos[start:start + 1_000] = (a * b).sum(axis=1) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1))
    print(f"   {d:6,d}   {cos.mean():9.4f}   {cos.std():10.4f}   {1 / math.sqrt(d):9.4f}   {np.mean(np.abs(cos) > 0.1):10.4f}")

N, d = 5_000, 1_000
V = rng.normal(size=(N, d))
V /= np.linalg.norm(V, axis=1, keepdims=True)
G = V @ V.T
np.fill_diagonal(G, 0)
print(f"   {N:,} random unit vectors in {d:,} dimensions: largest |cos| over all "
      f"{N * (N - 1) // 2:,} pairs = {np.abs(G).max():.4f}")

# --- 4. Distances concentrate: the nearest and farthest points become equally far -------------
dims = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1_000]
print("\n4. 1,000 uniform points in [0, 1]^d, 20 random queries: relative contrast (max - min) / min distance")
print("   d       contrast    nearest / farthest distance")
with open("ch1_11_contrast.csv", "w") as fh:
    fh.write("d,contrast\n")
    for d in dims:
        X = rng.random((1_000, d))
        q = rng.random((20, d))
        dist = np.sqrt(((q[:, None, :] - X[None, :, :]) ** 2).sum(axis=2))
        contrast = np.mean((dist.max(axis=1) - dist.min(axis=1)) / dist.min(axis=1))
        ratio = np.mean(dist.min(axis=1) / dist.max(axis=1))
        fh.write(f"{d},{contrast:.4f}\n")
        print(f"   {d:5,d}   {contrast:9.3f}   {ratio:10.3f}")

# --- 5. The curse for nearest neighbours: irrelevant dimensions drown the signal --------------
def make(n, noise):
    """Two classes separated in the first 2 coordinates, plus `noise` irrelevant Gaussian coordinates."""
    y = rng.integers(0, 2, n)
    signal = rng.normal(size=(n, 2)) + np.where(y[:, None] == 1, 1.5, -1.5)
    return np.hstack([signal, rng.normal(size=(n, noise))]), y


print("\n5. 1-nearest-neighbour accuracy, 2 informative coordinates plus irrelevant Gaussian ones")
print("   irrelevant dims   test accuracy (1,000 training, 1,000 test points)")
for noise in [0, 2, 10, 50, 200, 1_000]:
    Xtr, ytr = make(1_000, noise)
    Xte, yte = make(1_000, noise)
    d2 = (Xte**2).sum(1)[:, None] - 2 * Xte @ Xtr.T + (Xtr**2).sum(1)[None, :]
    acc = np.mean(ytr[d2.argmin(axis=1)] == yte)
    print(f"   {noise:15,d}   {acc:.3f}")

# --- 6. Random projection: the Johnson-Lindenstrauss lemma in practice ------------------------
n, D = 200, 10_000
X = rng.normal(size=(n, D)) * rng.uniform(0.5, 2.0, size=(n, 1))   # points at varied distances
sq = pdist(X, "sqeuclidean")   # the 19,900 pairs, without a 200 x 200 x 10,000 temporary array


def distortion(Y):
    sq_y = pdist(Y, "sqeuclidean")
    r = sq_y / sq - 1
    return np.abs(r).max(), np.abs(r).mean()


print(f"\n6. Random projection of {n} points from {D:,} dimensions ({len(sq):,} pairs): "
      "relative error of squared distances")
print("   k       Gaussian: max   mean      sparse (+-1, 2/3 zeros): max   mean    "
      "JL bound on k for that max error")
for k in [50, 100, 200, 500, 1_000, 2_000]:
    R = rng.normal(size=(D, k)) / math.sqrt(k)
    g_max, g_mean = distortion(X @ R)
    S = rng.choice([-1.0, 0.0, 1.0], size=(D, k), p=[1 / 6, 2 / 3, 1 / 6]) * math.sqrt(3 / k)
    s_max, s_mean = distortion(X @ S)
    eps = g_max
    bound = math.ceil(4 * math.log(n) / (eps**2 / 2 - eps**3 / 3)) if eps < 1 else float("nan")   # needs eps < 1
    print(f"   {k:5,d}   {g_max:15.4f}   {g_mean:6.4f}   {s_max:30.4f}   {s_mean:6.4f}   {bound:12,.0f}")

t0 = time.perf_counter()
_ = X @ (rng.normal(size=(D, 500)) / math.sqrt(500))
t_proj = time.perf_counter() - t0
print(f"   projecting the 200 points to k = 500 takes {t_proj * 1e3:.1f} ms; "
      f"the bound for max error 0.1 is k >= {math.ceil(4 * math.log(n) / (0.1**2 / 2 - 0.1**3 / 3)):,d}")
