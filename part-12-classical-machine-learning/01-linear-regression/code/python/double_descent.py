"""Double descent with minimum-norm least squares on random ReLU features."""
import numpy as np

n_train, n_test, d, noise = 100, 2_000, 10, 0.5
feature_counts = [10, 20, 40, 60, 80, 90, 95, 100, 105, 110, 120, 150, 200, 300, 500, 1000, 2000, 5000, 10000]
seeds = range(30)

risk = {k: [] for k in feature_counts}
for seed in seeds:
    rng = np.random.default_rng(seed)
    beta = rng.normal(size=d) / np.sqrt(d)
    X_tr, X_te = rng.normal(size=(n_train, d)), rng.normal(size=(n_test, d))
    y_tr = X_tr @ beta + noise * rng.normal(size=n_train)
    y_te = X_te @ beta                                    # noiseless test targets
    W = rng.normal(size=(d, max(feature_counts))) / np.sqrt(d)
    for k in feature_counts:
        F_tr = np.maximum(X_tr @ W[:, :k], 0.0)           # random ReLU features
        F_te = np.maximum(X_te @ W[:, :k], 0.0)
        w = np.linalg.pinv(F_tr) @ y_tr                   # minimum-norm least squares
        risk[k].append(np.mean((F_te @ w - y_te) ** 2))

for k in feature_counts:
    print(f"{k:5d} features: median test MSE = {np.median(risk[k]):.3f}")
