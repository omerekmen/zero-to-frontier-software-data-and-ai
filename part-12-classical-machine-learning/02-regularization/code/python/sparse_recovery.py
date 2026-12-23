"""More features than examples: least squares, ridge, lasso and elastic net on simulated data.

Experiment 1: n = 100 training rows, p = 200 features with neighbour correlation 0.5,
10 true nonzero weights. Experiment 2: the signal sits in groups of 5 almost identical
features (correlation 0.95), where lasso and elastic net behave differently.
Experiment 3: every one of the 200 features matters a little (a dense truth).
Each experiment is repeated over 20 seeds; test error is measured on 10,000 fresh rows.
"""

import warnings

import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import ElasticNetCV, LassoCV, LinearRegression, RidgeCV

warnings.filterwarnings("ignore", category=ConvergenceWarning)
N_TRAIN, N_TEST, P, SEEDS = 100, 10_000, 200, 20


def ar1_features(rng: np.random.Generator, n: int, p: int, rho: float) -> np.ndarray:
    """Rows with corr(x_j, x_k) = rho^|j - k|, built as an AR(1) process along the columns."""
    X = np.empty((n, p))
    X[:, 0] = rng.standard_normal(n)
    for j in range(1, p):
        X[:, j] = rho * X[:, j - 1] + np.sqrt(1 - rho**2) * rng.standard_normal(n)
    return X


def grouped_features(
    rng: np.random.Generator, n: int, p: int, size: int, rho: float
) -> np.ndarray:
    """Blocks of `size` features sharing one latent factor, so corr within a block = rho."""
    z = rng.standard_normal((n, p // size))
    return np.sqrt(rho) * np.repeat(z, size, axis=1) + np.sqrt(
        1 - rho
    ) * rng.standard_normal((n, p))


def run(make_X, w_true: np.ndarray, sigma: float, label: str) -> None:
    support = np.flatnonzero(w_true)
    rows: dict[str, list[tuple[float, int, int]]] = {
        k: []
        for k in [
            "predict 0 (no model)",
            "min-norm least squares",
            "ridge (CV)",
            "lasso (CV)",
            "elastic net (CV, alpha = 0.5)",
            "oracle: least squares on the true support",
        ]
    }
    for seed in range(SEEDS):
        rng = np.random.default_rng(seed)
        X, Xt = make_X(rng, N_TRAIN), make_X(rng, N_TEST)
        y = X @ w_true + sigma * rng.standard_normal(N_TRAIN)
        yt = Xt @ w_true + sigma * rng.standard_normal(N_TEST)
        fits = {
            "predict 0 (no model)": np.zeros(P),
            "min-norm least squares": np.linalg.lstsq(X, y, rcond=None)[0],
            "ridge (CV)": RidgeCV(alphas=np.logspace(-3, 4, 50), fit_intercept=False)
            .fit(X, y)
            .coef_,
            "lasso (CV)": LassoCV(cv=5, fit_intercept=False, random_state=0)
            .fit(X, y)
            .coef_,
            "elastic net (CV, alpha = 0.5)": ElasticNetCV(
                l1_ratio=0.5, cv=5, fit_intercept=False, random_state=0
            )
            .fit(X, y)
            .coef_,
        }
        w_or = np.zeros(P)
        w_or[support] = (
            LinearRegression(fit_intercept=False).fit(X[:, support], y).coef_
        )
        fits["oracle: least squares on the true support"] = w_or
        for k, w in fits.items():
            sel = np.flatnonzero(np.abs(w) > 1e-10)
            rows[k].append(
                (
                    np.mean((yt - Xt @ w) ** 2),
                    len(sel),
                    len(np.intersect1d(sel, support)),
                )
            )
    print(f"\n{label}")
    print(f"noise variance {sigma**2:.2f} is the best possible test MSE")
    print(
        f"  {'method':42s} {'test MSE: median (range)':>26s} {'selected':>9s} {'true found':>11s}"
    )
    for k, v in rows.items():
        a = np.array(v)
        print(
            f"  {k:42s} {np.median(a[:, 0]):9.2f} ({a[:, 0].min():6.2f}-{a[:, 0].max():6.2f}) "
            f"{np.median(a[:, 1]):9.0f} {np.median(a[:, 2]):8.0f}/{len(support)}"
        )


# Experiment 1: 10 true features spread out, alternating signs.
w1 = np.zeros(P)
w1[np.arange(0, P, 20)] = [1.0, -1.0] * 5
run(
    lambda rng, n: ar1_features(rng, n, P, 0.5),
    w1,
    1.0,
    "Experiment 1: n = 100, p = 200, 10 true features, neighbour correlation 0.5",
)

# Experiment 2: the signal lives in 2 groups of 5 nearly identical features.
w2 = np.zeros(P)
w2[0:5], w2[5:10] = 0.5, -0.5
run(
    lambda rng, n: grouped_features(rng, n, P, 5, 0.95),
    w2,
    1.0,
    "Experiment 2: n = 100, p = 200, signal spread over 2 groups of 5 features with correlation 0.95",
)

# Experiment 3: a dense truth, every feature has a small effect.
w3 = 0.2 * np.where(np.random.default_rng(99).random(P) < 0.5, -1.0, 1.0)
run(
    lambda rng, n: rng.standard_normal((n, P)),
    w3,
    1.0,
    "Experiment 3: n = 100, p = 200, all 200 features matter (|w| = 0.2), independent features",
)
