"""Decision trees in a real workflow: choosing the size, missing values, categorical
features, feature importances, extrapolation and instability."""

import numpy as np
from sklearn.compose import make_column_transformer
from sklearn.datasets import load_breast_cancer
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.model_selection import (
    GridSearchCV,
    StratifiedKFold,
    cross_val_score,
    train_test_split,
    validation_curve,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor, export_text

rng = np.random.default_rng(0)
cv = StratifiedKFold(5, shuffle=True, random_state=0)
x, y = load_breast_cancer(return_X_y=True)
names = load_breast_cancer().feature_names

print("1. How big? Breast cancer, 5-fold cross-validation")
full = cross_val_score(DecisionTreeClassifier(random_state=0), x, y, cv=cv)
print(f"   fully grown tree: CV accuracy {full.mean():.4f}")
for param, values in (
    ("max_depth", [1, 2, 3, 4, 5, 6, 8]),
    ("min_samples_leaf", [1, 2, 5, 10, 20, 50]),
    ("max_leaf_nodes", [2, 4, 8, 16, 32]),
):
    search = GridSearchCV(
        DecisionTreeClassifier(random_state=0), {param: values}, cv=cv
    ).fit(x, y)
    row = "  ".join(
        f"{v}: {s:.4f}"
        for v, s in zip(values, search.cv_results_["mean_test_score"], strict=True)
    )
    print(f"   {param:16}  {row}")
x_tr, x_te, y_tr, y_te = train_test_split(
    x, y, test_size=0.3, stratify=y, random_state=0
)
path = DecisionTreeClassifier(random_state=0).cost_complexity_pruning_path(x_tr, y_tr)
alphas = path.ccp_alphas[:-1]  # the last alpha leaves only the root
train, test = validation_curve(
    DecisionTreeClassifier(random_state=0),
    x,
    y,
    param_name="ccp_alpha",
    param_range=alphas,
    cv=cv,
)
leaves = [
    DecisionTreeClassifier(random_state=0, ccp_alpha=a).fit(x, y).get_n_leaves()
    for a in alphas
]
rows = np.column_stack([alphas, train.mean(1), test.mean(1), leaves])
np.savetxt(
    "alpha_curve.csv",
    rows,
    delimiter=",",
    header="ccp_alpha,train_accuracy,cv_accuracy,leaves",
    comments="",
    fmt="%.6g",
)
print("   ccp_alpha from the training split's pruning path; CV on all 569 tumours:")
print("     ccp_alpha   train acc   CV acc   leaves (fitted on all 569)")
for r in rows:
    print(f"    {r[0]:9.5f}   {r[1]:9.4f}   {r[2]:.4f}   {int(r[3]):6d}")
best = rows[np.argmax(rows[:, 2])]
print(
    f"   best ccp_alpha {best[0]:.5f}: CV accuracy {best[2]:.4f} with {int(best[3])} leaves"
)

print("\n2. Missing values: y depends on x0; 30% of x0 removed, two ways (4,000 rows)")
n = 4000
xs = rng.normal(size=(n, 4))
ys = (xs[:, 0] + 0.5 * xs[:, 1] + rng.normal(0, 0.5, n) > 0).astype(int)
for how in ("at random", "when x0 is large"):
    xm = xs.copy()
    if how == "at random":
        drop = rng.random(n) < 0.3
    else:  # missing not at random: the larger x0, the likelier it is unrecorded
        drop = rng.random(n) < 0.6 * (xs[:, 0] > 0)
    xm[drop, 0] = np.nan
    a_tr, a_te, b_tr, b_te = train_test_split(xm, ys, test_size=0.5, random_state=0)
    scores = []
    for model in (
        DecisionTreeClassifier(min_samples_leaf=20, random_state=0),
        make_pipeline(
            SimpleImputer(strategy="median"),
            DecisionTreeClassifier(min_samples_leaf=20, random_state=0),
        ),
        make_pipeline(
            SimpleImputer(strategy="median", add_indicator=True),
            DecisionTreeClassifier(min_samples_leaf=20, random_state=0),
        ),
    ):
        scores.append(model.fit(a_tr, b_tr).score(a_te, b_te))
    print(
        f"   missing {how:16} ({drop.mean():.0%}): NaN handled by the tree {scores[0]:.4f},"
        f" median imputed {scores[1]:.4f}, imputed + indicator {scores[2]:.4f}"
    )

print(
    "\n3. A categorical feature with 24 categories (binary target, 6,000 rows, test 50%)"
)
n = 6000
cat = rng.integers(0, 24, n)
good = rng.permutation(24)[:8]  # 8 of the 24 categories raise the odds
num = rng.normal(size=(n, 3))
logit = 2.5 * np.isin(cat, good) - 1.2 + num[:, 0]
yc = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
xc = np.column_stack([cat, num])
c_tr, c_te, d_tr, d_te = train_test_split(xc, yc, test_size=0.5, random_state=0)
cands = {
    "integer codes as numbers": DecisionTreeClassifier(random_state=0),
    "one-hot, 24 columns": make_pipeline(
        make_column_transformer(
            (OneHotEncoder(sparse_output=False), [0]), remainder="passthrough"
        ),
        DecisionTreeClassifier(random_state=0),
    ),
    "categorical_features=[0]": DecisionTreeClassifier(
        categorical_features=[0], random_state=0
    ),
}
print(
    "   encoding                    depth   CV-chosen min_samples_leaf   test accuracy"
)
for label, model in cands.items():
    key = (
        "decisiontreeclassifier__min_samples_leaf"
        if hasattr(model, "steps")
        else "min_samples_leaf"
    )
    search = GridSearchCV(model, {key: [1, 5, 20, 50, 100]}, cv=cv).fit(c_tr, d_tr)
    est = search.best_estimator_
    tree = est[-1] if hasattr(est, "steps") else est
    print(
        f"   {label:26}  {tree.get_depth():5d}   {search.best_params_[key]:26d}"
        f"   {search.score(c_te, d_te):.4f}"
    )
bayes = np.mean(
    (1 / (1 + np.exp(-(2.5 * np.isin(c_te[:, 0], good) - 1.2 + c_te[:, 1]))) > 0.5)
    == d_te
)
print(f"   the true model's decision rule on the same test rows: {bayes:.4f}")

print("\n4. Feature importances: one weak real signal and two kinds of pure noise")
n = 1000
signal = rng.integers(0, 2, n)  # P(y = 1) is 0.7 when signal = 1 and 0.3 otherwise
yi = (rng.random(n) < np.where(signal == 1, 0.7, 0.3)).astype(int)
xi = np.column_stack([signal, rng.normal(size=n), rng.integers(0, 10, n)])
labels = ["signal, binary", "noise, continuous", "noise, 10 levels"]
i_tr, i_te, j_tr, j_te = train_test_split(xi, yi, test_size=0.3, random_state=0)
for depth in (None, 2):
    tree = DecisionTreeClassifier(max_depth=depth, random_state=0).fit(i_tr, j_tr)
    perm = permutation_importance(tree, i_te, j_te, n_repeats=30, random_state=0)
    print(
        f"   {'fully grown' if depth is None else 'depth 2'} tree:"
        f" {tree.get_n_leaves()} leaves, test accuracy {tree.score(i_te, j_te):.4f}"
    )
    for k, label in enumerate(labels):
        print(
            f"     {label:18}  impurity importance {tree.feature_importances_[k]:.4f},"
            f" permutation importance on test {perm.importances_mean[k]:+.4f}"
            f" +- {perm.importances_std[k]:.4f}"
        )

print("\n5. Reading a small tree (depth 3, fitted on the 398 training tumours)")
small = DecisionTreeClassifier(max_depth=3, random_state=0).fit(x_tr, y_tr)
print(export_text(small, feature_names=list(names), show_weights=True), end="")
print(f"   test accuracy {small.score(x_te, y_te):.4f}")

print("\n6. Trees do not extrapolate: y = 2x + noise, trained on x in [0, 10]")
xr = rng.uniform(0, 10, 500)
yr = 2 * xr + rng.normal(0, 1, 500)
reg = DecisionTreeRegressor(min_samples_leaf=10, random_state=0).fit(xr[:, None], yr)
for v in (5.0, 9.9, 12.0, 20.0, 100.0):
    print(
        f"   x = {v:5.1f}: tree predicts {reg.predict([[v]])[0]:6.2f}, true mean {2 * v:6.1f}"
    )

print("\n7. Instability: 200 bootstrap samples of the training tumours, depth-3 trees")
roots: dict[str, int] = {}
firsts: dict[tuple[str, str, str], int] = {}
acc = []
for b in range(200):
    idx = rng.integers(0, len(x_tr), len(x_tr))
    t = DecisionTreeClassifier(max_depth=3, random_state=0).fit(x_tr[idx], y_tr[idx])
    f0 = names[t.tree_.feature[0]]
    roots[f0] = roots.get(f0, 0) + 1
    split = (f0, names[t.tree_.feature[1]], names[t.tree_.feature[4]])
    firsts[split] = firsts.get(split, 0) + 1
    acc.append(t.score(x_te, y_te))
print(
    "   root split feature: "
    + ", ".join(f"{k} {v}" for k, v in sorted(roots.items(), key=lambda kv: -kv[1]))
)
print(
    f"   different top three splits (root and both children): {len(firsts)} among 200 trees"
)
print(f"   test accuracy: {min(acc):.4f} to {max(acc):.4f}, mean {np.mean(acc):.4f}")
