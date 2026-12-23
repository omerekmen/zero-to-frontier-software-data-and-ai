"""Variational inference: among all normal distributions, find the one that is closest to
the posterior, by maximizing a lower bound of the evidence. The random numbers are drawn
once and kept (Giordano, Ingram and Broderick, 2024), so an ordinary optimizer will do."""

from dataclasses import dataclass

import numpy as np
from arviz_stats.base import array_stats
from scipy.integrate import quad
from scipy.optimize import minimize
from scipy.stats import norm

from data import EFFECT, ERROR, schools
from mcmc import Target, eight_schools

type Array = np.ndarray


@dataclass
class Normal:
    """x = mean + root z, with standard normal z."""

    mean: Array
    root: Array  # lower triangular; diagonal for the mean-field form
    bound: float

    def draw(self, n: int, rng: np.random.Generator) -> tuple[Array, Array]:
        """Draws and their log densities."""
        z = rng.normal(size=(n, len(self.mean)))
        log_q = norm.logpdf(z).sum(1) - np.log(np.diag(self.root)).sum()
        return self.mean + z @ self.root.T, log_q


def standard_draws(draws: int, size: int, seed: int) -> Array:
    """Normal draws, shifted and stretched to mean 0 and covariance I exactly."""
    z = np.random.default_rng(seed).normal(size=(draws, size))
    z -= z.mean(0)
    return np.linalg.solve(np.linalg.cholesky(z.T @ z / draws), z.T).T


def fit(
    target: Target, size: int, full: bool, draws: int = 1_000, seed: int = 0
) -> Normal:
    """The normal distribution q with the largest bound E_q[log p(x, data) - log q(x)]."""
    z = standard_draws(draws, size, seed)
    rows, columns = np.tril_indices(size, -1) if full else (np.array([], int),) * 2

    def unpack(v: Array) -> tuple[Array, Array]:
        root = np.diag(np.exp(v[size : 2 * size]))
        root[rows, columns] = v[2 * size :]
        return v[:size], root

    def loss(v: Array) -> tuple[float, Array]:
        mean, root = unpack(v)
        heights, slopes = zip(*map(target, mean + z @ root.T), strict=True)
        slope = np.array(slopes)
        by_root = slope.T @ z / draws
        gradient = [slope.mean(0), np.diag(by_root * root) + 1, by_root[rows, columns]]
        entropy = v[size : 2 * size].sum() + 0.5 * size * (1 + np.log(2 * np.pi))
        return -np.mean(heights) - entropy, -np.concatenate(gradient)

    begin = np.zeros(2 * size + len(rows))
    found = minimize(
        loss, begin, jac=True, method="L-BFGS-B", options={"maxiter": 9_999}
    )
    return Normal(*unpack(found.x), -found.fun)


def slanted(x: Array) -> tuple[float, Array]:
    """Two standard normal variables with correlation 0.9."""
    precision = np.array([[1, -0.9], [-0.9, 1]]) / (1 - 0.9**2)
    pull = precision @ x
    return -0.5 * float(x @ pull) - np.log(2 * np.pi * np.sqrt(1 - 0.9**2)), -pull


def school_evidence() -> float:
    """log p(data) of the eight schools: the mean integrated by hand, tau by quadrature."""

    def height(tau: float) -> float:
        cov = np.diag(ERROR**2 + tau**2) + 25
        fit = EFFECT @ np.linalg.solve(cov, EFFECT)
        volume = np.linalg.slogdet(2 * np.pi * cov)[1]
        prior = 2 / (np.pi * 5 * (1 + (tau / 5) ** 2))
        return float(np.exp(-0.5 * (fit + volume)) * prior)

    return float(np.log(quad(height, 0, np.inf)[0]))


if __name__ == "__main__":
    np.set_printoptions(precision=3, suppress=True)
    print("Two variables with correlation 0.9, both with spread 1")
    for name, full in (("independent", False), ("full", True)):
        q = fit(slanted, 2, full)
        spread = np.sqrt(np.diag(q.root @ q.root.T))
        print(f"  {name:12s} spreads {spread}, bound {q.bound:.3f} (evidence 0)")

    names = [f"z{i}" for i in range(1, 9)] + ["mean", "log spread"]
    reference = schools()
    mu, tau = reference[:, 8:9], reference[:, 9:]
    truth = np.hstack([(reference[:, :8] - mu) / tau, mu, np.log(tau)])
    constant = -9 * 0.5 * np.log(2 * np.pi) - np.log(5) + np.log(2 / (np.pi * 5))
    constant += np.sum(norm.logpdf(0, 0, ERROR))
    exact = school_evidence()
    print(f"\nEight schools: log evidence {exact:.3f}")
    for name, full in (("independent", False), ("full", True)):
        q = fit(eight_schools, 10, full)
        x, log_q = q.draw(20_000, np.random.default_rng(1))
        log_ratio = np.array([eight_schools(row)[0] for row in x]) + constant - log_q
        smooth, k = array_stats.psislw(-log_ratio)  # wants the minus sign
        weights = np.exp(smooth - smooth.max())
        weights /= weights.sum()
        estimate = np.log(np.mean(np.exp(log_ratio)))
        print(f"  {name}: bound {log_ratio.mean():.3f}, ", end="")
        print(f"evidence by weighting {estimate:.3f}, k-hat {float(k):.2f}")
        for j in (0, 8, 9):
            mean = weights @ x[:, j]
            sd = np.sqrt(weights @ (x[:, j] - mean) ** 2)
            print(
                f"    {names[j]:11s}mean {x[:, j].mean():6.2f}, after weighting "
                f"{mean:6.2f}, reference {truth[:, j].mean():6.2f};  spread "
                f"{x[:, j].std():.2f}, {sd:.2f}, {truth[:, j].std():.2f}"
            )
