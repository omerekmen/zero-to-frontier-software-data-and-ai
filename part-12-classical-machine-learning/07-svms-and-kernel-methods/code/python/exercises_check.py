"""The numbers in the exercise answer sketches."""

from math import exp, sqrt

import numpy as np
from sklearn.svm import SVC

print("4. Two points: (0, 0) labelled -1, (2, 2) labelled +1")
svc = SVC(kernel="linear", C=1e8, tol=1e-10).fit([[0.0, 0.0], [2.0, 2.0]], [-1, 1])
w = svc.coef_[0]
print(
    f"   w = {np.round(w, 6).tolist()}, b = {svc.intercept_[0]:.6f},"
    f" width 2/|w| = {2 / np.linalg.norm(w):.6f} (2 sqrt 2 = {2 * sqrt(2):.6f}),"
    f" alpha = {np.round(np.abs(svc.dual_coef_[0]), 6).tolist()}"
)

print("5. (x.z + 1)^2 for x = (1, 2), z = (3, -1), directly and through 6 features")
x, z = np.array([1.0, 2.0]), np.array([3.0, -1.0])


def phi(v: np.ndarray) -> np.ndarray:
    r = sqrt(2.0)
    return np.array([1.0, r * v[0], r * v[1], v[0] ** 2, v[1] ** 2, r * v[0] * v[1]])


print(f"   direct {(x @ z + 1) ** 2:.6f}; features {phi(x) @ phi(z):.6f}")

print("6. Hinge losses with the printed C = 1 coefficients of the worked example")
wr, br = np.array([0.846, 0.269]), -1.269
for p, label in (((1.5, 0.5), 1), ((3.0, 1.0), 1), ((1.0, 0.0), -1)):
    f = wr @ np.array(p) + br
    print(f"   {p}: f = {f:.4f}, hinge = {max(0.0, 1 - label * f):.4f}")

print("10. Rademacher term for the RBF kernel: B / sqrt(n) and twice it")
B, n = 7.47, 569
print(f"   B / sqrt(n) = {B / sqrt(n):.4f}; 2 B / sqrt(n) = {2 * B / sqrt(n):.4f}")

print(
    "11. Conditional hinge risk eta max(0, 1 - f) + (1 - eta) max(0, 1 + f), eta = 0.7"
)
fs = np.linspace(-2, 2, 4001)
risk = 0.7 * np.maximum(0, 1 - fs) + 0.3 * np.maximum(0, 1 + fs)
print(
    f"   minimum {risk.min():.4f} at f = {fs[risk.argmin()]:.4f}; 2 min(eta, 1 - eta) = {2 * 0.3:.4f}"
)

print("12. RBF: |phi(x) - phi(z)|^2 = 2 - 2 k(x, z), gamma = 0.5, distance 1")
print(f"   2 - 2 exp(-0.5) = {2 - 2 * exp(-0.5):.4f}")

print("13. Kernel matrix of 50 million points in float64")
print(f"   (5e7)^2 * 8 bytes = {(5e7) ** 2 * 8 / 1e15:.0f} PB")

print("15. Work per prediction: 13,746 support vectors, 20 features")
print(
    f"   {13_746 * 20:,} multiply-adds and 13,746 exponentials;"
    f" a 1000-feature approximation: {1000 * 20 + 1000:,} multiply-adds and 1000 cosines"
)

print("17. Random Fourier features for exp(-|x - z|^2 / 2), |x - z| = 1")
rng = np.random.default_rng(0)
xv, zv = np.zeros(5), np.r_[1.0, np.zeros(4)]
for m in (100, 10_000, 1_000_000):
    om = rng.normal(size=(m, 5))
    b = rng.uniform(0, 2 * np.pi, m)
    est = 2 * np.mean(np.cos(om @ xv + b) * np.cos(om @ zv + b))
    print(f"   m = {m:9,}: estimate {est:.4f} (exact {exp(-0.5):.4f})")
