"""The worked example of chapter 12.5, by hand and checked by computer.

1. Bias and variance of a shrunk mean, c * xbar, for four draws from N(1, 4).
2. Shattering: which labelings thresholds and intervals can produce on a few points.
3. Sample sizes for a finite class of 101 thresholds, and the VC bound at the same size.
4. The Rademacher complexity of thresholds on three points, by listing all eight sign vectors.
"""

import itertools
import math
from fractions import Fraction

import numpy as np

# 1. Bias and variance of c * xbar. mu = 1, sigma^2 = 4, n = 4, so Var(xbar) = 1.
mu, sigma2, n = 1.0, 4.0, 4
print("1. Shrunk mean c * xbar, four draws from N(1, 4)")
print("     c    bias^2  variance       MSE   simulated MSE")
rng = np.random.default_rng(0)
xbar = rng.normal(mu, math.sqrt(sigma2), size=(200_000, n)).mean(axis=1)
for c in (0.0, 0.25, 0.5, 0.75, 1.0):
    bias2 = ((c - 1) * mu) ** 2
    var = c**2 * sigma2 / n
    sim = float(np.mean((c * xbar - mu) ** 2))
    print(f"  {c:4.2f}  {bias2:8.4f}  {var:8.4f}  {bias2 + var:8.4f}  {sim:14.4f}")
c_best = mu**2 / (mu**2 + sigma2 / n)
print(f"  best c = mu^2 / (mu^2 + sigma^2/n) = {c_best:.2f}")


# 2. Shattering. A class shatters a set if it produces all 2^k labelings of it.
def threshold_labelings(xs: list[float]) -> set[tuple[int, ...]]:
    """Labelings by h_t(x) = 1 if x >= t, for every t that makes a difference."""
    cuts = [min(xs) - 1, *xs, max(xs) + 1]
    return {tuple(int(x >= t) for x in xs) for t in cuts}


def interval_labelings(xs: list[float]) -> set[tuple[int, ...]]:
    """Labelings by h_ab(x) = 1 if a <= x <= b, including the empty interval."""
    ends = sorted(xs)
    labelings = {tuple(0 for _ in xs)}
    for a, b in itertools.combinations_with_replacement(ends, 2):
        labelings.add(tuple(int(a <= x <= b) for x in xs))
    return labelings


print("\n2. Shattering")
for name, rule, points in (
    ("thresholds", threshold_labelings, [[0.3], [0.3, 0.7]]),
    ("intervals", interval_labelings, [[0.3, 0.7], [0.2, 0.5, 0.8]]),
):
    for xs in points:
        got = rule(xs)
        missing = sorted(set(itertools.product((0, 1), repeat=len(xs))) - got)
        print(
            f"  {name:10s} on {len(xs)} point(s): {len(got)} of {2 ** len(xs)} labelings;"
            f" missing {missing if missing else 'none'}"
        )

# 3. A finite class: thresholds on a grid of 101 values in [0, 1].
size, eps, delta = 101, 0.05, 0.05
realizable = math.ceil((math.log(size) + math.log(1 / delta)) / eps)
agnostic = math.ceil((math.log(size) + math.log(2 / delta)) / (2 * eps**2))
print(f"\n3. Finite class, |H| = {size}, epsilon = {eps}, delta = {delta}")
print(f"  realizable: m >= (ln|H| + ln(1/delta)) / epsilon = {realizable}")
print(f"  agnostic:   m >= (ln|H| + ln(2/delta)) / (2 epsilon^2) = {agnostic}")
d, m = 1, agnostic
vc_gap = math.sqrt(2 * d * math.log(math.e * m / d) / m) + math.sqrt(
    math.log(1 / delta) / (2 * m)
)
print(f"  VC bound for all thresholds (d = 1) at m = {m}: gap <= {vc_gap:.4f}")

# 4. Rademacher complexity of one-sided thresholds (values -1/+1) on x1 < x2 < x3.
labelings = [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (1, 1, 1)]
print("\n4. Rademacher complexity of thresholds on three points")
print("  sigma          best labeling   (1/3) sum sigma_i h_i")
total = Fraction(0)
for sigma in itertools.product((-1, 1), repeat=3):
    scores = [
        Fraction(sum(s * h for s, h in zip(sigma, lab, strict=True)), 3)
        for lab in labelings
    ]
    best = max(range(len(labelings)), key=lambda k: scores[k])
    total += scores[best]
    print(f"  {sigma!s:14s} {labelings[best]!s:15s} {float(scores[best]):8.4f}")
rad = total / 8
massart = math.sqrt(3) * math.sqrt(2 * math.log(len(labelings))) / 3
print(f"  empirical Rademacher complexity = {float(rad):.4f} (= {rad})")
print(
    f"  Massart's bound sqrt(3) * sqrt(2 ln 4) / 3 = {massart:.4f}; all 8 labelings would give 1"
)
