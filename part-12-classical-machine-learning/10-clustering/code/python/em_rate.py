"""How fast EM converges: each round multiplies the error by the share of information that is
missing because the groups are not observed (Dempster, Laird and Rubin, 1977)."""

import numpy as np

from data import Array

# parameters of a mixture of two normal distributions on the line:
# (weight of the first, mean 1, mean 2, variance 1, variance 2)


def shares(x: Array, t: Array) -> tuple[Array, Array]:
    """P(component | x) for both components, and the density of x."""
    weight = np.array([t[0], 1 - t[0]])
    joint = (
        weight
        * np.exp(-((x[:, None] - t[1:3]) ** 2) / (2 * t[3:]))
        / np.sqrt(2 * np.pi * t[3:])
    )
    density = joint.sum(axis=1)
    return joint / density[:, None], density


def round_of_em(x: Array, t: Array) -> Array:
    r, _ = shares(x, t)
    n = r.sum(axis=0)
    means = r.T @ x / n
    variances = (r * (x[:, None] - means) ** 2).sum(axis=0) / n
    return np.array([n[0] / len(x), *means, *variances])


def log_likelihood(x: Array, t: Array) -> float:
    return float(np.log(shares(x, t)[1]).sum())


def observed_information(x: Array, t: Array) -> Array:
    """Minus the second derivatives of the log-likelihood, by central differences."""
    h, steps = 1e-3, np.eye(5) * 1e-3
    out = np.empty((5, 5))
    for i, a in enumerate(steps):
        for j, b in enumerate(steps):
            f = [
                log_likelihood(x, t + s * a + q * b)
                for s, q in ((1, 1), (1, -1), (-1, 1), (-1, -1))
            ]
            out[i, j] = -(f[0] - f[1] - f[2] + f[3]) / (4 * h * h)
    return out


def complete_information(x: Array, t: Array) -> Array:
    """What the information would be if we saw which component every point came from."""
    n = shares(x, t)[0].sum(axis=0)
    return np.diag(
        [len(x) / (t[0] * (1 - t[0])), *(n / t[3:]), *(n / (2 * t[3:] ** 2))]
    )


if __name__ == "__main__":
    n = 5000
    print(f"{n:,} points from two normal distributions with variance 1, equal weights")
    print(
        "distance of   missing information   measured: error   rounds until the error"
    )
    print("the means       (largest share)      after / before    of the start / 1,000")
    for distance in (6.0, 4.0, 3.0, 2.5, 2.0):
        rng = np.random.default_rng(0)
        x = rng.normal(size=n) + distance * (rng.random(n) < 0.5)
        start = np.array([0.4, -0.5, distance + 0.5, 1.5, 1.5])
        t = start
        for rounds in range(1, 200_000):
            new = round_of_em(x, t)
            done = np.abs(new - t).max() < 1e-14
            t = new
            if done:
                break
        best = t
        seen = np.linalg.solve(
            complete_information(x, best), observed_information(x, best)
        )
        missing = 1 - np.linalg.eigvals(seen).real.min()
        errors: list[float] = []
        t = start
        while not errors or errors[-1] > 1e-7:
            errors.append(float(np.abs(t - best).max()))
            t = round_of_em(x, t)
        rate = (
            (errors[-1] / errors[-11]) ** 0.1
            if len(errors) > 12
            else errors[-1] / errors[-2]
        )
        needed = next(i for i, e in enumerate(errors) if e < errors[0] / 1000)
        print(f"{distance:7.1f}   {missing:17.4f}   {rate:17.4f}   {needed:18d}")
