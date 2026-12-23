"""Double descent with random Fourier features and minimum-norm least squares.

Inputs z in R^5 are standard normal; the target is tanh(2 z1) + 0.5 z2 z3 plus noise of
standard deviation 0.1. The model is linear in p random features
phi_j(z) = sqrt(2/p) cos(w_j . z + b_j), w_j ~ N(0, I), b_j ~ U(0, 2 pi), fitted to n = 100
training points by least squares; when p >= n, lstsq returns the minimum-norm solution among
the many that fit the training data exactly. A small ridge penalty is fitted alongside.
20 repetitions with fresh data and features; test error on 2,000 points.
Writes double_descent.csv for the chart and dd_train.csv, dd_test.csv, dd_features.csv and
dd_reference.csv (one repetition) for the Rust crate slt-ext.
"""

import numpy as np

rng = np.random.default_rng(5)
N, N_TEST, DIM, SIGMA, REPS, RIDGE = 100, 2000, 5, 0.1, 20, 1e-3
PS = [5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100, 105, 110, 120, 150, 200, 300, 500]
PS += [1000, 2000, 5000, 10_000]
RUST_PS = [50, 90, 110, 200, 2000]


def target(z: np.ndarray) -> np.ndarray:
    return np.tanh(2 * z[:, 0]) + 0.5 * z[:, 1] * z[:, 2]


def features(z: np.ndarray, w: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.sqrt(2 / w.shape[0]) * np.cos(z @ w.T + b)


def ridge(f: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    """Ridge in whichever form is smaller: p x p (primal) or n x n (dual)."""
    n, p = f.shape
    if p <= n:
        return np.linalg.solve(f.T @ f + lam * np.eye(p), f.T @ y)
    return f.T @ np.linalg.solve(f @ f.T + lam * np.eye(n), y)


results: dict[int, list[tuple[float, float, float, float]]] = {p: [] for p in PS}
for rep in range(REPS):
    z, z_test = rng.normal(size=(N, DIM)), rng.normal(size=(N_TEST, DIM))
    y = target(z) + rng.normal(0, SIGMA, N)
    y_test = target(z_test) + rng.normal(0, SIGMA, N_TEST)
    w_all = rng.normal(size=(max(PS), DIM))
    b_all = rng.uniform(0, 2 * np.pi, max(PS))
    for p in PS:
        f, f_test = (
            features(z, w_all[:p], b_all[:p]),
            features(z_test, w_all[:p], b_all[:p]),
        )
        coef = np.linalg.lstsq(f, y, rcond=None)[0]
        coef_ridge = ridge(f, y, RIDGE)
        results[p].append(
            (
                float(np.mean((f @ coef - y) ** 2)),
                float(np.mean((f_test @ coef - y_test) ** 2)),
                float(np.mean((f_test @ coef_ridge - y_test) ** 2)),
                float(np.linalg.norm(coef)),
            )
        )
    if rep == 0:
        np.savetxt("dd_train.csv", np.column_stack([z, y]), delimiter=",", fmt="%.17g")
        np.savetxt(
            "dd_test.csv", np.column_stack([z_test, y_test]), delimiter=",", fmt="%.17g"
        )
        np.savetxt(
            "dd_features.csv",
            np.column_stack([w_all[: max(RUST_PS)], b_all[: max(RUST_PS)]]),
            delimiter=",",
            fmt="%.17g",
        )
        with open("dd_reference.csv", "w") as ref:
            ref.write("p,train_mse,test_mse\n")
            ref.writelines(
                f"{p},{results[p][0][0]:.12g},{results[p][0][1]:.12g}\n"
                for p in RUST_PS
            )

print(f"n = {N} training points, {REPS} repetitions; medians over repetitions")
print("      p  train MSE  test MSE (min norm)  mean      ridge 1e-3   ||coef||")
rows = []
for p in PS:
    a = np.array(results[p])
    med = np.median(a, axis=0)
    rows.append((p, med[0], med[1], med[2], med[3]))
    print(
        f"  {p:5d}  {med[0]:9.4f}  {med[1]:19.4f}  {a[:, 1].mean():8.3g}"
        f"  {med[2]:11.4f}  {med[3]:9.1f}"
    )

under = min((r for r in rows if r[0] < N), key=lambda r: r[2])
print(f"best below the threshold: p = {under[0]}, test MSE {under[2]:.4f}")
print(f"at the threshold p = n = {N}: test MSE {rows[PS.index(N)][2]:.4f}")
print(f"at p = {PS[-1]}: test MSE {rows[-1][2]:.4f}; noise floor {SIGMA**2:.4f}")

with open("double_descent.csv", "w") as out:
    out.write("p,train_mse,test_mse,test_mse_ridge,coef_norm\n")
    out.writelines(
        f"{p},{tr:.5f},{te:.5f},{ri:.5f},{nm:.3f}\n" for p, tr, te, ri, nm in rows
    )
