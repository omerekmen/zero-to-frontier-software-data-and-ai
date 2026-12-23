"""The numbers in the answer sketches of the chapter's exercises."""

import csv
import pickle
from fractions import Fraction
from math import ceil, exp, log, sqrt

import numpy as np
import xgboost as xgb
from sklearn.datasets import load_breast_cancer, load_diabetes, make_friedman1
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.model_selection import train_test_split

from adaboost import AdaBoost
from flights import by_day
from practice import flights, grow_forest, x, y

x_new, f_new = make_friedman1(5000, n_features=10, noise=0.0, random_state=10_000)


def errors(model: RandomForestRegressor | GradientBoostingRegressor) -> str:
    """Mean squared errors on 10 training sets of 500 points and on new points, noise 1."""
    train, test = [], []
    for seed in range(10):
        a, b = make_friedman1(500, n_features=10, noise=1.0, random_state=seed)
        model.fit(a, b)
        train.append(np.mean((model.predict(a) - b) ** 2))
        test.append(np.mean((model.predict(x_new) - f_new) ** 2) + 1)
    return f"training {np.mean(train):6.3f}, test {np.mean(test):6.3f}"


print("ex2: 200 trees of different depths, Friedman's data, squared error")
for depth in (1, 3, None):
    forest = RandomForestRegressor(200, max_depth=depth, max_features=3, random_state=0)
    boosted = GradientBoostingRegressor(
        n_estimators=200, max_depth=depth, random_state=0
    )
    print(f"     depth {depth!s:4s}  forest   {errors(forest)}")
    print(f"                 boosting {errors(boosted)}")

print("ex3: 100 and 2,000 trees")
for trees in (100, 2000):
    forest = RandomForestRegressor(trees, max_features=3, n_jobs=2, random_state=0)
    boosted = GradientBoostingRegressor(n_estimators=trees, random_state=0)
    print(f"     {trees:5,} trees  forest   {errors(forest)}")
    print(f"                  boosting {errors(boosted)}")

print("ex4: a bootstrap sample of n = 4")
missed = Fraction(3, 4) ** 4
print(f"     a row is missed with probability {missed} = {float(missed):.4f}")
print(
    f"     distinct rows on average: 4 (1 - {missed}) = {float(4 * (1 - missed)):.4f}"
)

print("ex5: ten points of weight 1/10, three mistakes")
e = Fraction(3, 10)
print(f"     vote {log((1 - e) / e) / 2:.4f}; new weights: mistakes", end=" ")
print(
    f"{Fraction(1, 10) / (2 * e)} each, others {Fraction(1, 10) / (2 * (1 - e))} each"
)
print(f"     factor of the training bound {2 * sqrt(e * (1 - e)):.4f}")

print("ex6: a leaf with three positives and one negative at p = 1/2")
g, h = Fraction(-3, 2) + Fraction(1, 2), Fraction(4, 4)
for penalty in (0, 1):
    w = -g / (h + penalty)
    p = 1 / (1 + exp(-0.3 * float(w)))
    print(f"     lambda {penalty}: G = {g}, H = {h}, leaf {w}, p after 0.3 {p:.4f}")

print("ex8: Poisson loss, a leaf with counts 0, 2, 3, 1, starting from F = 0")
counts, f = np.array([0, 2, 3, 1]), 0.0
for step in range(1, 5):
    f -= float(np.sum(exp(f) - counts) / (len(counts) * exp(f)))
    print(f"     Newton step {step}: F = {f:.6f}")
print(f"     best constant log(3/2) = {log(1.5):.6f}")

print("ex9: a forest of 100 trees on diabetes, squared errors on test patients")
a, b = load_diabetes(return_X_y=True)
at, av, bt, bv = train_test_split(a, b, test_size=0.3, random_state=0)
forest = RandomForestRegressor(100, max_features=3, random_state=0).fit(at, bt)
each = np.array([tree.predict(av) for tree in forest.estimators_])
single = np.mean((each - bv) ** 2)
spread = np.mean((each - each.mean(axis=0)) ** 2)
print(f"     mean of the trees {single:.1f} - spread {spread:.1f}", end="")
print(f" = {single - spread:.1f}; forest {np.mean((forest.predict(av) - bv) ** 2):.1f}")

print("ex10: rounds until AdaBoost's training error must be zero, breast cancer")
a, labels = load_breast_cancer(return_X_y=True)
at, _, bt, _ = train_test_split(
    a, 2 * labels - 1, test_size=0.3, random_state=0, stratify=labels
)
n = len(bt)
print(f"     every edge at least 0.1: {ceil(log(n) / (2 * 0.1**2))} rounds for n = {n}")
model = AdaBoost(200).fit(at, bt)
edge = 0.5 - np.array(model.errors)
bound = np.cumprod(2 * np.sqrt((0.5 - edge) * (0.5 + edge)))
wrong = [int(np.sum(np.sign(vote) != bt)) for vote in model.staged(at)]
last = max(m for m, count in enumerate(wrong, 1) if count > 0)
print(f"     smallest edge in 200 rounds: {edge.min():.4f}")
print(f"     bound below 1/n from round {int(np.argmax(bound < 1 / n)) + 1};", end=" ")
print(f"no training mistakes after round {last}")

print("ex12: trees until the variance is within 5% of its floor")
with open("variance.csv") as file:
    rows = list(csv.DictReader(file))
formula = {(int(r["features"]), int(r["trees"])): float(r["formula"]) for r in rows}
for m in (10, 5, 3, 1):
    one, two = formula[m, 1], formula[m, 2]
    between = 2 * (one - two)  # (1 - rho) * variance
    floor = one - between
    print(f"     {m:2d} features: {ceil(between / (0.05 * floor)):4d} trees")

print("ex15: the size of two models of the flights (fold 1)")
train, valid, _ = by_day(flights)[0]
bagged = grow_forest(train)
nodes = sum(tree.tree_.node_count for tree in bagged.estimators_)
print(f"     forest: {len(bagged.estimators_)} trees, {nodes:,} nodes,", end=" ")
print(f"pickle {len(pickle.dumps(bagged)) / 1e6:.0f} MB")
booster = xgb.XGBClassifier(
    n_estimators=5000, learning_rate=0.1, early_stopping_rounds=50, n_jobs=2
)
booster.fit(x[train], y[train], eval_set=[(x[valid], y[valid])], verbose=False)
kept = booster.get_booster()[: booster.best_iteration + 1]
print(f"     XGBoost: {kept.num_boosted_rounds()} trees,", end=" ")
print(f"{len(kept.trees_to_dataframe()):,} nodes,", end=" ")
print(f"{len(kept.save_raw('ubj')) / 1e6:.1f} MB as binary JSON")
