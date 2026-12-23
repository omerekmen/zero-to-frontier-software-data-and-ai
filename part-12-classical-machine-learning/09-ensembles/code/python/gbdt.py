"""Gradient boosting from scratch on top of tree.py. With second-order splits it reproduces
XGBoost's exact method; with first-order splits, scikit-learn's GradientBoosting."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass

import numpy as np
import xgboost as xgb
from sklearn.datasets import load_breast_cancer, load_diabetes
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.model_selection import KFold, train_test_split

from tree import Array, Params, Tree


@dataclass(frozen=True)
class Loss:
    """The best constant, the gradient and curvature in the margin f, and the mean loss."""

    start: Callable[[Array], float]
    derivatives: Callable[[Array, Array], tuple[Array, Array]]
    mean: Callable[[Array, Array], float]


def sigmoid(f: Array) -> Array:
    return 1 / (1 + np.exp(-f))


SQUARED = Loss(
    start=lambda y: float(y.mean()),
    derivatives=lambda y, f: (f - y, np.ones_like(f)),
    mean=lambda y, f: float(np.mean((y - f) ** 2) / 2),
)
LOGISTIC = Loss(
    start=lambda y: float(np.log(y.mean() / (1 - y.mean()))),
    derivatives=lambda y, f: (sigmoid(f) - y, sigmoid(f) * (1 - sigmoid(f))),
    mean=lambda y, f: float(np.mean(np.logaddexp(0, f) - y * f)),
)


class Booster:
    """F_m = F_{m-1} + learning_rate * tree_m, where tree_m is fitted to the derivatives of
    the loss at F_{m-1}. With newton_splits=False the splits use the gradient alone and only
    the leaf values use the curvature (Friedman, 2001)."""

    def __init__(
        self,
        loss: Loss,
        n_trees: int,
        learning_rate: float,
        params: Params,
        start: float | None = None,
        subsample: float = 1.0,
        newton_splits: bool = True,
        seed: int = 0,
    ) -> None:
        self.loss, self.n_trees, self.learning_rate = loss, n_trees, learning_rate
        self.params, self.start, self.subsample = params, start, subsample
        self.newton_splits, self.seed = newton_splits, seed

    def fit(self, x: Array, y: Array) -> "Booster":
        n, rng = len(x), np.random.default_rng(self.seed)
        self.base = self.loss.start(y) if self.start is None else self.start
        self.trees: list[Tree] = []
        f = np.full(n, self.base, dtype=np.float32)
        for _ in range(self.n_trees):
            g, h = self.loss.derivatives(y.astype(np.float32), f)
            rows = np.arange(n)
            if self.subsample < 1:
                rows = rng.permutation(n)[: int(self.subsample * n)]
            if self.newton_splits:
                tree = Tree(self.params, rng).fit(x[rows], g[rows], h[rows])
            else:
                tree = Tree(self.params, rng).fit(x[rows], g[rows], np.ones(len(rows)))
                leaf, size = tree.apply(x[rows]), len(tree.value)
                big_g = np.bincount(leaf, g[rows], minlength=size)
                big_h = np.bincount(leaf, h[rows], minlength=size)
                tree.value = list(
                    np.where(big_h > 0, -big_g / np.maximum(big_h, 1e-150), 0)
                )
            f = f + np.float32(self.learning_rate) * tree.predict(x).astype(np.float32)
            self.trees.append(tree)
        return self

    def staged(self, x: Array) -> Iterator[Array]:
        """The margin after 0, 1, 2, ... trees."""
        f = np.full(len(x), self.base, dtype=np.float32)
        yield f
        for tree in self.trees:
            f = f + np.float32(self.learning_rate) * tree.predict(x).astype(np.float32)
            yield f

    def predict(self, x: Array) -> Array:
        *_, f = self.staged(x)
        return f


if __name__ == "__main__":
    x, y = load_breast_cancer(return_X_y=True)
    xt, xv, yt, yv = train_test_split(x, y, test_size=0.3, random_state=0, stratify=y)
    xd, yd = load_diabetes(return_X_y=True)
    dt, dv, zt, zv = train_test_split(xd, yd, test_size=0.3, random_state=0)

    print("1. Second-order boosting against XGBoost, tree_method='exact' (100 trees)")
    print("   data            depth  rate   leaves: ours  XGBoost   largest difference")
    for depth, rate in ((3, 0.1), (6, 0.3)):
        params = Params(max_depth=depth, reg_lambda=1.0, min_child_weight=1.0)
        shared = {"n_estimators": 100, "max_depth": depth, "learning_rate": rate}
        ours = Booster(LOGISTIC, 100, rate, params, start=0.0).fit(xt, yt)
        theirs = xgb.XGBClassifier(tree_method="exact", base_score=0.5, **shared)
        margin = theirs.fit(xt, yt).predict(xv, output_margin=True)
        leaves = theirs.get_booster().trees_to_dataframe()["Feature"].eq("Leaf").sum()
        gap = np.abs(ours.predict(xv) - margin).max()
        n_leaves = sum(t.n_leaves for t in ours.trees)
        print(
            f"   breast cancer   {depth:5d}  {rate:4.1f}   {n_leaves:12d}  {leaves:7d}"
            f"   {gap:.1e} (margin)"
        )
        ours = Booster(SQUARED, 100, rate, params).fit(dt, zt)
        reg = xgb.XGBRegressor(tree_method="exact", base_score=zt.mean(), **shared)
        pred = reg.fit(dt, zt).predict(dv)
        leaves = reg.get_booster().trees_to_dataframe()["Feature"].eq("Leaf").sum()
        gap = np.abs(ours.predict(dv) - pred).max()
        n_leaves = sum(t.n_leaves for t in ours.trees)
        print(
            f"   diabetes        {depth:5d}  {rate:4.1f}   {n_leaves:12d}  {leaves:7d}"
            f"   {gap:.1e} (prediction, about 150)"
        )

    print("\n2. First-order splits against scikit-learn's GradientBoosting (100 trees)")
    sk = GradientBoostingRegressor(min_samples_leaf=10, random_state=0).fit(dt, zt)
    print(
        "   diabetes, leaves of at least 10 patients: largest difference in prediction"
    )
    for rule in (False, True):
        params = Params(max_depth=3, min_samples_leaf=10, sklearn_rule=rule)
        ours = Booster(SQUARED, 100, 0.1, params, newton_splits=False).fit(dt, zt)
        train_gap = np.abs(ours.predict(dt) - sk.predict(dt)).max()
        gap = np.abs(ours.predict(dv) - sk.predict(dv))
        name = "x <= threshold goes left" if rule else "x < threshold goes left "
        print(
            f"     {name}: training {train_gap:.1e}, test {gap.max():.1e}"
            f" ({np.sum(gap > 0.01)} of {len(zv)} patients differ)"
        )
    params = Params(max_depth=3, sklearn_rule=True)
    ours = Booster(LOGISTIC, 100, 0.1, params, newton_splits=False).fit(xt, yt)
    clf = GradientBoostingClassifier(random_state=0).fit(xt, yt)
    train_gap = np.abs(ours.predict(xt) - clf.decision_function(xt)).max()
    a, b = ours.predict(xv), clf.decision_function(xv)
    print(
        f"   breast cancer, log loss: training margins differ by at most {train_gap:.1e},"
        f"\n     test log loss {LOGISTIC.mean(yv, a):.4f} and {LOGISTIC.mean(yv, b):.4f},"
        f" same class on {np.sum((a > 0) == (b > 0))}/{len(yv)}"
    )

    print("\n3. How many trees? Diabetes, depth 3, 10-fold CV: RMSE after m trees")
    marks = (0, 10, 25, 50, 100, 200, 400)
    print("   learning rate " + "".join(f"  m={m:<4d}" for m in marks) + "   best")
    for rate in (0.3, 0.1, 0.03):
        errors = []
        for train, test in KFold(10, shuffle=True, random_state=0).split(xd):
            params = Params(max_depth=3, reg_lambda=1.0)
            fit = Booster(SQUARED, 400, rate, params).fit(xd[train], yd[train])
            errors.append([np.mean((yd[test] - f) ** 2) for f in fit.staged(xd[test])])
        rmse = np.sqrt(np.mean(errors, axis=0))
        best = int(rmse.argmin())
        cells = "".join(f"  {rmse[m]:6.2f}" for m in marks)
        print(f"   {rate:13.2f} {cells}   {rmse[best]:.2f} at m={best}")
