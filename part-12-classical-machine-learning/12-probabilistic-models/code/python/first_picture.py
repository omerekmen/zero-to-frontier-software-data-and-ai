"""The chapter's first picture: curves that are plausible before any measurement, and the
ones that are left after five. Writes first_picture.csv and first_points.csv."""

import csv

import numpy as np

from gp import GP, matern

type Array = np.ndarray

SEEN = np.array([[1.0, 0.9], [2.6, -0.6], [4.0, -0.9], [6.6, 1.1], [8.6, 0.2]])
LENGTH = 1.6


def draws(mean: Array, cov: Array, rng: np.random.Generator) -> Array:
    root = np.linalg.cholesky(cov + 1e-8 * np.eye(len(mean)))
    return mean + rng.normal(size=(6, len(mean))) @ root.T


if __name__ == "__main__":
    grid = np.linspace(0, 10, 101)
    k, _ = matern(np.subtract.outer(grid, grid) ** 2 / LENGTH**2)
    before = draws(np.zeros(101), k, np.random.default_rng(8))
    gp = GP(SEEN[:, :1], SEEN[:, 1], np.log([1.0, 1e-4, LENGTH]))
    mean, sd = gp.predict(grid[:, None])
    near = gp.kernel(grid[:, None])
    left = k - near @ np.linalg.solve(gp.root @ gp.root.T, near.T)
    after = draws(mean, left, np.random.default_rng(3))
    with open("first_picture.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        names = [f"{when}{i}" for when in ("before", "after") for i in range(1, 7)]
        writer.writerow(["x", *names, "mean", "low", "high"])
        for i, x in enumerate(grid):
            band = mean[i], mean[i] - 1.96 * sd[i], mean[i] + 1.96 * sd[i]
            values = (*before[:, i], *after[:, i], *band)
            writer.writerow([f"{x:g}", *(f"{v:.4f}" for v in values)])
    with open("first_points.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerows([("x", "y"), *SEEN.tolist()])
    for place in (4.0, 5.3, 10.0):
        m, s = gp.predict(np.array([[place]]))
        print(
            f"at {place:4g}: {m[0]:.2f}, 95% between {m[0] - 1.96 * s[0]:.2f} ", end=""
        )
        print(f"and {m[0] + 1.96 * s[0]:.2f}; before any measurement -1.96 to 1.96")
