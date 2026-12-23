"""Measuring the capacity of a class of models three ways.

Part 1: growth functions by brute force. Each labeling of n random points in the plane is
tested for separability by a line with a linear program, and the count is compared with
Cover's formula, Sauer's bound and 2^n; axis-aligned rectangles shatter 4 points but not 5.
Part 2: empirical Rademacher complexity by Monte Carlo, for thresholds and intervals on a
line (exact sup over the class by prefix sums) and for linear functions of norm at most 1.
Part 3: random labels. The share of random labelings of 40 points that a linear classifier
can fit, against Cover's formula. Writes separable.csv for the chart.
"""

import itertools
import math

import numpy as np
from scipy.optimize import linprog

rng = np.random.default_rng(2)


def separable(x: np.ndarray, y: np.ndarray) -> bool:
    """True if some w, b give y_i (w . x_i + b) >= 1 for all i: a feasibility LP."""
    n, d = x.shape
    a_ub = -y[:, None] * np.hstack([x, np.ones((n, 1))])
    res = linprog(np.zeros(d + 1), A_ub=a_ub, b_ub=-np.ones(n), bounds=(None, None))
    return bool(res.status == 0)


def cover_count(n: int, dims: int) -> int:
    """Labelings of n points in general position separable by an affine hyperplane in R^dims."""
    return 2 * sum(math.comb(n - 1, k) for k in range(dims + 1))


print("Part 1: growth function of lines in the plane (VC dimension 3)")
print("  n   separable  Cover  Sauer   2^n")
for n in range(1, 9):
    x = rng.normal(size=(n, 2))
    count = sum(
        separable(x, np.array(labels))
        for labels in itertools.product((-1.0, 1.0), repeat=n)
    )
    sauer = sum(math.comb(n, i) for i in range(4))
    print(f"  {n}  {count:9d}  {cover_count(n, 2):5d}  {sauer:5d}  {2**n:4d}")

xor = np.array([[0.0, 0.0], [1.0, 1.0], [0.0, 1.0], [1.0, 0.0]])
xor_count = sum(
    separable(xor, np.array(labels))
    for labels in itertools.product((-1.0, 1.0), repeat=4)
)
print(
    f"  four points at the corners of a square: {xor_count} of 16 (the two XOR labelings fail)"
)


def rectangle_count(points: np.ndarray) -> int:
    """Labelings realizable by an axis-aligned rectangle: the box around the positives
    must contain no negative (the all-negative labeling uses an empty rectangle)."""
    count = 0
    for labels in itertools.product((0, 1), repeat=len(points)):
        mask = np.array(labels, dtype=bool)
        if not mask.any():
            count += 1
            continue
        lo, hi = points[mask].min(axis=0), points[mask].max(axis=0)
        inside = np.all((points >= lo) & (points <= hi), axis=1)
        count += int(not np.any(inside & ~mask))
    return count


diamond = np.array([[0.0, 1.0], [1.0, 0.0], [0.0, -1.0], [-1.0, 0.0]])
print(f"  rectangles, 4 points in a diamond: {rectangle_count(diamond)} of 16")
print(
    f"  rectangles, the diamond and its centre: "
    f"{rectangle_count(np.vstack([diamond, [0.0, 0.0]]))} of 32"
)

print("\nPart 2: empirical Rademacher complexity, 2,000 sign vectors per estimate")
print(
    "      n  thresholds  bound   intervals  bound   linear  bound  sqrt(n)*intervals"
)
DRAWS = 2000
for n in (10, 100, 1000, 10_000):
    # Thresholds and intervals depend only on the order of the points, so the points
    # need not be drawn; linear functions use n random points on the unit sphere in R^10.
    x = rng.normal(size=(n, 10))
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    thr = np.empty(DRAWS)
    itv = np.empty(DRAWS)
    lin = np.empty(DRAWS)
    for k in range(DRAWS):
        s = rng.choice([-1.0, 1.0], size=n)
        prefix = np.concatenate([[0.0], np.cumsum(s)])
        total = prefix[-1]
        # threshold cut after k points, +1 above: sum = total - 2 prefix_k; both orientations
        thr[k] = np.max(np.abs(total - 2 * prefix)) / n
        # interval (i, j]: sum = 2 (prefix_j - prefix_i) - total, the empty interval included
        best_inside = np.max(prefix - np.minimum.accumulate(prefix))
        itv[k] = (2 * best_inside - total) / n
        lin[k] = np.linalg.norm(s @ x) / n
    thr_bound = math.sqrt(2 * math.log(2 * n) / n)
    itv_bound = math.sqrt(2 * math.log(n * (n + 1) / 2 + 1) / n)
    print(
        f"  {n:5d}  {thr.mean():10.4f} {thr_bound:6.4f}  {itv.mean():10.4f} {itv_bound:6.4f}"
        f"  {lin.mean():6.4f} {1 / math.sqrt(n):6.4f}  {math.sqrt(n) * itv.mean():17.3f}"
    )

print("\nPart 3: random labels on n = 40 Gaussian points; 200 labelings per dimension")
print("  dims  fitted   Cover")
N_POINTS, TRIALS = 40, 200
rows = []
for dims in (2, 6, 10, 14, 16, 18, 19, 20, 22, 24, 28, 34):
    fitted = 0
    for _ in range(TRIALS):
        x = rng.normal(size=(N_POINTS, dims))
        y = rng.choice([-1.0, 1.0], size=N_POINTS)
        fitted += separable(x, y)
    share = fitted / TRIALS
    formula = cover_count(N_POINTS, dims) / 2**N_POINTS
    rows.append((dims, share, formula))
    print(f"  {dims:4d}  {share:6.3f}  {formula:6.3f}")
print(
    f"  half of all labelings fit at dims + 1 = n/2, that is dims = {N_POINTS // 2 - 1}"
)

with open("separable.csv", "w") as out:
    out.write("dims,fitted,cover\n")
    out.writelines(
        f"{dims},{share:.3f},{formula:.4f}\n" for dims, share, formula in rows
    )
