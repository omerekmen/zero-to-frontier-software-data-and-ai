"""The numbers of the worked example: a majority vote, a bootstrap sample, three rounds of
AdaBoost, three rounds of gradient boosting and one second-order split."""

from fractions import Fraction as F
from math import comb, exp, log

import numpy as np
import xgboost as xgb
from sklearn.ensemble import AdaBoostClassifier

print("1. Majority vote of B independent classifiers, each right with probability p")
print("      B    p = 0.51   p = 0.60   p = 0.70")
for size in (1, 5, 25, 101, 1001):
    cells = []
    for q in (0.51, 0.60, 0.70):
        wins = range(size // 2 + 1, size + 1)
        cells.append(sum(comb(size, k) * q**k * (1 - q) ** (size - k) for k in wins))
    print(f"   {size:4d}   " + "   ".join(f"{c:8.4f}" for c in cells))

print(
    "\n2. Share of the n training points that a bootstrap sample holds: 1 - (1 - 1/n)^n"
)
for n in (6, 14, 100, 10_000):
    print(f"   n = {n:5d}: {1 - (1 - 1 / n) ** n:.4f}")
print(f"   limit: 1 - 1/e = {1 - exp(-1):.4f}")

print("\n3. AdaBoost on x = 1..8 with labels + + - - - - + +")
xs = list(range(1, 9))
ys = [1, 1, -1, -1, -1, -1, 1, 1]
w = [F(1, 8)] * 8
votes = [0.0] * 8
bound = 1.0
stumps: list[tuple[str, list[int]]] = [
    ("x < 2.5 gives +, else -", [1 if x < 2.5 else -1 for x in xs]),
    ("x > 6.5 gives +, else -", [1 if x > 6.5 else -1 for x in xs]),
    ("always +", [1] * 8),
]
for name, guess in stumps:
    e = sum((wi for wi, a, b in zip(w, guess, ys, strict=True) if a != b), F(0))
    alpha = 0.5 * log((1 - e) / e)
    bound *= 2 * float(e * (1 - e)) ** 0.5
    w = [
        wi / (2 * e) if a != b else wi / (2 * (1 - e))
        for wi, a, b in zip(w, guess, ys, strict=True)
    ]
    votes = [v + alpha * a for v, a in zip(votes, guess, strict=True)]
    wrong = sum((v > 0) != (yi > 0) for v, yi in zip(votes, ys, strict=True))
    print(f"   {name}: weighted error {e}, vote {alpha:.4f}")
    print(f"      new weights {', '.join(str(wi) for wi in w)}")
    print(f"      training errors of the sum {wrong}/8, bound {bound:.4f}")
print("   final sums " + ", ".join(f"{v:.4f}" for v in votes))
sk = AdaBoostClassifier(n_estimators=3, random_state=0)
sk.fit(np.array(xs)[:, None], ys)
print(
    "   scikit-learn's votes, halved: "
    + ", ".join(f"{v / 2:.4f}" for v in sk.estimator_weights_)
)

print("\n4. Gradient boosting, squared error, learning rate 1/2, stumps (data of 12.8)")
y = [F(v) for v in (5, 6, 5, 10, 11, 12)]


def squares(values: list[F], center: F) -> F:
    return sum(((v - center) ** 2 for v in values), F(0))


def show(values: list[F]) -> str:
    return ", ".join(f"{float(v):.4f}" for v in values)


mean = sum(y, F(0)) / 6
f = [mean] * 6
print(f"   start: F = {mean} = {float(mean):.4f}, SSE = {float(squares(y, mean)):.4f}")
for m in range(1, 5):
    r = [a - b for a, b in zip(y, f, strict=True)]
    options = []
    for k in range(1, 6):
        left, right = sum(r[:k], F(0)) / k, sum(r[k:], F(0)) / (6 - k)
        options.append((squares(r[:k], left) + squares(r[k:], right), k, left, right))
    _, k, left, right = min(options)
    f = [v + (left if i < k else right) / 2 for i, v in enumerate(f)]
    rest = squares([a - b for a, b in zip(y, f, strict=True)], F(0))
    print(f"   tree {m}: x < {k + 0.5}, leaves {show([left])} and {show([right])}")
    print(f"      F = {show(f)}; SSE = {float(rest):.4f}")

print(
    "\n5. One second-order split: the students of 12.8, log loss, lambda = 1, p = 1/2"
)
studied = [1, 2, 2, 3, 4, 4, 5, 6, 6, 7, 8, 9, 9, 1]
passed = [0, 0, 0, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1, 0]
g = [F(1, 2) - p for p in passed]
h = [F(1, 4)] * 14
G, H = sum(g, F(0)), sum(h, F(0))


def score(a: F, b: F) -> F:
    return a * a / (b + 1)


root = score(G, H)
print(f"   root: G = {G}, H = {H}, G^2 / (H + 1) = {root} = {float(root):.4f}")
for cut in (1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5):
    a = sum((gi for gi, s in zip(g, studied, strict=True) if s < cut), F(0))
    b = sum((hi for hi, s in zip(h, studied, strict=True) if s < cut), F(0))
    gain = (score(a, b) + score(G - a, H - b) - root) / 2
    print(
        f"   studied < {cut}: G_L = {a!s:>4s}, H_L = {b!s:>4s}, gain {float(gain):.4f},"
        f" leaves {show([-a / (b + 1)])} and {show([-(G - a) / (H - b + 1)])}"
    )
model = xgb.train(
    {
        "objective": "binary:logistic",
        "max_depth": 1,
        "learning_rate": 1.0,
        "tree_method": "exact",
        "base_score": 0.5,
        "min_child_weight": 0,
    },
    xgb.DMatrix(np.array(studied, dtype=float)[:, None], np.array(passed)),
    num_boost_round=1,
)
print(
    "   XGBoost:",
    model.get_dump(with_stats=True)[0].replace("\n", " ").replace("\t", ""),
)
