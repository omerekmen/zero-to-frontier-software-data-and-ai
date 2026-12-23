"""AdaBoost with stumps from scratch, checked against scikit-learn: the training error, its
bound, the test error and the margins, round by round."""

import csv
from collections.abc import Iterator

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.ensemble import AdaBoostClassifier
from sklearn.model_selection import train_test_split

from tree import Array, Params, Tree


class AdaBoost:
    """Labels are -1 and +1. Each round fits a stump to the weighted data, gives it the vote
    alpha = log((1 - e) / e) / 2, and multiplies the weights of its mistakes by (1 - e) / e."""

    def __init__(self, n_rounds: int) -> None:
        self.n_rounds = n_rounds

    def fit(self, x: Array, y: Array) -> "AdaBoost":
        w = np.full(len(x), 1 / len(x))
        self.stumps: list[Tree] = []
        self.errors: list[float] = []
        self.alphas: list[float] = []
        for _ in range(self.n_rounds):
            stump = Tree(Params(max_depth=1, sklearn_rule=True)).fit(x, -w * y, w)
            wrong = np.sign(stump.predict(x)) != y
            e = float(w[wrong].sum())
            self.stumps.append(stump)
            self.errors.append(e)
            self.alphas.append(float(np.log((1 - e) / e) / 2))
            w = np.where(wrong, w / (2 * e), w / (2 * (1 - e)))
        return self

    def staged(self, x: Array) -> Iterator[Array]:
        """The weighted vote after 1, 2, ... rounds, divided by the total weight: a margin
        in [-1, 1] when multiplied by the label."""
        votes, total = np.zeros(len(x)), 0.0
        for stump, alpha in zip(self.stumps, self.alphas, strict=True):
            votes, total = votes + alpha * np.sign(stump.predict(x)), total + alpha
            yield votes / total


if __name__ == "__main__":
    x, labels = load_breast_cancer(return_X_y=True)
    y = 2 * labels - 1
    xt, xv, yt, yv = train_test_split(x, y, test_size=0.3, random_state=0, stratify=y)
    rounds = 200
    model = AdaBoost(rounds).fit(xt, yt)

    sk = AdaBoostClassifier(n_estimators=rounds, random_state=0).fit(xt, yt)
    weights = np.array(sk.estimator_weights_) / 2
    same = int(np.sum(np.isclose(weights, model.alphas, atol=1e-6)))
    print(f"1. Against scikit-learn's AdaBoostClassifier, {rounds} stumps")
    print(
        f"   votes that agree to 1e-6: {same} of {rounds} (scikit-learn's are doubled)"
    )
    print(f"   first three: {', '.join(f'{a:.4f}' for a in model.alphas[:3])}")

    print(
        "\n2. Round by round: errors in %, the bound of the training error, margins y f(x)"
    )
    print(
        "   rounds   weighted   training     bound   test    smallest   10th percentile"
    )
    bound = np.cumprod(
        2 * np.sqrt(np.array(model.errors) * (1 - np.array(model.errors)))
    )
    rows = []
    stages = zip(model.staged(xt), model.staged(xv), strict=True)
    for m, (ft, fv) in enumerate(stages, 1):
        train, test = np.mean(np.sign(ft) != yt), np.mean(np.sign(fv) != yv)
        margins = yt * ft
        rows.append((m, 100 * train, 100 * min(bound[m - 1], 1.0), 100 * test))
        if m in (1, 2, 5, 10, 20, 50, 100, 200):
            print(
                f"   {m:6d}   {100 * model.errors[m - 1]:8.2f}   {100 * train:8.2f}"
                f"   {100 * bound[m - 1]:7.2g}   {100 * test:4.2f}"
                f"   {margins.min():9.3f}   {np.quantile(margins, 0.1):15.3f}"
            )
    with open("adaboost.csv", "w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["round", "training_error", "bound", "test_error"])
        writer.writerows([(m, *(round(v, 4) for v in r)) for m, *r in rows])
