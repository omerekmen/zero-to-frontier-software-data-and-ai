# 1.11 High-dimensional geometry

[Contents](../README.md) · [Part I](README.md) · [← 1.10 Information theory](10-information-theory.md) · [1.12 Numerical computing →](12-numerical-computing.md) · [Code](code/)

Machine learning lives in high dimensions. An image is a point in a space of a million pixel values, a word embedding a point among thousands of coordinates, and a large model a point in billions of parameters. Our intuition, trained in two and three dimensions, fails there in specific, predictable ways. Almost all of a ball's volume sits next to its surface, random vectors are almost always nearly perpendicular, and the nearest and farthest neighbours of a point become almost equally far. These facts are curses for some methods and gifts for others: they defeat naive nearest-neighbour search, yet they let a random projection shrink ten thousand dimensions to a few hundred while preserving every distance. This chapter measures each phenomenon, proves the main ones, and shows where they shape real systems.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L3 | Why intuition fails, Python | Predict how volumes, norms, angles and distances behave as the dimension grows, explain why irrelevant features hurt nearest neighbours, and use random projections |
| L4 | + Theory, Rust | Prove concentration of Gaussian norms and the Johnson–Lindenstrauss lemma, bound how many nearly orthogonal vectors fit in a space, explain the curse of dimensionality in convergence rates, and implement dense and sparse random projections |
| L5 | + Architecture | Choose similarity measures for embeddings, explain the 1/√d scalings in initialization and attention, pick and tune approximate nearest-neighbour indexes, and use sketches and random features |
| L6 | + Research frontier | Discuss superposition, intrinsic dimension, hubness, adversarial vulnerability and benign overfitting as consequences of high-dimensional geometry |

**Prerequisites.** Vectors, norms and inner products from chapter [1.2](02-vectors-and-matrices.md), the singular value decomposition from chapter [1.3](03-linear-algebra-in-depth.md), and Gaussian distributions, the law of large numbers and tail bounds from chapter [1.7](07-probability.md). The chapter starts at L3: readers at L1 and L2 can take its headline facts from the first layer and the summary.

## [L3] Why intuition fails in high dimensions

Every number in this layer comes from the Python layer below.

### Volume hugs the surface

The fraction of a d-dimensional ball that lies within 1% of its surface is 1 − 0.99ᵈ, because the inner ball of radius 0.99 has 0.99ᵈ of the volume. That is 2% in the plane, 9.6% at d = 10 and 63% at d = 100. The ball also vanishes inside its enclosing cube: it fills 78.5% of the square \[−1, 1\]², 0.25% of the cube at d = 10, and about 2 × 10⁻⁷⁰ of it at d = 100. The cube's corners are at distance √d from the centre while its faces stay at distance 1, so in high dimensions almost all of a cube is corners.

### Gaussian vectors live on a thin shell

The squared norm of a standard Gaussian vector is a sum of d independent terms with mean 1, so the norm is close to √d. Its spread stays near 0.71 whatever the dimension: at d = 10,000 the norms of 10,000 samples average 100.005 with a standard deviation of 0.71. The Gaussian density is highest at the origin, yet essentially no sample lands near it. The most likely point and the typical points are different things, the same distinction as the typical sequences of chapter [1.10](10-information-theory.md). Methods that interpolate linearly between two Gaussian samples pass through the low-norm interior where no real sample lies, which is why generative models often interpolate along the sphere instead.

### Random directions are nearly orthogonal

The cosine between two independent random vectors has mean 0 and standard deviation 1/√d: 0.32 at d = 10, 0.032 at d = 1,000. In 1,000 dimensions only 0.15% of random pairs have |cos| above 0.1. Far more nearly orthogonal directions fit than there are dimensions: 5,000 random unit vectors in 1,000 dimensions have all 12.5 million pairwise cosines within ±0.172. The number of such directions grows exponentially with d, which the L6 layer connects to how neural networks pack features.

### Distances concentrate

The distance between two random points is again a sum of many independent terms, so it concentrates around its mean, and the gap between the nearest and the farthest point shrinks relative to the distances themselves.

![In 1,000 dimensions the nearest point is 89% as far as the farthest. ch1_11_geometry.py output, section 4 · 1,000 points, 20 queries per dimension](images/11-1-in-1-000-dimensions-the-nearest.png)

*ch1\_11\_geometry.py output, section 4 · 1,000 points, 20 queries per dimension*

In one dimension the nearest of 1,000 points is a thousand times closer than the farthest. In 1,000 dimensions it is 89% as far. "Nearest" carries little information when every point is roughly equally far, and the effect is worst when most coordinates are irrelevant to the question asked. A one-nearest-neighbour classifier that is 97.3% accurate on two informative features falls to 81.5% when 200 irrelevant Gaussian features are added, and to 69.2% with 1,000. This is the *curse of dimensionality* in its most practical form: methods built on raw distances need either few dimensions, many more samples, or features that discard the irrelevant directions.

### The blessing: random projections

The same concentration makes random projections work. Multiply n points in D dimensions by a random D × k matrix with entries of variance 1/k, and every squared distance is preserved up to a factor 1 ± ε once k is of order log(n)/ε², independent of D. This is the *Johnson–Lindenstrauss lemma*, proved in the L4 layer. Projecting 200 points from 10,000 dimensions to 1,000 changes their 19,900 squared distances by 3.7% on average and by 17% at most. A sparse random matrix, two-thirds zeros, does as well and costs less to apply.

## [L3] Python: every phenomenon, measured

The script measures ball volumes against Monte Carlo estimates, the norms of Gaussian vectors, the angles between random directions, the concentration of distances, the decline of a nearest-neighbour classifier as irrelevant features are added, and the distortion of Gaussian and sparse random projections against the Johnson–Lindenstrauss bound. It runs in about 15 seconds.

```python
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
```

Output:

```text
1. Unit ball in d dimensions
   d      volume of the ball   share of the cube [-1, 1]^d   Monte Carlo (10^6 points)   share of the ball within 1% of its surface
     2           3.1416e+00                    7.8540e-01                     0.78445       0.0199
     3           4.1888e+00                    5.2360e-01                     0.52440       0.0297
     5           5.2638e+00                    1.6449e-01                     0.16387       0.0490
    10           2.5502e+00                    2.4904e-03                     0.00249       0.0956
    20           2.5807e-02                    2.4611e-08                                   0.1821
    50           1.7302e-13                    1.5367e-28                                   0.3950
   100           2.3682e-40                    1.8682e-70                                   0.6340

2. Norm of a standard Gaussian vector, 10,000 samples per dimension
   d        sqrt(d)    mean norm    std of norm   relative spread std/mean
        1      1.00        0.800        0.6089       0.7615
       10      3.16        3.093        0.7031       0.2273
      100     10.00        9.980        0.7024       0.0704
    1,000     31.62       31.615        0.6962       0.0220
   10,000    100.00      100.005        0.7147       0.0071

3. Cosine between two independent random Gaussian vectors, 20,000 pairs
   d        mean cos    std of cos   1/sqrt(d)   share with |cos| > 0.1
       10     -0.0028       0.3163      0.3162       0.7701
      100      0.0005       0.1005      0.1000       0.3234
    1,000     -0.0003       0.0317      0.0316       0.0015
   10,000     -0.0001       0.0100      0.0100       0.0000
   5,000 random unit vectors in 1,000 dimensions: largest |cos| over all 12,497,500 pairs = 0.1720

4. 1,000 uniform points in [0, 1]^d, 20 random queries: relative contrast (max - min) / min distance
   d       contrast    nearest / farthest distance
       1   15951.947        0.001
       2      77.603        0.019
       5       7.500        0.125
      10       3.116        0.253
      20       1.358        0.426
      50       0.696        0.591
     100       0.452        0.690
     200       0.289        0.776
     500       0.170        0.855
   1,000       0.119        0.894

5. 1-nearest-neighbour accuracy, 2 informative coordinates plus irrelevant Gaussian ones
   irrelevant dims   test accuracy (1,000 training, 1,000 test points)
                 0   0.973
                 2   0.974
                10   0.954
                50   0.934
               200   0.815
             1,000   0.692

6. Random projection of 200 points from 10,000 dimensions (19,900 pairs): relative error of squared distances
   k       Gaussian: max   mean      sparse (+-1, 2/3 zeros): max   mean    JL bound on k for that max error
      50            1.0704   0.1544                           0.9798   0.1661            nan
     100            0.6730   0.1143                           0.6657   0.1116            170
     200            0.4073   0.0756                           0.3931   0.0849            351
     500            0.2493   0.0500                           0.3084   0.0536            819
   1,000            0.1702   0.0365                           0.1809   0.0364          1,652
   2,000            0.1258   0.0254                           0.1341   0.0252          2,926
   projecting the 200 points to k = 500 takes 77.1 ms; the bound for max error 0.1 is k >= 4,542
```

**Reading it.** In section 2 the spread of the norm stays near 0.7 from d = 10 to d = 10,000 while the norm itself grows like √d, so the relative spread falls like 1/√d: 0.7% at d = 10,000. Section 3 matches the prediction 1/√d for the spread of cosines to within 0.0005 at every dimension. Section 4 prints two measures of the same effect; the relative contrast falls from 77.6 at d = 2 to 0.12 at d = 1,000. In section 6 the mean error falls like 1/√k, halving from 0.050 at k = 500 to 0.025 at k = 2,000, and the sparse matrix matches the Gaussian one. The last column shows how conservative the Johnson–Lindenstrauss bound is. At k = 500 the measured worst error, 0.249, would need k = 819 by the bound, because the bound holds for every possible set of points with high probability and these points are not adversarial.

## [L4] Theory: concentration of measure

The phenomena of the L3 layer have one source. A function of many independent random inputs that does not depend too much on any one of them is nearly constant. This layer makes that precise and uses it to prove the Johnson–Lindenstrauss lemma.

### Volumes

The unit ball in d dimensions has volume

```math
V_d = \frac{\pi^{d/2}}{\Gamma(d/2 + 1)}, \qquad V_d = V_{d-2}\,\frac{2\pi}{d},
```

the recursion the Rust layer uses. Because of the factor 2π/d, the volume peaks at d = 5 (5.26) and then falls faster than any exponential. Stirling's formula gives V\_d^(1/d) ≈ √(2πe/d), so a ball of volume 1 needs radius about √(d/(2πe)), which grows without bound. The shell fact needs no formula at all: scaling by 1 − ε multiplies d-dimensional volume by (1 − ε)ᵈ ≤ e^(−εd), so all but a fraction e^(−εd) of the volume lies within ε of the surface.

### The Gaussian norm

For X \~ N(0, I\_d), ‖X‖² is a chi-square variable with d degrees of freedom: mean d, variance 2d. Laurent and Massart (2000) give tail bounds for every t > 0:

```math
P\bigl(\lVert X\rVert^2 \ge d + 2\sqrt{dt} + 2t\bigr) \le e^{-t}, \qquad P\bigl(\lVert X\rVert^2 \le d - 2\sqrt{dt}\bigr) \le e^{-t}.
```

So ‖X‖² = d ± O(√d), and taking square roots, ‖X‖ = √d ± O(1). The delta method gives the constant: Var(‖X‖) ≈ Var(‖X‖²)/(4d) = 1/2, a standard deviation of 0.71, which is what the Python layer measured at every dimension from 10 to 10,000.

### Concentration of Lipschitz functions

The norm is one instance of a general theorem. If X \~ N(0, I\_d) and f is L-Lipschitz, |f(x) − f(y)| ≤ L‖x − y‖, then

```math
P\bigl(\lvert f(X) - \mathbb{E}f(X)\rvert \ge t\bigr) \le 2\,e^{-t^2/(2L^2)},
```

with no dependence on d (Gaussian concentration, due to Tsirelson, Ibragimov and Sudakov). The same holds on the sphere with the dimension in the exponent: for a uniformly random unit vector U and a 1-Lipschitz f, P(|f(U) − median| ≥ t) ≤ 2e^(−c d t²) for an absolute constant c (Lévy's lemma). Applied to f(u) = ⟨u, v⟩ for a fixed unit vector v, it says that the cosine between two random directions exceeds t with probability at most about 2e^(−dt²/2), the near-orthogonality the Python layer measured.

### Packing nearly orthogonal directions

Draw N random unit vectors. By the union bound over the N²/2 pairs, all pairwise cosines stay below t once N²e^(−dt²/2) is small, that is, for N up to about e^(dt²/4). The number of directions that are pairwise nearly orthogonal grows *exponentially* with the dimension, whereas exactly orthogonal directions stop at d. The union bound is loose. In the Python layer, 5,000 random directions in 1,000 dimensions all had pairwise |cos| ≤ 0.172, where the bound only promises about 1,600.

### The Johnson–Lindenstrauss lemma

**Lemma** (Johnson and Lindenstrauss, 1984; constants from Dasgupta and Gupta, 2003). Let 0 < ε < 1 and let x₁, …, xₙ be points in ℝᴰ. If

```math
k \;\ge\; \frac{4 \ln n}{\varepsilon^2/2 - \varepsilon^3/3},
```

then there is a linear map f: ℝᴰ → ℝᵏ with (1 − ε)‖xᵢ − xⱼ‖² ≤ ‖f(xᵢ) − f(xⱼ)‖² ≤ (1 + ε)‖xᵢ − xⱼ‖² for all pairs. A matrix with independent N(0, 1/k) entries is such a map with probability at least 1/n, and with 6 in place of 4 in the numerator it is one with probability at least 1 − 1/n.

*Proof sketch.* Fix one difference u = xᵢ − xⱼ. Each coordinate of Ru is a Gaussian combination of the entries of u, so by rotation invariance Ru \~ N(0, (‖u‖²/k) Iₖ) and k‖Ru‖²/‖u‖² is chi-square with k degrees of freedom. The Chernoff method, bounding E\[e^(λχ²)\] = (1 − 2λ)^(−k/2) and optimizing λ, gives

```math
P\Bigl(\tfrac{\lVert Ru\rVert^2}{\lVert u\rVert^2} \notin [1-\varepsilon,\, 1+\varepsilon]\Bigr) \le 2\exp\Bigl(-\frac{k}{2}\Bigl(\frac{\varepsilon^2}{2} - \frac{\varepsilon^3}{3}\Bigr)\Bigr).
```

With the stated k the right side is at most 2/n², and the union bound over the n(n − 1)/2 pairs leaves a failure probability of at most 1 − 1/n. With 6 ln n in place of 4 ln n each pair fails with probability at most 2/n³ and the total is at most 1/n. ∎

Three features make the lemma useful. The target dimension depends on the number of points only through log n: a thousand times more points need about twice the dimension, which the Rust tests check. It does not depend on D at all. And the map is chosen without looking at the data, so it can be applied to points that arrive later. Achlioptas (2003) proved the same bound for matrices with entries ±√(3/k) with probability 1/6 each and 0 otherwise, and Li, Hastie and Church (2006) showed that far sparser matrices work for most data. Larsen and Nelson (2017) proved that k of order log(n)/ε² cannot be improved, even by nonlinear maps.

### The curse in convergence rates

Estimating an unknown function from n noisy samples costs more in high dimensions. For functions with β bounded derivatives on \[0, 1\]ᵈ, the best possible mean squared error of any estimator decreases like n^(−2β/(2β + d)) (Stone, 1982). For β = 2 that is n^(−4/5) in one dimension but n^(−4/14) in ten, so halving the error takes 2.4 times more data in one dimension and 11 times more in ten. The reason is covering: about (1/r)ᵈ balls of radius r are needed to cover the cube, so local averaging needs exponentially many samples to have neighbours nearby. The escape is that real data rarely fill their ambient space. Nearest-neighbour and kernel methods adapt to the *intrinsic* dimension of the data (Kpotufe, 2011), and the target often depends on only a few directions, which learned features can find.

## [L4] Rust: random projections

The crate `hdgeom` computes ball volumes by the recursion of the theory layer, evaluates the Johnson–Lindenstrauss bound, and implements random projections stored row by row, so that one type serves dense Gaussian maps, the sparse maps of Achlioptas and the very sparse maps of Li, Hastie and Church. It draws its random numbers from the `prob` crate of chapter [1.7](07-probability.md).

```toml
[package]
name = "hdgeom"
version = "0.1.0"
edition = "2024"

[dependencies]
prob = { path = "../prob" }
```

`src/lib.rs`, without its tests:

```rust
//! Chapter 1.11: high-dimensional geometry. Ball volumes, the Johnson-Lindenstrauss bound,
//! and random projections (dense Gaussian, sparse, and very sparse) with distortion measurement.

use prob::Rng;

/// Natural log of the volume of the unit ball in d dimensions, from V(0) = 1, V(1) = 2 and
/// V(d) = V(d - 2) * 2 pi / d.
pub fn log_ball_volume(d: usize) -> f64 {
    let mut log_v = if d.is_multiple_of(2) { 0.0 } else { 2f64.ln() };
    let mut k = if d.is_multiple_of(2) { 2 } else { 3 };
    while k <= d {
        log_v += (2.0 * std::f64::consts::PI / k as f64).ln();
        k += 2;
    }
    log_v
}

/// The dimension k = ceil(4 ln n / (eps^2/2 - eps^3/3)) of Dasgupta and Gupta (2003): a Gaussian
/// random projection of n points to k dimensions keeps every squared distance within a factor
/// 1 +- eps with probability at least 1/n, so such a map exists (6 in place of 4 gives 1 - 1/n).
pub fn jl_min_dim(n: usize, eps: f64) -> usize {
    assert!(eps > 0.0 && eps < 1.0, "the bound needs 0 < eps < 1");
    (4.0 * (n as f64).ln() / (eps * eps / 2.0 - eps * eps * eps / 3.0)).ceil() as usize
}

/// A linear map from R^d to R^k stored row by row: for each input coordinate, the nonzero
/// entries (output index, value) of its row. Dense maps simply have k entries per row.
pub struct Projection {
    pub d: usize,
    pub k: usize,
    rows: Vec<Vec<(u32, f64)>>,
}

impl Projection {
    /// Entries N(0, 1/k).
    pub fn gaussian(d: usize, k: usize, rng: &mut Rng) -> Self {
        let scale = 1.0 / (k as f64).sqrt();
        let rows = (0..d)
            .map(|_| (0..k as u32).map(|j| (j, rng.normal() * scale)).collect())
            .collect();
        Projection { d, k, rows }
    }

    /// Entries sqrt(s/k) * (+1 with probability 1/(2s), 0 with probability 1 - 1/s, -1 with
    /// probability 1/(2s)). s = 3 is Achlioptas (2003); s = sqrt(d) is "very sparse"
    /// (Li, Hastie and Church, 2006). Every choice has mean 0 and variance 1/k.
    pub fn sparse(d: usize, k: usize, s: f64, rng: &mut Rng) -> Self {
        let value = (s / k as f64).sqrt();
        let rows = (0..d)
            .map(|_| {
                (0..k as u32)
                    .filter_map(|j| {
                        let u = rng.uniform() * s;
                        if u < 0.5 {
                            Some((j, value))
                        } else if u < 1.0 {
                            Some((j, -value))
                        } else {
                            None
                        }
                    })
                    .collect()
            })
            .collect();
        Projection { d, k, rows }
    }

    pub fn nonzeros(&self) -> usize {
        self.rows.iter().map(Vec::len).sum()
    }

    /// y = x R: each nonzero input coordinate adds its scaled row to the output.
    pub fn apply(&self, x: &[f64]) -> Vec<f64> {
        assert_eq!(x.len(), self.d);
        let mut y = vec![0.0; self.k];
        for (&xi, row) in x.iter().zip(&self.rows) {
            if xi != 0.0 {
                for &(j, r) in row {
                    y[j as usize] += xi * r;
                }
            }
        }
        y
    }
}

/// Squared Euclidean distances between all pairs i < j, in row-major pair order.
pub fn pairwise_sq_dists(points: &[Vec<f64>]) -> Vec<f64> {
    let mut out = Vec::with_capacity(points.len() * (points.len().saturating_sub(1)) / 2);
    for i in 0..points.len() {
        for j in i + 1..points.len() {
            out.push(
                points[i]
                    .iter()
                    .zip(&points[j])
                    .map(|(a, b)| (a - b) * (a - b))
                    .sum(),
            );
        }
    }
    out
}

/// (largest, mean) relative error |projected / original - 1| over matching pairs.
pub fn distortion(original: &[f64], projected: &[f64]) -> (f64, f64) {
    let errs: Vec<f64> = original
        .iter()
        .zip(projected)
        .map(|(o, p)| (p / o - 1.0).abs())
        .collect();
    let max = errs.iter().cloned().fold(0.0, f64::max);
    (max, errs.iter().sum::<f64>() / errs.len() as f64)
}
```

The five tests in the same file check that:

- the recursion reproduces V₂ = π, V₃ = 4π/3 and V₁₀ = π⁵/120, and the share of the cube at d = 10 matches the Python layer's 2.4904 × 10⁻³;
- the bound gives k = 4,542 for 200 points at ε = 0.1, as in the Python layer, and squaring the number of points exactly doubles it;
- Gaussian, sparse (s = 3) and very sparse (s = √d) maps all preserve squared norms on average, within 3% over 20 draws;
- a sparse map with s = 3 has one-third of its entries nonzero, within 1%;
- the worst distortion of 40 points falls as k grows from 20 to 500, and stays below 0.4 at k = 500.

`cargo test --release` passes all five, and `cargo clippy --all-targets` reports nothing.

`src/main.rs` projects 500 points from 10,000 dimensions with each kind of map at two target dimensions:

```rust
use std::time::Instant;

use hdgeom::{Projection, distortion, jl_min_dim, log_ball_volume, pairwise_sq_dists};
use prob::Rng;

fn main() {
    println!("1. Share of the cube [-1, 1]^d taken by the unit ball");
    for d in [2, 10, 100, 1_000] {
        let log10_share = (log_ball_volume(d) - d as f64 * 2f64.ln()) / 10f64.ln();
        println!("   d = {d:5}: 10^{log10_share:.2}");
    }

    let (n, d) = (500, 10_000);
    let mut rng = Rng::seed(11);
    let points: Vec<Vec<f64>> = (0..n)
        .map(|_| {
            let scale = 0.5 + 1.5 * rng.uniform(); // points at varied distances, as in the Python layer
            (0..d).map(|_| scale * rng.normal()).collect()
        })
        .collect();
    let t0 = Instant::now();
    let original = pairwise_sq_dists(&points);
    let t_orig = t0.elapsed().as_secs_f64();
    println!(
        "\n2. Random projections of {n} points from {d} dimensions ({} pairs; all distances in {:.0} ms)",
        original.len(),
        t_orig * 1e3
    );
    println!(
        "   map            k     nonzeros      project   distances   max error   mean error   JL bound for that max"
    );
    for k in [128, 512] {
        let maps = [
            ("Gaussian", Projection::gaussian(d, k, &mut rng)),
            ("sparse s=3", Projection::sparse(d, k, 3.0, &mut rng)),
            (
                "sparse s=100",
                Projection::sparse(d, k, (d as f64).sqrt(), &mut rng),
            ),
        ];
        for (name, p) in &maps {
            let t0 = Instant::now();
            let projected: Vec<Vec<f64>> = points.iter().map(|x| p.apply(x)).collect();
            let t_proj = t0.elapsed().as_secs_f64();
            let t0 = Instant::now();
            let dists = pairwise_sq_dists(&projected);
            let t_dist = t0.elapsed().as_secs_f64();
            let (max_err, mean_err) = distortion(&original, &dists);
            let bound = if max_err < 1.0 {
                jl_min_dim(n, max_err).to_string()
            } else {
                "-".to_string()
            };
            println!(
                "   {name:<12} {k:5}   {:10}   {:7.0} ms   {:6.0} ms   {max_err:9.4}   {mean_err:10.4}   {bound:>8}",
                p.nonzeros(),
                t_proj * 1e3,
                t_dist * 1e3
            );
        }
    }
}
```

Output of `cargo run --release`:

```text
1. Share of the cube [-1, 1]^d taken by the unit ball
   d =     2: 10^-0.10
   d =    10: 10^-2.60
   d =   100: 10^-69.73
   d =  1000: 10^-1186.54

2. Random projections of 500 points from 10000 dimensions (124750 pairs; all distances in 787 ms)
   map            k     nonzeros      project   distances   max error   mean error   JL bound for that max
   Gaussian       128      1280000       463 ms        8 ms      0.6218       0.1019        220
   sparse s=3     128       426470       218 ms        7 ms      0.6315       0.0976        216
   sparse s=100   128        12721        28 ms        7 ms      0.6619       0.0994        204
   Gaussian       512      5120000      4410 ms       34 ms      0.3132       0.0485        641
   sparse s=3     512      1706187       803 ms       34 ms      0.2857       0.0505        753
   sparse s=100   512        51227        51 ms       33 ms      0.2706       0.0498        829
```

The errors are identical in every run. Over four runs the projection took 463 to 730 ms (Gaussian), 213 to 340 ms (s = 3) and 28 to 32 ms (s = 100) at k = 128, and 2,807 to 4,907 ms, 769 to 1,227 ms and 51 to 63 ms at k = 512. Distances in the original space took 787 to 998 ms, against 7 to 9 ms at k = 128 and 33 to 42 ms at k = 512.

**Reading it.** Section 1 works in logarithms, which is why it can report the share of the cube at d = 1,000, about 10⁻¹¹⁸⁷, where a direct computation would underflow to 0. In section 2 all three kinds of map give the same accuracy: a mean error of about 10% at k = 128 and 5% at k = 512, falling like 1/√k. The very sparse map uses 1% of the entries of the dense one and projects 15 to 95 times faster. All pairwise distances then cost about 25 times less to compute at k = 512 than in the original 10,000 dimensions, which is the whole point of projecting before a nearest-neighbour search. As in the Python layer, the measured worst errors are far better than the bound guarantees: at k = 128 the bound would demand 204 to 220 dimensions for the errors actually achieved.

## [L5] Architecture: high dimensions in production systems

### Embeddings and similarity

Modern systems represent text, images, users and products as embedding vectors with hundreds to thousands of coordinates, and compare them by cosine similarity or inner product. For unit vectors the two agree with Euclidean distance, since ‖a − b‖² = 2 − 2 cos(a, b), so normalizing embeddings lets one index serve all three. Near-orthogonality sets the scale for reading scores: in 768 dimensions two unrelated directions have cosine about 0 ± 0.036, so a cosine of 0.3 is far outside chance. Trained embeddings are not isotropic, though. They often share a common mean direction and a few dominant components, which inflate all cosines, and centring or whitening them is a standard fix. *Matryoshka* embeddings (Kusupati et al., 2022) are trained so that their first m coordinates already form a usable embedding, which lets one model serve several dimension budgets.

### The 1/√d scalings

A sum of d independent terms with unit variance has standard deviation √d, and two places in network design divide it out. *Initialization*: a unit receiving d inputs with weights of variance σ² produces an output of variance dσ², so schemes such as Glorot and Bengio (2010) and He et al. (2015) set σ² proportional to 1/d to keep activations at a constant scale through depth. *Attention*: the transformer computes softmax(QKᵀ/√dₖ) (Vaswani et al., 2017) because a dot product of two random dₖ-dimensional vectors has standard deviation √dₖ. Section 1 of the script below shows what happens without the division. With dₖ = 1,024 the logits have standard deviation 32, and the softmax over 128 keys puts on average 95% of its weight on a single key, with an entropy of 0.19 bits. Its gradients then vanish for all other keys. With the division, every dimension gives the same entropy, about 6.3 bits out of a possible 7.

### Approximate nearest-neighbour search

Retrieval-augmented generation, recommendation and deduplication all ask for the stored vectors nearest to a query, among millions or billions. Exact search costs one inner product per stored vector, and the curse of dimensionality defeats the tree indexes that make low-dimensional search fast. Production systems accept approximate answers, measured by *recall*: the fraction of true nearest neighbours returned.

- *Locality-sensitive hashing* (Indyk and Motwani, 1998) uses hash functions under which nearby vectors collide more often than distant ones. For angles the classic choice is *SimHash* (Charikar, 2002): the signs of projections onto random hyperplanes. Two vectors at angle θ disagree on each bit with probability θ/π, so the fraction of differing bits estimates the angle; section 2 recovers 10°, 45°, 90° and 135° to within 0.3° on average from 256 bits.
- *Graph indexes* such as HNSW (Malkov and Yashunin, 2018) link each vector to its near neighbours across a hierarchy of layers and answer a query by greedy walks through the graph. They dominate public recall-versus-speed benchmarks for in-memory search.
- *Product quantization* (Jégou, Douze and Schmid, 2011) splits each vector into sub-vectors and replaces each by the index of its nearest centroid, compressing a vector to a few bytes and computing approximate distances from small lookup tables. Combined with a coarse inverted-file partition (IVF-PQ) it is the workhorse for billion-scale search, implemented in libraries such as FAISS (Johnson, Douze and Jégou, 2019).

Section 3 shows both the trade-off and a warning. Ranking 100,000 vectors by the Hamming distance of 64-bit SimHash codes and re-scoring a short list exactly finds the true nearest neighbour for 59% of queries with a list of 100 (0.1% of the database), 85% with 1,000, and 96% with 5,000. The codes take 0.76 MiB against 48.8 MiB for the vectors. But at this size an exact search written as one matrix multiplication, 98 to 112 ms for all 500 queries, is faster than the Python loop over Hamming distances (406 to 829 ms). Approximate indexes pay off when the database outgrows memory or the hardware's matrix throughput, and they must be benchmarked against a well-optimized brute force before being adopted.

### Sketches and random features

Random maps also compress data streams and kernels. The *hashing trick* (Weinberger et al., 2009) maps huge sparse feature spaces into a fixed number of buckets with a random hash and sign, an extreme sparse projection. *Count–min sketches* (Cormode and Muthukrishnan, 2005) estimate item frequencies in a stream from a small table of hashed counters. *Random Fourier features* (Rahimi and Recht, 2007) approximate a shift-invariant kernel such as the Gaussian kernel by inner products of random cosine features, turning a kernel machine into a linear model whose cost grows with the number of features rather than with the square of the number of examples.

```python
"""Chapter 1.11, L5: why attention divides by sqrt(d), and random-hyperplane hashing (SimHash)
for angles and approximate nearest-neighbour search.

Run:  python3 ch1_11_systems.py      (about 2 seconds)
"""
import math
import time

import numpy as np

rng = np.random.default_rng(111)

# --- 1. Dot products of random vectors grow like sqrt(d): scaled vs unscaled attention ---------
print("1. Attention over 128 keys with N(0, 1) query and key entries, 1,000 queries")
print("   d_k     std of q.k   unscaled: entropy (bits), top weight   scaled by 1/sqrt(d_k): entropy, top weight")
for dk in [16, 64, 256, 1_024]:
    q = rng.normal(size=(1_000, dk))
    K = rng.normal(size=(128, dk))
    logits = q @ K.T
    rows = []
    for z in (logits, logits / math.sqrt(dk)):
        p = np.exp(z - z.max(axis=1, keepdims=True))
        p /= p.sum(axis=1, keepdims=True)
        ent = -(p * np.log2(np.where(p > 0, p, 1))).sum(axis=1).mean()
        rows.append((ent, p.max(axis=1).mean()))
    print(f"   {dk:5,d}   {logits.std():10.2f}   {rows[0][0]:24.3f}   {rows[0][1]:10.3f}   "
          f"{rows[1][0]:32.3f}   {rows[1][1]:10.3f}")
print(f"   (uniform attention over 128 keys: {math.log2(128):.3f} bits)")

# --- 2. SimHash: the fraction of differing sign bits estimates the angle -----------------------
d, bits = 128, 256
print(f"\n2. SimHash with {bits} random hyperplanes in {d} dimensions, 2,000 pairs per angle")
print("   true angle   mean estimate   std of estimate")
H = rng.normal(size=(d, bits))
for deg in [10, 45, 90, 135]:
    theta = math.radians(deg)
    a = rng.normal(size=(2_000, d))
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    r = rng.normal(size=(2_000, d))
    r -= (r * a).sum(axis=1, keepdims=True) * a                  # a direction orthogonal to a
    r /= np.linalg.norm(r, axis=1, keepdims=True)
    b = math.cos(theta) * a + math.sin(theta) * r                # exactly theta away from a
    est = np.degrees(math.pi * np.mean((a @ H > 0) != (b @ H > 0), axis=1))
    print(f"   {deg:10d}   {est.mean():13.2f}   {est.std():15.2f}")

# --- 3. Approximate nearest neighbours: rank by Hamming distance, re-rank a short list ---------
N, d, nq = 100_000, 128, 500
db = rng.normal(size=(N, d)).astype(np.float32)
db /= np.linalg.norm(db, axis=1, keepdims=True)
targets = rng.integers(0, N, nq)
queries = db[targets] + 1.2 / math.sqrt(d) * rng.normal(size=(nq, d)).astype(np.float32)
queries /= np.linalg.norm(queries, axis=1, keepdims=True)

t0 = time.perf_counter()
exact = (queries @ db.T).argmax(axis=1)                          # brute-force cosine search
t_exact = time.perf_counter() - t0

planes = rng.normal(size=(d, 64)).astype(np.float32)
weights = (1 << np.arange(64, dtype=np.uint64)).astype(np.uint64)


def codes(x):
    return ((x @ planes > 0).astype(np.uint64) * weights).sum(axis=1, dtype=np.uint64)


db_codes = codes(db)
print(f"\n3. {N:,} unit vectors in {d} dimensions, {nq} queries near known points; 64-bit SimHash codes")
print(f"   exact search: {t_exact * 1e3:.0f} ms for all queries (recall 1 by definition)")
print(f"   memory: vectors {db.nbytes / 2**20:.1f} MiB, codes {db_codes.nbytes / 2**20:.2f} MiB")
print("   short list   share of database scored exactly   recall@1   time")
q_codes = codes(queries)
for short in [100, 1_000, 5_000]:
    t0 = time.perf_counter()
    hits = 0
    for i in range(nq):
        ham = np.bitwise_count(db_codes ^ q_codes[i])
        cand = np.argpartition(ham, short)[:short]
        best = cand[(db[cand] @ queries[i]).argmax()]
        hits += best == exact[i]
    t = time.perf_counter() - t0
    print(f"   {short:10,d}   {short / N:32.2%}   {hits / nq:8.3f}   {t * 1e3:5.0f} ms")
```

Output (times from one of three runs):

```text
1. Attention over 128 keys with N(0, 1) query and key entries, 1,000 queries
   d_k     std of q.k   unscaled: entropy (bits), top weight   scaled by 1/sqrt(d_k): entropy, top weight
      16         3.95                      2.426        0.518                              6.322        0.066
      64         8.03                      0.957        0.769                              6.288        0.070
     256        15.98                      0.413        0.890                              6.301        0.068
   1,024        32.16                      0.192        0.947                              6.292        0.069
   (uniform attention over 128 keys: 7.000 bits)

2. SimHash with 256 random hyperplanes in 128 dimensions, 2,000 pairs per angle
   true angle   mean estimate   std of estimate
           10            9.93              2.57
           45           44.97              4.75
           90           90.14              5.78
          135          135.22              4.87

3. 100,000 unit vectors in 128 dimensions, 500 queries near known points; 64-bit SimHash codes
   exact search: 102 ms for all queries (recall 1 by definition)
   memory: vectors 48.8 MiB, codes 0.76 MiB
   short list   share of database scored exactly   recall@1   time
          100                              0.10%      0.592     440 ms
        1,000                              1.00%      0.846     517 ms
        5,000                              5.00%      0.964     829 ms
```

## [L6] Research frontier: geometry behind open questions

### Superposition: more features than dimensions

Near-orthogonality means a d-dimensional space can hold far more than d directions that barely interfere: 5,000 in 1,000 dimensions with every cosine within ±0.172, in the Python layer. Elhage et al. (2022) showed in small trained networks that models exploit this. When the features a model needs are sparse, so that few are active at once, it represents more features than it has neurons by assigning each a nearly orthogonal direction and tolerating the small interference. This *superposition* explains why individual neurons are often *polysemantic*, responding to several unrelated concepts, and it motivates dictionary learning: sparse autoencoders trained on a model's activations recover large sets of more interpretable directions, up to millions of features in a production language model (Bricken et al., 2023; Templeton et al., 2024). How much of a model's computation happens in superposition, and how to read it out reliably, are central questions of interpretability research.

### Intrinsic dimension and the manifold hypothesis

The curse of dimensionality of the L4 layer should make learning from images hopeless, yet it is not. The usual explanation is the *manifold hypothesis*: natural data lie near a low-dimensional structure inside the ambient space. Pope et al. (2021) estimated the intrinsic dimension of ImageNet at between 26 and 43, although each image has 150,528 pixel values, and found that datasets of lower intrinsic dimension are easier to learn and generalize from. Estimators such as TwoNN (Facco et al., 2017) infer the dimension from ratios of nearest-neighbour distances. The same tools applied to the hidden layers of trained networks show the intrinsic dimension of representations first rising and then falling through depth (Ansuini et al., 2019). Estimating intrinsic dimension reliably at scale, and connecting it to sample complexity, remains open.

### Hubness

In high dimensions some points appear among the k nearest neighbours of a disproportionate number of other points, while many points are nobody's neighbour (Radovanović, Nanopoulos and Ivanović, 2010). Hubness follows from distance concentration: points slightly closer than average to the centre of the data are slightly closer to everything. It degrades nearest-neighbour classification and retrieval, for example in cross-lingual word translation, where corrections that penalize hubs, such as cross-domain similarity local scaling (Conneau et al., 2018), improved accuracy substantially. Centring and normalizing embeddings, as in the L5 layer, reduces it.

### Adversarial examples

A perturbation of size ε in every coordinate changes a linear score wᵀx by up to ε‖w‖₁, which grows with the dimension. Goodfellow, Shlens and Szegedy (2015) argued from this linear view that high-dimensional models are vulnerable to imperceptible perturbations, and introduced the fast gradient sign method that exploits it. Concentration of measure gives a deeper version. Gilmer et al. (2018) studied data on two concentric spheres and showed that any classifier with a small but nonzero error rate has misclassified points within a small distance of most correctly classified ones, because on a high-dimensional sphere a set of moderate measure has almost the whole sphere close to it. Whether real image distributions force the same trade-off is still debated.

### Benign overfitting

Chapter [1.9](09-optimization.md) showed that gradient descent on underdetermined least squares finds the minimum-norm interpolating solution. Classical intuition says that interpolating noisy labels must overfit. Bartlett et al. (2020) proved that in high dimensions it need not. When the covariance of the features has many small directions, of large *effective rank*, the noise is absorbed into those directions, where it does little harm to predictions. This *benign overfitting*, with the related *double descent* curve of test error against model size (Belkin et al., 2019), is part of the explanation for why heavily overparameterized networks generalize. A complete theory for deep, nonlinear networks is open.

### Open problems

- How much of a large model's representation is in superposition, and can its features be recovered completely and faithfully?
- What is the right notion of dimension for real data, and does it predict how much data a task needs?
- Do concentration arguments set a fundamental limit on adversarial robustness for natural data, or only for idealized distributions?
- When is interpolation benign for deep networks, and how do architecture and optimizer shape the geometry that decides it?

## Summary

- In high dimensions almost all of a ball's volume lies near its surface, the ball fills a vanishing share of its enclosing cube, and Gaussian vectors concentrate on a thin shell of radius √d and width about 0.7.
- Random directions are nearly orthogonal, with cosines of order 1/√d, and exponentially many nearly orthogonal directions fit in d dimensions.
- Distances concentrate: the nearest and farthest neighbours of a point become almost equally far, so methods built on raw distances degrade, especially when most coordinates are irrelevant.
- All of this is concentration of measure: Lipschitz functions of many independent inputs are nearly constant. It is a curse for local methods, whose sample needs grow exponentially with dimension, and a blessing for random projections.
- The Johnson–Lindenstrauss lemma preserves all pairwise distances among n points within 1 ± ε in k = O(log n/ε²) dimensions, independent of the original dimension, with dense or very sparse random matrices.
- In production the same geometry explains the 1/√d scalings of initialization and attention, the use of cosine similarity on normalized embeddings, and approximate nearest-neighbour indexes (LSH, HNSW, product quantization) that trade recall for speed and memory.
- At the research frontier it underlies superposition in neural networks, the low intrinsic dimension of natural data, hubness, adversarial vulnerability and benign overfitting.

## Cheat sheet

| Fact | Formula or number | Consequence |
| --- | --- | --- |
| Ball volume | V\_d = π^(d/2)/Γ(d/2 + 1); V\_d = V\_(d−2) · 2π/d | peaks at d = 5, then vanishes; a fraction 1 − (1 − ε)ᵈ lies within ε of the surface |
| Gaussian norm | ‖X‖ ≈ √d ± 0.71 for X \~ N(0, I) | samples avoid the high-density centre |
| Random cosine | mean 0, standard deviation 1/√d; P(\|cos\| ≥ t) ≤ 2e^(−dt²/2) | unrelated embeddings score near 0 |
| Nearly orthogonal sets | about e^(dt²/4) directions with \|cos\| ≤ t | room for superposition |
| Distance concentration | nearest/farthest → 1 as d grows (0.89 at d = 1,000) | nearest neighbours lose meaning |
| Lipschitz concentration | P(\|f − Ef\| ≥ t) ≤ 2e^(−t²/(2L²)) | any smooth statistic is nearly constant |
| Johnson–Lindenstrauss | k ≥ 4 ln n/(ε²/2 − ε³/3) | k independent of D; optimal up to constants |
| Sparse projections | entries ±√(s/k) with probability 1/(2s) each | s = 3 (Achlioptas) or s = √D; same accuracy, less work |
| Nonparametric rate | n^(−2β/(2β + d)) | data needs explode with intrinsic dimension |
| Unit vectors | ‖a − b‖² = 2 − 2 cos(a, b) | cosine, inner product and distance rank alike |
| Attention scaling | softmax(QKᵀ/√dₖ) | without it the softmax saturates |
| SimHash | P(bit differs) = θ/π | Hamming distance estimates the angle |
| ANN indexes | LSH, HNSW graphs, IVF-PQ | measure recall against exact search, and benchmark brute force first |

## Exercises

1. **L3.** What fraction of a 50-dimensional ball lies within 1% of its surface?
2. **L3.** Predict the mean and standard deviation of ‖x‖ for x drawn from N(0, I) in 400 dimensions.
3. **L3.** Two embeddings in 2,500 dimensions have cosine 0.1. Is that surprising for unrelated random directions?
4. **L3.** A nearest-neighbour model gets worse as features are added. Explain why, and give three remedies.
5. **L3.** How many dimensions does the Johnson–Lindenstrauss bound require to preserve the squared distances among 10,000 points within 10%? What does the Python layer suggest about practice?
6. **L4.** Show that ‖X‖² has mean d and variance 2d for X \~ N(0, I\_d), and use the delta method to find the standard deviation of ‖X‖.
7. **L4.** Show that for a fixed vector u and a matrix R with independent N(0, 1/k) entries, k‖Ru‖²/‖u‖² has a chi-square distribution with k degrees of freedom.
8. **L4.** Using P(|cos| ≥ t) ≤ 2e^(−dt²/2) and the union bound, roughly how many random unit vectors in 10,000 dimensions can be drawn with all pairwise |cos| below 0.1?
9. **L4.** With β = 2, how much more data halves the mean squared error of the best estimator in 20 dimensions?
10. **L4.** Add a dense projection to the Rust crate that stores R as a contiguous matrix and computes all projections as one blocked matrix product. Predict how its speed compares with `Projection::apply` for the Gaussian map.
11. **L5.** Explain the 1/√dₖ in attention using the numbers of the L5 layer for dₖ = 256.
12. **L5.** Show that for unit vectors ‖a − b‖² = 2 − 2 cos(a, b).
13. **L5.** Two vectors are 60° apart. What is the expected Hamming distance between their 64-bit SimHash codes?
14. **L5.** Estimate the memory for one billion 768-dimensional float32 embeddings, and for the same embeddings compressed by product quantization to 64 bytes each.
15. **L6.** Why does superposition need the features to be sparse?
16. **L6.** How can a model that interpolates noisy training labels still predict well in high dimensions?

**Answer sketches.**

1. 1 − 0.99⁵⁰ = 0.395, as the Python layer prints.
2. Mean about √400 = 20, standard deviation about 0.71 whatever the dimension.
3. The standard deviation of the cosine is 1/√2500 = 0.02, so 0.1 is five standard deviations from 0: very unlikely by chance.
4. Irrelevant coordinates add noise of the same size to every distance, so the informative coordinates' contribution is drowned (97.3% accuracy fell to 69.2% with 1,000 irrelevant features). Remedies: feature selection, a learned metric or learned embedding, and dimension reduction fitted to the task.
5. k ≥ 4 ln 10,000/(0.005 − 0.000333) ≈ 7,895. In practice far fewer suffice for typical data: 200 points kept a 3.7% mean and 17% worst error at k = 1,000.
6. Each Xᵢ² has mean 1 and variance 2, and they are independent. The delta method with g(s) = √s gives Var(‖X‖) ≈ g′(d)² · 2d = (1/(4d)) · 2d = 1/2, a standard deviation of 0.71.
7. Each coordinate (Ru)ⱼ = Σᵢ Rⱼᵢuᵢ is Gaussian with mean 0 and variance ‖u‖²/k, and different coordinates use independent rows of R. So √k(Ru)ⱼ/‖u‖ are k independent standard normals, and the sum of their squares is chi-square with k degrees of freedom.
8. The failure probability is at most N²e^(−dt²/2) = N²e^(−50), which stays small for N up to about e²⁵ ≈ 7 × 10¹⁰ vectors.
9. The rate is n^(−4/24) = n^(−1/6), so halving the error needs 2⁶ = 64 times more data.
10. A blocked matrix product reuses each loaded block of R for many points and vectorizes well, so it should be several times faster than applying the map point by point through (index, value) pairs; NumPy's BLAS projected 200 points to k = 500 in under 100 ms. Sparse maps keep their advantage only when they are very sparse.
11. Logits of random vectors have standard deviation √dₖ = 16. Unscaled, the softmax gives 89% of the weight to one key on average and has entropy 0.41 bits, so the gradient reaches almost no other key; scaled, the entropy is 6.3 bits.
12. ‖a − b‖² = ‖a‖² + ‖b‖² − 2aᵀb = 2 − 2 cos(a, b).
13. Each bit differs with probability 60/180 = 1/3, so the expected Hamming distance is 64/3 ≈ 21.3.
14. 10⁹ × 768 × 4 bytes = 3.07 TB raw, against 64 GB with 64-byte codes, a factor of 48.
15. Directions that are only nearly orthogonal interfere a little. If few features are active at once, the interference terms are few and stay small; if many were active together, their small overlaps would add up and swamp the signal.
16. If the features have many small directions of variation, the minimum-norm interpolant spreads the label noise over those directions, which barely affect predictions on new points; the signal sits in the few large directions it fits well (benign overfitting).

## Interview questions

**L3. What is the curse of dimensionality?** As the dimension grows, volume concentrates in corners and shells, distances between random points concentrate, and covering a space with local neighbourhoods needs exponentially many samples. Methods that rely on local neighbourhoods or raw distances need far more data, or features that reduce the effective dimension.

**L3. Why are random high-dimensional vectors nearly orthogonal?** Their inner product is a sum of d independent zero-mean terms, so it grows like √d while the product of their norms grows like d. The cosine therefore shrinks like 1/√d.

**L3. Cosine similarity or Euclidean distance for embeddings?** For normalized vectors they rank neighbours identically, since ‖a − b‖² = 2 − 2 cos. Cosine ignores vector length, which often encodes frequency or confidence rather than meaning, so normalizing is the usual default.

**L4. State the Johnson–Lindenstrauss lemma and explain why k does not depend on D.** n points can be mapped linearly into O(log n/ε²) dimensions with all squared distances preserved within 1 ± ε. A random projection preserves each fixed vector's length up to a chi-square fluctuation that depends only on k, and the union bound over the n² pairs costs only a log n.

**L4. What is concentration of measure?** The phenomenon that a function of many independent random variables that is not too sensitive to any of them (for example, Lipschitz) is close to its mean with overwhelming probability, with tails like e^(−ct²).

**L5. Why does attention divide by √dₖ?** Dot products of vectors with unit-variance entries have variance dₖ. Without scaling, large logits saturate the softmax into a near one-hot distribution with vanishing gradients.

**L5. How would you choose an approximate nearest-neighbour index?** Start from the size of the collection, the memory budget, the recall target and the latency target. Below a few million vectors, exact search on a GPU or a graph index such as HNSW is often enough; for billions with tight memory, IVF-PQ. Always measure recall@k against exact search on real queries.

**L6. What is superposition?** A network representing more features than it has dimensions by assigning them nearly orthogonal directions, which works when features are sparse. It makes single neurons polysemantic and motivates sparse dictionary learning for interpretability.

**L6. Why can deep learning succeed despite the curse of dimensionality?** Natural data have low intrinsic dimension, tens rather than hundreds of thousands for ImageNet by one estimate, and networks learn features that discard irrelevant directions. The relevant dimension for sample complexity is the intrinsic one.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L3–L4 | Avrim Blum, John Hopcroft and Ravindran Kannan, [*Foundations of Data Science*](https://www.cs.cornell.edu/jeh/book.pdf) (free PDF) | High-dimensional geometry, random projections and the shell phenomenon for computer scientists |
| L4 | Roman Vershynin, [*High-Dimensional Probability*](https://webapps.math.uci.edu/~rvershyn/papers/HDP-book/HDP-book.html), 2nd ed. (free PDF) | The standard modern treatment of concentration of measure and its uses in data science |
| L5 | Yu. Malkov and D. Yashunin, ["Efficient and robust approximate nearest neighbor search using Hierarchical Navigable Small World graphs"](https://arxiv.org/abs/1603.09320) | The HNSW index behind most in-memory vector search |
| L5 | Matthijs Douze et al., ["The Faiss library"](https://arxiv.org/abs/2401.08281) (2024) | Product quantization, IVF and the engineering of billion-scale search |
| L6 | Nelson Elhage et al., ["Toy Models of Superposition"](https://transformer-circuits.pub/2022/toy_model/index.html) (2022) | How networks pack sparse features into nearly orthogonal directions |
| L6 | Phillip Pope et al., ["The Intrinsic Dimension of Images and Its Impact on Learning"](https://arxiv.org/abs/2104.08894) (2021) | Measuring the low-dimensional structure of image datasets |

---

[Contents](../README.md) · [Part I](README.md) · [← 1.10 Information theory](10-information-theory.md) · [1.12 Numerical computing →](12-numerical-computing.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
