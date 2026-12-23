"""The five parts of the ML recipe, made explicit (file: recipe.py)."""
import numpy as np

# 1) DATA: a synthetic two-class problem, split into train / validation / test
rng = np.random.default_rng(seed=0)
n = 600
X = rng.normal(size=(n, 2))
true_w, true_b = np.array([2.0, -1.0]), 0.5
p_true = 1 / (1 + np.exp(-(X @ true_w + true_b)))
y = (rng.random(n) < p_true).astype(float)
idx = rng.permutation(n)
train, val, test = idx[:400], idx[400:500], idx[500:]


# 2) MODEL: a family of functions, indexed by parameters (w, b)
def predict_proba(params, X):
    w, b = params
    return 1 / (1 + np.exp(-(X @ w + b)))


# 3) LOSS: how wrong the model is (cross-entropy), plus an L2 penalty on w
def loss(params, X, y, lam):
    p = np.clip(predict_proba(params, X), 1e-12, 1 - 1e-12)
    w, _ = params
    return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)) + lam * np.sum(w ** 2)


def gradient(params, X, y, lam):
    w, _ = params
    err = predict_proba(params, X) - y
    return X.T @ err / len(y) + 2 * lam * w, err.mean()


# 4) OPTIMIZER: plain gradient descent
def fit(X, y, lam, lr=0.5, steps=2000):
    params = (np.zeros(X.shape[1]), 0.0)
    for _ in range(steps):
        gw, gb = gradient(params, X, y, lam)
        params = (params[0] - lr * gw, params[1] - lr * gb)
    return params


# 5) EVALUATION: accuracy on data the model never trained on
def accuracy(params, X, y):
    return np.mean((predict_proba(params, X) >= 0.5) == y)


# Choose the penalty strength on the validation set, then use the test set once
results = {lam: fit(X[train], y[train], lam) for lam in [0.0, 0.01, 0.1, 1.0]}
for lam, params in results.items():
    print(f"lambda={lam:<5} train loss={loss(params, X[train], y[train], lam):.3f}  "
          f"val acc={accuracy(params, X[val], y[val]):.3f}")
best = max(results, key=lambda lam: accuracy(results[lam], X[val], y[val]))
w, b = results[best]
print(f"chosen lambda={best}: w={np.round(w, 2)}, b={b:.2f}, "
      f"test acc={accuracy(results[best], X[test], y[test]):.3f}")
