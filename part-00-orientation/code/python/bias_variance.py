"""Underfitting, overfitting and the bias-variance decomposition (file: bias_variance.py).

Fit polynomials of increasing degree to 30 noisy samples of sin(2*pi*x),
repeat 500 times, and measure training error, test error, bias^2 and variance.
"""
import numpy as np

rng = np.random.default_rng(seed=0)
n_train, noise_sd, n_runs = 30, 0.3, 500
x_grid = np.linspace(0, 1, 200)                 # where bias and variance are measured
f_true = lambda x: np.sin(2 * np.pi * x)


def design(x, degree):
    """Polynomial features on x rescaled to [-1, 1] (better conditioned)."""
    return np.vander(2 * x - 1, degree + 1, increasing=True)


print("degree  train MSE  test MSE   bias^2  variance  bias^2+var+noise")
for degree in range(10):
    preds = np.empty((n_runs, x_grid.size))
    train_mse = np.empty(n_runs)
    for r in range(n_runs):
        x = rng.uniform(0, 1, n_train)
        y = f_true(x) + rng.normal(0, noise_sd, n_train)
        w, *_ = np.linalg.lstsq(design(x, degree), y, rcond=None)
        train_mse[r] = np.mean((design(x, degree) @ w - y) ** 2)
        preds[r] = design(x_grid, degree) @ w
    bias2 = np.mean((preds.mean(axis=0) - f_true(x_grid)) ** 2)
    variance = np.mean(preds.var(axis=0))
    # Test MSE on fresh noisy points at the grid inputs, averaged over runs
    y_test = f_true(x_grid) + rng.normal(0, noise_sd, (n_runs, x_grid.size))
    test_mse = np.mean((preds - y_test) ** 2)
    print(f"{degree:6d}  {train_mse.mean():9.3f}  {test_mse:8.3f}  {bias2:7.3f}  "
          f"{variance:8.3f}  {bias2 + variance + noise_sd ** 2:9.3f}")
