"""Kernels as inner products: an explicit feature map against its kernel, the size of the
feature spaces, which similarity functions are valid kernels, and kernel ridge regression
from scratch against scikit-learn."""

from math import comb, factorial

import numpy as np
from numpy.typing import NDArray
from sklearn.kernel_ridge import KernelRidge
from sklearn.linear_model import Ridge

Array = NDArray[np.float64]
rng = np.random.default_rng(0)


def sq_dist(a: Array, b: Array) -> Array:
    return np.maximum(
        (a**2).sum(1)[:, None] + (b**2).sum(1)[None, :] - 2 * a @ b.T, 0.0
    )


print("1. The polynomial kernel (x.z + 1)^2 in two dimensions")
x, z = rng.normal(size=(5, 2)), rng.normal(size=(5, 2))


def phi(v: Array) -> Array:
    r2 = np.sqrt(2.0)
    return np.column_stack(
        [
            np.ones(len(v)),
            r2 * v[:, 0],
            r2 * v[:, 1],
            v[:, 0] ** 2,
            v[:, 1] ** 2,
            r2 * v[:, 0] * v[:, 1],
        ]
    )


k_direct = (x @ z.T + 1) ** 2
k_features = phi(x) @ phi(z).T
print(
    f"   6 explicit features; max |k(x, z) - phi(x).phi(z)| over 25 pairs = {np.abs(k_direct - k_features).max():.1e}"
)

print(
    "\n2. How many features a kernel stands for: monomials of degree <= d in p inputs, C(p + d, d)"
)
for p in (2, 30, 784):
    print(
        f"   p = {p:4d}:  "
        + "   ".join(f"d = {d}: {comb(p + d, d):,}" for d in (2, 3, 5))
    )
print(
    "   The RBF kernel has infinitely many: exp(-g|x-z|^2) = exp(-g|x|^2) exp(-g|z|^2) sum_k (2g)^k (x.z)^k / k!"
)
xs, zs, g = 1.0, 0.5, 1.0
exact = np.exp(-g * (xs - zs) ** 2)
print(f"   one dimension, x = {xs}, z = {zs}, gamma = {g}: k = {exact:.10f}")
for terms in (1, 2, 3, 5, 8, 12):
    approx = (
        np.exp(-g * xs**2)
        * np.exp(-g * zs**2)
        * sum((2 * g) ** k * (xs * zs) ** k / factorial(k) for k in range(terms))
    )
    print(
        f"     first {terms:2d} terms of the series: {approx:.10f}   error {abs(approx - exact):.1e}"
    )

print(
    "\n3. Is it a kernel? Smallest eigenvalue of the Gram matrix on 200 random points in 5-D"
)
pts = rng.normal(size=(200, 5))
dots = pts @ pts.T
grams = {
    "linear x.z": dots,
    "RBF, gamma = 0.5": np.exp(-0.5 * sq_dist(pts, pts)),
    "polynomial (x.z + 1)^3": (dots + 1) ** 3,
    "sum RBF + linear": np.exp(-0.5 * sq_dist(pts, pts)) + dots,
    "product RBF * polynomial": np.exp(-0.5 * sq_dist(pts, pts)) * (dots + 1) ** 3,
    "exp(x.z / 5)": np.exp(dots / 5),
    "sigmoid tanh(0.5 x.z - 1)": np.tanh(0.5 * dots - 1),
    "negative distance -|x - z|": -np.sqrt(sq_dist(pts, pts)),
}
for name, gram in grams.items():
    ev = np.linalg.eigvalsh(gram)
    rel = ev[0] / ev[-1]
    verdict = (
        "valid (no negative eigenvalues beyond rounding)"
        if rel > -1e-10
        else "NOT a kernel"
    )
    print(
        f"   {name:28} min eigenvalue {ev[0]:11.3e}  (relative {rel:9.1e})  {verdict}"
    )

print(
    "\n4. Kernel ridge regression from scratch: alpha = (K + lambda I)^-1 y, f(x) = sum alpha_i k(x_i, x)"
)
xt = np.sort(rng.uniform(-3, 3, 80))[:, None]
yt = np.sin(2 * xt[:, 0]) + rng.normal(scale=0.2, size=80)
xq = np.linspace(-3, 3, 200)[:, None]
for gamma, lam in ((1.0, 0.1), (10.0, 0.1), (0.05, 0.1), (1.0, 10.0)):
    K = np.exp(-gamma * sq_dist(xt, xt))
    a = np.linalg.solve(K + lam * np.eye(len(xt)), yt)
    f = np.exp(-gamma * sq_dist(xq, xt)) @ a
    sk = KernelRidge(alpha=lam, kernel="rbf", gamma=gamma).fit(xt, yt).predict(xq)
    rmse = np.sqrt(np.mean((f - np.sin(2 * xq[:, 0])) ** 2))
    print(
        f"   gamma {gamma:5}, lambda {lam:4}: max |ours - sklearn| {np.abs(f - sk).max():.1e};"
        f" RMSE against sin(2x) {rmse:.3f}"
    )

print(
    "\n5. With the linear kernel, kernel ridge is ridge regression: X'(XX' + lambda I)^-1 y = (X'X + lambda I)^-1 X'y"
)
xl = rng.normal(size=(50, 8))
yl = xl @ rng.normal(size=8) + rng.normal(scale=0.1, size=50)
a = np.linalg.solve(xl @ xl.T + 2.0 * np.eye(50), yl)
w_dual = xl.T @ a
w_primal = Ridge(alpha=2.0, fit_intercept=False, solver="cholesky").fit(xl, yl).coef_
print(
    f"   n = 50 points, p = 8 features: max |w_dual - w_ridge| = {np.abs(w_dual - w_primal).max():.1e}"
)
print(
    "   the dual solves a 50 x 50 system, the primal an 8 x 8 one: use whichever of n and p is smaller"
)
