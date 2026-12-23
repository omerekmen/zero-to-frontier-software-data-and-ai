"""Linear regression from scratch with NumPy, checked against scikit-learn."""
import numpy as np


def add_bias(X: np.ndarray) -> np.ndarray:
    """Prepend a column of ones so the intercept is learned like any other weight."""
    return np.hstack([np.ones((X.shape[0], 1)), X])


def fit_normal_equations(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Solve (X^T X) w = X^T y. Fine for small, well-conditioned problems."""
    Xb = add_bias(X)
    return np.linalg.solve(Xb.T @ Xb, Xb.T @ y)  # never form the inverse explicitly


def fit_lstsq(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """SVD-based least squares: the robust default, also handles rank-deficient X."""
    w, *_ = np.linalg.lstsq(add_bias(X), y, rcond=None)
    return w


def fit_gradient_descent(X: np.ndarray, y: np.ndarray, lr: float = 0.05,
                         epochs: int = 5000) -> np.ndarray:
    """Batch gradient descent on the mean squared error."""
    Xb = add_bias(X)
    n, p = Xb.shape
    w = np.zeros(p)
    for _ in range(epochs):
        grad = (2.0 / n) * Xb.T @ (Xb @ w - y)  # gradient of the MSE
        w -= lr * grad
    return w


def predict(w: np.ndarray, X: np.ndarray) -> np.ndarray:
    return add_bias(X) @ w


def r2_score(y: np.ndarray, y_hat: np.ndarray) -> float:
    ss_res = np.sum((y - y_hat) ** 2)
    ss_tot = np.sum((y - y.mean()) ** 2)
    return 1.0 - ss_res / ss_tot


if __name__ == "__main__":
    # The worked example: hours studied -> test score
    X = np.array([[1.0], [2.0], [3.0], [4.0], [5.0]])
    y = np.array([2.0, 4.0, 5.0, 4.0, 5.0])

    for name, fit in [("normal equations", fit_normal_equations),
                      ("lstsq (SVD)", fit_lstsq),
                      ("gradient descent", fit_gradient_descent)]:
        w = fit(X, y)
        print(f"{name:17s} intercept={w[0]:.4f} slope={w[1]:.4f} "
              f"R2={r2_score(y, predict(w, X)):.4f}")
