"""Why the average of several forecasts is so hard to beat."""

import numpy as np

type Array = np.ndarray


def best_weights(cov: Array) -> Array:
    """Weights with sum 1 and the smallest variance of the error (Bates and Granger, 1969)."""
    w = np.linalg.solve(
        cov, np.broadcast_to(np.ones(cov.shape[-1])[:, None], (*cov.shape[:-1], 1))
    )
    return (w / w.sum(-2, keepdims=True))[..., 0]


if __name__ == "__main__":
    print(
        "Two forecasts with errors of variance 1 and v, correlation r: variance of the average"
    )
    print("and of the best mixture")
    for v in (1.0, 1.5, 2.5):
        for r in (0.0, 0.5, 0.9):
            cov = np.array([[1, r * v**0.5], [r * v**0.5, v]])
            w = best_weights(cov)
            print(
                f"  v = {v}, r = {r}: average {cov.mean():.3f}, best {w @ cov @ w:.3f} "
                f"with weight {w[0]:.2f}"
            )

    rng = np.random.default_rng(0)
    sd = np.array([1.0, 1.05, 1.1, 1.2])
    cov = 0.7 * np.outer(sd, sd) + 0.3 * np.diag(sd**2)
    root = np.linalg.cholesky(cov)
    w = best_weights(cov)
    print("\nFour forecasts, errors 1, 1.05, 1.1 and 1.2, all correlated by 0.7")
    print(f"  best weights {w.round(2)}")
    print(
        f"  variance: the best forecast 1.000, average {cov.mean():.3f}, best weights {w @ cov @ w:.3f}"
    )
    print("  weights learned from n past errors, and picking the best one in the past:")
    for n in (10, 20, 50, 200, 1_000):
        e = rng.normal(size=(20_000, n, 4)) @ root.T
        seen = e.transpose(0, 2, 1) @ e / n
        u = best_weights(seen)
        learned = np.einsum("ij,jk,ik->i", u, cov, u).mean()
        pick = np.diagonal(seen, axis1=1, axis2=2).argmin(1)
        print(
            f"    n = {n:5,d}: weights {learned:.3f}, pick {np.diag(cov)[pick].mean():.3f}"
        )
