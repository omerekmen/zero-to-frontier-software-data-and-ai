"""The chapter's worked example: a maximum-margin line found by hand and checked with exact
fractions and with scikit-learn, the effect of C on a soft margin, and a kernel that makes
a one-dimensional problem separable."""

from fractions import Fraction as F

import numpy as np
from sklearn.svm import SVC

# 1. Eight points, the widest separating line by hand
pos = [(3, 1), (3, -1), (6, 1), (6, -1)]
neg = [(1, 0), (0, 1), (0, -1), (-1, 0)]
pts = pos + neg
y = [1] * 4 + [-1] * 4
w, b = (F(1), F(0)), F(-2)  # the line x1 = 2
print("1. Hard margin by hand: w = (1, 0), b = -2, the line x1 = 2")
for p, label in zip(pts, y, strict=True):
    margin = label * (w[0] * p[0] + w[1] * p[1] + b)
    print(f"   {p!s:8} y = {label:+d}   y(w.x + b) = {margin}")
alpha = {(1, 0): F(1, 2), (3, 1): F(1, 4), (3, -1): F(1, 4)}
w_dual = [
    sum(a * lab * p[k] for p, lab in zip(pts, y) if (a := alpha.get(p, 0)))
    for k in (0, 1)
]
sum_ay = sum(alpha.get(p, 0) * lab for p, lab in zip(pts, y, strict=True))
dual = sum(alpha.values()) - F(1, 2) * (w[0] ** 2 + w[1] ** 2)
print(
    "   dual: alpha = 1/2 for (1, 0), 1/4 for (3, 1) and (3, -1);"
    f" w = sum alpha y x = ({w_dual[0]}, {w_dual[1]})"
)
print(
    f"   sum alpha y = {sum_ay}; dual objective {dual} = primal objective {(w[0] ** 2) / 2}"
)
print(f"   margin width 2/||w|| = {2 / (w[0] ** 2 + w[1] ** 2) ** F(1, 2)}")

X, Y = np.array(pts, dtype=float), np.array(y)
hard = SVC(kernel="linear", C=1e6, tol=1e-8).fit(X, Y)
print(
    f"   scikit-learn, C = 1e6: w = {np.round(hard.coef_[0], 6).tolist()}, "
    f"b = {hard.intercept_[0]:.6f}"
)
print(
    f"   support vectors {hard.support_vectors_.tolist()}, "
    f"alpha {np.round(np.abs(hard.dual_coef_[0]), 6).tolist()}"
)

# 2. Soft margin: one positive point inside the gap
print("\n2. Soft margin: add a positive point at (1.5, 0.5)")
Xs, Ys = np.vstack([X, [1.5, 0.5]]), np.append(Y, 1)
print("        C   w1       w2        b      width   SVs   sum of hinge losses")
for C in (0.1, 1.0, 10.0, 100.0):
    m = SVC(kernel="linear", C=C, tol=1e-8).fit(Xs, Ys)
    wv, bv = m.coef_[0], m.intercept_[0]
    hinge = np.maximum(0.0, 1.0 - Ys * (Xs @ wv + bv)).sum()
    print(
        f"   {C:6g}  {wv[0]:6.3f}  {wv[1]:7.3f}  {bv:7.3f}  {2 / np.linalg.norm(wv):6.3f}"
        f"  {len(m.support_):4d}   {hinge:6.3f}"
    )

# 3. A kernel: four points on a line that no threshold separates
xs = [F(-2), F(-1), F(1), F(2)]
ys = [1, -1, -1, 1]
print("\n3. Kernel: x = -2, -1, 1, 2 with labels +, -, -, +")
print("   phi(x) = (x, x^2); k(x, z) = phi(x).phi(z) = x z + x^2 z^2")
K = [[a * c + a * a * c * c for c in xs] for a in xs]
for a, row in zip(xs, K, strict=True):
    print(f"   x = {a!s:3}  k(x, .) = {', '.join(str(v) for v in row)}")
a9 = F(1, 9)
w2 = sum(a9 * lab * x * x for x, lab in zip(xs, ys, strict=True))
w1 = sum(a9 * lab * x for x, lab in zip(xs, ys, strict=True))
b1 = 1 - w2 * 4  # from the margin condition at x = 2
print(f"   all alpha = 1/9: w = ({w1}, {w2}), b = {b1}; boundary x^2 = {-b1 / w2}")
for x in (F(0), F(3, 2), F(3)):
    f = sum(
        a9 * lab * (xi * x + xi * xi * x * x) for xi, lab in zip(xs, ys, strict=True)
    )
    print(f"   f({x}) = sum alpha y k(x_i, x) + b = {f + b1}")
Kf = np.array(K, dtype=float)
pre = SVC(kernel="precomputed", C=1e6, tol=1e-8).fit(Kf, np.array(ys))
alpha_sk = dict(
    zip(pre.support_.tolist(), np.abs(pre.dual_coef_[0]).tolist(), strict=True)
)
print(
    "   scikit-learn, precomputed kernel: alpha by point "
    + ", ".join(f"x = {xs[i]}: {alpha_sk.get(i, 0.0):.6f}" for i in range(4))
    + f"; b = {pre.intercept_[0]:.6f}"
)
print("   (a different alpha, the same w and b: the dual solution is not unique here)")

# 4. The Gaussian (RBF) kernel as a similarity
print("\n4. RBF kernel exp(-gamma |x - z|^2) with gamma = 0.5")
for d in (0, 1, 2, 3):
    print(f"   distance {d}: k = {np.exp(-0.5 * d * d):.4f}")
