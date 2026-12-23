"""Did the chains arrive, and how many independent draws are they worth? The rank-based
R-hat and the effective sample size of Vehtari et al. (2021)."""

import arviz as az
import numpy as np
from scipy.stats import norm, rankdata

type Array = np.ndarray


def split(chains: Array) -> Array:
    """Both halves of every chain as chains of their own."""
    half = chains.shape[1] // 2
    return np.concatenate([chains[:, :half], chains[:, -half:]])


def z_scale(chains: Array) -> Array:
    """The ranks of all draws, turned into the quantiles of a normal distribution."""
    ranks = rankdata(chains).reshape(chains.shape)
    return norm.ppf((ranks - 0.375) / (chains.size + 0.25))


def plain_r_hat(chains: Array) -> float:
    """The spread of all draws together, compared with the spread inside the chains."""
    n = chains.shape[1]
    within = chains.var(1, ddof=1).mean()
    between = chains.mean(1).var(ddof=1)
    return float(np.sqrt((n - 1) / n + between / within))


def r_hat(chains: Array) -> float:
    """The larger one of two values: for the place and for the width of the chains."""
    halves = split(chains)
    folded = abs(halves - np.median(halves))
    return max(plain_r_hat(z_scale(halves)), plain_r_hat(z_scale(folded)))


def plain_ess(chains: Array) -> float:
    """How many independent draws have a mean that is as exact."""
    m, n = chains.shape
    centred = chains - chains.mean(1, keepdims=True)
    power = abs(np.fft.rfft(centred, 2 * n)) ** 2
    covariance = np.fft.irfft(power)[:, :n] / n
    within = covariance[:, 0].mean() * n / (n - 1)
    total = covariance[:, 0].mean() + chains.mean(1).var(ddof=1)
    rho = 1 - (within - covariance.mean(0)) / total
    rho[0] = 1
    pairs = rho[: n - n % 2].reshape(-1, 2).sum(1)
    end = int(np.argmax(np.append(pairs, -1) < 0))
    last = max(rho[2 * end], 0) if end < len(pairs) else 0
    pairs = np.minimum.accumulate(pairs[:end])  # Geyer's rule: positive and falling
    tau = max(2 * pairs.sum() - 1 + last, 1 / np.log10(m * n))
    return m * n / tau


def ess(chains: Array) -> float:
    """For the middle of the distribution ("bulk")."""
    return plain_ess(z_scale(split(chains)))


def tail_ess(chains: Array) -> float:
    """For the 5% and the 95% quantile, whichever is worse."""
    cuts = np.quantile(chains, [0.05, 0.95])
    return min(plain_ess(split((chains <= cut).astype(float))) for cut in cuts)


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    print("4 chains of 1,000 draws")
    print(f"{'':32s} {'R-hat':>7s} {'bulk':>6s} {'tail':>6s}   {'ArviZ':>7s}")
    noise = rng.normal(size=(4, 1_000))
    slow = np.zeros((4, 1_000))
    for t in range(1, 1_000):
        slow[:, t] = 0.95 * slow[:, t - 1] + np.sqrt(1 - 0.95**2) * noise[:, t]
    shifted = noise + np.array([[0], [0], [0], [1]])
    wide = noise * np.array([[1], [1], [1], [3]])
    cases = {
        "independent draws": noise,
        "steps correlated by 0.95": slow,
        "one chain off by 1": shifted,
        "one chain three times as wide": wide,
        "heavy tails (Cauchy)": rng.standard_cauchy((4, 1_000)),
    }
    for name, x in cases.items():
        theirs = az.rhat(x), az.ess(x), az.ess(x, method="tail", prob=0.05)
        ours = r_hat(x), ess(x), tail_ess(x)
        print(f"{name:32s} {ours[0]:7.3f} {ours[1]:6.0f} {ours[2]:6.0f}", end="   ")
        print(
            f"{float(theirs[0]):7.3f} {float(theirs[1]):6.0f} {float(theirs[2]):6.0f}"
        )
