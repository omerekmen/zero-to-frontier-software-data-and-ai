"""Bias and variance of polynomial regression, measured by simulation.

The truth is f(x) = sin(2 pi x) on [0, 1], with noise of standard deviation 0.3. Each of
2,000 training sets has 25 points drawn uniformly; a polynomial of each degree from 0 to 10
is fitted to every set by least squares. At 200 test points, bias^2 is the squared gap
between the average fit and f, and the variance is the spread of the fits around their
average. The median over training sets shows how much of the average comes from a few sets
whose points leave a gap near an edge. Writes bias_variance.csv for the chart.
"""

import numpy as np
from numpy.polynomial import legendre

rng = np.random.default_rng(1)
SIGMA, N, REPS = 0.3, 25, 2000
DEGREES = range(11)
x_test = np.linspace(0, 1, 200)
f_test = np.sin(2 * np.pi * x_test)


def design(x: np.ndarray, degree: int) -> np.ndarray:
    """Legendre polynomials of 2x - 1: the same fits as powers of x, better conditioned."""
    return legendre.legvander(2 * x - 1, degree)


x_train = rng.uniform(0, 1, size=(REPS, N))
y_train = np.sin(2 * np.pi * x_train) + rng.normal(0, SIGMA, size=(REPS, N))
y_fresh = f_test + rng.normal(0, SIGMA, size=(REPS, x_test.size))

rows = []
print(f"{REPS} training sets of {N} points; noise variance {SIGMA**2:.2f}")
print("degree   bias^2  variance  sum+noise  test MSE  median  train MSE")
for degree in DEGREES:
    fits = np.empty((REPS, x_test.size))
    train_mse = np.empty(REPS)
    test_design = design(x_test, degree)
    for r in range(REPS):
        a = design(x_train[r], degree)
        w = np.linalg.lstsq(a, y_train[r], rcond=None)[0]
        fits[r] = test_design @ w
        train_mse[r] = np.mean((a @ w - y_train[r]) ** 2)
    mean_fit = fits.mean(axis=0)
    bias2 = float(np.mean((mean_fit - f_test) ** 2))
    variance = float(np.mean(fits.var(axis=0)))
    per_set = np.mean((fits - y_fresh) ** 2, axis=1)
    test_mse = float(per_set.mean())
    rows.append((degree, bias2, variance, test_mse, float(train_mse.mean())))
    print(
        f"{degree:6d} {bias2:8.4f} {variance:9.4f} {bias2 + variance + SIGMA**2:10.4f}"
        f" {test_mse:9.4f} {np.median(per_set):7.4f} {train_mse.mean():10.4f}"
    )

best = min(rows, key=lambda r: r[3])
print(
    f"lowest test MSE: degree {best[0]} ({best[3]:.4f}); the noise floor is {SIGMA**2:.4f}"
)

with open("bias_variance.csv", "w") as out:
    out.write("degree,bias2,variance,noise,test_mse,train_mse\n")
    for degree, bias2, variance, test_mse, train_mse_mean in rows:
        out.write(
            f"{degree},{bias2:.5f},{variance:.5f},{SIGMA**2:.5f},{test_mse:.5f},"
            f"{train_mse_mean:.5f}\n"
        )
