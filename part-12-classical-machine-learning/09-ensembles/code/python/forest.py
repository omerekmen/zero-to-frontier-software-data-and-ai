"""Bagging and random forests from scratch on top of tree.py, checked against scikit-learn,
with the out-of-bag error as trees are added."""

from collections.abc import Iterator

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

from tree import Array, Params, Tree


class Forest:
    """Fully grown trees on bootstrap samples; each split sees max_features random features.
    With max_features equal to the number of columns this is bagging. Labels are 0 and 1."""

    def __init__(self, n_trees: int, max_features: int, seed: int) -> None:
        self.n_trees, self.max_features, self.seed = n_trees, max_features, seed

    def fit(self, x: Array, y: Array) -> "Forest":
        n, rng = len(x), np.random.default_rng(self.seed)
        params = Params(max_features=self.max_features)
        self.trees: list[Tree] = []
        self.missed: list[Array] = []  # for each tree, the rows its sample did not draw
        for _ in range(self.n_trees):
            rows = rng.integers(0, n, n)
            self.trees.append(Tree(params, rng).fit(x[rows], -y[rows], np.ones(n)))
            self.missed.append(np.setdiff1d(np.arange(n), rows))
        return self

    def predict_proba(self, x: Array) -> Array:
        """The mean of the trees' leaf shares: the forest's estimate of P(y = 1)."""
        return np.mean([tree.predict(x) for tree in self.trees], axis=0)

    def staged_out_of_bag(self, x: Array) -> Iterator[Array]:
        """After each tree, every training row's mean prediction by the trees that did not
        train on it; NaN while there is none."""
        votes, counts = np.zeros(len(x)), np.zeros(len(x))
        for tree, rows in zip(self.trees, self.missed, strict=True):
            votes[rows] += tree.predict(x[rows])
            counts[rows] += 1
            yield np.divide(
                votes, counts, out=np.full(len(x), np.nan), where=counts > 0
            )


def accuracy(score: Array, y: Array) -> float:
    """Over the rows that have a score."""
    known = ~np.isnan(score)
    return float(np.mean((score[known] > 0.5) == y[known]))


def summary(values: list[float]) -> str:
    return f"{np.mean(values):.4f} (sd {np.std(values):.4f})"


if __name__ == "__main__":
    x, y = load_breast_cancer(return_X_y=True)
    xt, xv, yt, yv = train_test_split(x, y, test_size=0.3, random_state=0, stratify=y)
    seeds, p = range(10), x.shape[1]
    print(f"breast cancer: {len(xt)} training and {len(xv)} test tumours, {p} features")

    print("\n1. The tree learner with g = -y and h = 1 is CART with Gini")
    tree = Tree(Params()).fit(xt, -yt, np.ones(len(xt)))
    sk = DecisionTreeClassifier(random_state=0).fit(xt, yt)
    print(f"   leaves: ours {tree.n_leaves}, scikit-learn {sk.get_n_leaves()}")
    print(f"   root: feature {tree.feature[0]} at {tree.threshold[0]:.2f}", end="")
    print(f", scikit-learn {sk.tree_.feature[0]} at {sk.tree_.threshold[0]:.2f}")

    print("\n2. 200 trees, 10 seeds: accuracy, mean (standard deviation)")
    print("                                        test              out of bag")
    for name, m in (("bagging, 30 features", p), ("forest, 5 features", 5)):
        results: dict[str, list[float]] = {
            "test": [],
            "oob": [],
            "sk": [],
            "sk oob": [],
        }
        for seed in seeds:
            ours = Forest(200, m, seed).fit(xt, yt)
            *_, out_of_bag = ours.staged_out_of_bag(xt)
            results["test"].append(accuracy(ours.predict_proba(xv), yv))
            results["oob"].append(accuracy(out_of_bag, yt))
            theirs = RandomForestClassifier(
                200, max_features=m, oob_score=True, random_state=seed
            ).fit(xt, yt)
            results["sk"].append(float(theirs.score(xv, yv)))
            results["sk oob"].append(float(theirs.oob_score_))
        print(f"   {name:21s} ours           {summary(results['test'])}", end="")
        print(f"   {summary(results['oob'])}")
        print(f"   {'':21s} scikit-learn   {summary(results['sk'])}", end="")
        print(f"   {summary(results['sk oob'])}")
    one = [
        DecisionTreeClassifier(random_state=s).fit(xt, yt).score(xv, yv) for s in seeds
    ]
    print(f"   {'one tree':21s} scikit-learn   {summary(one)}")

    print("\n3. Errors as trees are added (forest of part 2, seed 0)")
    print("   trees   rows never out of bag   out-of-bag error   test error")
    forest = Forest(400, 5, 0).fit(xt, yt)
    votes = np.zeros(len(xv))
    for b, out_of_bag in enumerate(forest.staged_out_of_bag(xt), 1):
        votes += forest.trees[b - 1].predict(xv)
        if b in (1, 5, 10, 25, 50, 100, 200, 400):
            print(
                f"   {b:5d}   {np.isnan(out_of_bag).sum():21d}"
                f"   {1 - accuracy(out_of_bag, yt):16.4f}   {1 - accuracy(votes / b, yv):10.4f}"
            )
