"""A complete workflow: penalized regression on 65 polynomial features, scored by nested cross-validation.

The outer loop (5 folds x 4 repeats) estimates test error; the inner loop inside each *CV
estimator chooses the penalty using the outer training part only. Scaling sits inside the
pipeline, so no statistic of a test fold ever reaches the model.
"""

import time
import warnings

import numpy as np
from sklearn.datasets import load_diabetes
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import ElasticNetCV, LassoCV, LinearRegression, RidgeCV
from sklearn.model_selection import RepeatedKFold, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

warnings.filterwarnings("ignore", category=ConvergenceWarning)
data = load_diabetes(scaled=False)
X, y = data.data, data.target
names = ["age", "sex", "bmi", "bp", "s1", "s2", "s3", "s4", "s5", "s6"]
poly = PolynomialFeatures(degree=2, include_bias=False)
print(
    f"{X.shape[0]} patients, {X.shape[1]} features -> {poly.fit(X).n_output_features_} "
    "with squares and pairwise products"
)

outer = RepeatedKFold(n_splits=5, n_repeats=4, random_state=0)
inner = 5
models = {
    "least squares, 10 features": make_pipeline(StandardScaler(), LinearRegression()),
    "least squares, 65 features": make_pipeline(
        PolynomialFeatures(2, include_bias=False), StandardScaler(), LinearRegression()
    ),
    "ridge (RidgeCV), 65 features": make_pipeline(
        PolynomialFeatures(2, include_bias=False),
        StandardScaler(),
        RidgeCV(alphas=np.logspace(-2, 4, 61)),
    ),
    "lasso (LassoCV), 65 features": make_pipeline(
        PolynomialFeatures(2, include_bias=False),
        StandardScaler(),
        LassoCV(cv=inner, max_iter=100_000, random_state=0),
    ),
    "elastic net (ElasticNetCV), 65 features": make_pipeline(
        PolynomialFeatures(2, include_bias=False),
        StandardScaler(),
        ElasticNetCV(
            l1_ratio=[0.1, 0.5, 0.9, 0.95, 1.0],
            cv=inner,
            max_iter=100_000,
            random_state=0,
        ),
    ),
}
print(
    f"\nnested CV: 20 outer test folds (5 folds x 4 repeats), penalty chosen by {inner}-fold CV inside each"
)
print(f"  {'model':40s} {'test MSE':>16s} {'test R2':>14s}")
for name, model in models.items():
    t = time.perf_counter()
    cv = cross_validate(model, X, y, cv=outer, scoring=("neg_mean_squared_error", "r2"))
    mse, r2 = -cv["test_neg_mean_squared_error"], cv["test_r2"]
    se = lambda a: a.std(ddof=1) / np.sqrt(len(a))
    print(
        f"  {name:40s} {mse.mean():7.0f} +- {se(mse):4.0f}   {r2.mean():.3f} +- {se(r2):.3f}"
        f"   ({time.perf_counter() - t:.1f} s)"
    )

# Refit the lasso pipeline on all the data to see what it keeps.
final = models["lasso (LassoCV), 65 features"].fit(X, y)
lasso = final[-1]
feat = final[0].get_feature_names_out(names)
kept = np.flatnonzero(lasso.coef_)
print(
    f"\nlasso refit on all {len(y)} patients: lambda = {lasso.alpha_:.3f}, keeps {len(kept)} of {len(feat)}:"
)
order = kept[np.argsort(-np.abs(lasso.coef_[kept]))]
print("  " + ", ".join(f"{feat[j]} {lasso.coef_[j]:+.1f}" for j in order))
enet = models["elastic net (ElasticNetCV), 65 features"].fit(X, y)[-1]
print(
    f"elastic net refit: l1_ratio = {enet.l1_ratio_}, lambda = {enet.alpha_:.3f}, "
    f"{np.count_nonzero(enet.coef_)} nonzero"
)
ridge = models["ridge (RidgeCV), 65 features"].fit(X, y)[-1]
print(
    f"ridge refit: alpha = {ridge.alpha_:.1f} (lambda = {ridge.alpha_ / len(y):.3f} in the chapter's scaling)"
)
