"""How the cost of an independent draw grows with the number of dimensions: random walk,
Langevin and Hamiltonian steps on independent standard normal variables, tuned as theory
says. Writes dimensions.csv."""

import csv

import numpy as np

from diagnostics import plain_ess, split
from mcmc import NUTS

type Array = np.ndarray


def walk(x: Array, rng: np.random.Generator) -> tuple[Array, Array, int]:
    """Metropolis with the step 2.38 / sqrt(d)."""
    proposal = x + 2.38 / np.sqrt(x.shape[1]) * rng.normal(size=x.shape)
    gain = ((x**2).sum(1) - (proposal**2).sum(1)) / 2
    return proposal, gain, 1


def langevin(x: Array, rng: np.random.Generator) -> tuple[Array, Array, int]:
    """One step along the gradient plus noise (MALA), step 1.65 / d^(1/6)."""
    e = min(1.65 / x.shape[1] ** (1 / 6), 1.4)
    p = rng.normal(size=x.shape)
    half = p - e / 2 * x
    proposal = x + e * half
    q = half - e / 2 * proposal
    return proposal, ((x**2 + p**2) - (proposal**2 + q**2)).sum(1) / 2, 1


def hamiltonian(x: Array, rng: np.random.Generator) -> tuple[Array, Array, int]:
    """A quarter of a full swing in leapfrog steps of 1.9 / d^(1/4)."""
    steps = int(np.ceil(np.pi / 2 / min(1.9 / x.shape[1] ** 0.25, 1.4)))
    e = np.pi / 2 / steps
    p, start = rng.normal(size=x.shape), x
    energy = (x**2 + p**2).sum(1) / 2
    for _ in range(steps):
        p = p - e / 2 * x
        x = x + e * p
        p = p - e / 2 * x
    return x if steps else start, energy - (x**2 + p**2).sum(1) / 2, steps


def cost(move, d: int, draws: int, rng: np.random.Generator) -> tuple[float, float]:
    """Evaluations of the density or its gradient per independent draw of a coordinate,
    and the share of accepted moves; four chains that start in equilibrium."""
    x, accepted, work = rng.normal(size=(4, d)), 0.0, 0
    watched = min(d, 8)
    kept = np.empty((draws, 4, watched))
    for i in range(draws):
        proposal, gain, steps = move(x, rng)
        take = np.log(rng.random(4)) < gain
        x = np.where(take[:, None], proposal, x)
        kept[i], accepted, work = x[:, :watched], accepted + take.mean(), work + steps
    worth = np.mean([plain_ess(kept[:, :, j].T) for j in range(watched)])
    return 4 * work / worth, accepted / draws


if __name__ == "__main__":
    rows = []
    methods = (
        ("random walk", walk),
        ("Langevin", langevin),
        ("Hamiltonian", hamiltonian),
    )
    print("Evaluations per independent draw (share accepted)")
    print("dimensions   random walk       Langevin          Hamiltonian")
    for d in (1, 3, 10, 30, 100, 300, 1_000):
        line = f"{d:10,d}"
        for name, move in methods:
            draws = 20_000 if name != "random walk" else max(20_000, 300 * d)
            value, rate = cost(move, d, draws, np.random.default_rng([d, len(name)]))
            rows.append((name, d, value))
            line += f"   {value:8,.1f} ({rate:.0%})"
        print(line, flush=True)
    print("Growth from 100 to 1,000 dimensions as a power of the dimension")
    table = {(name, d): value for name, d, value in rows}
    for name, theory in zip((m[0] for m in methods), ("1", "1/3", "1/4"), strict=True):
        slope = np.log10(table[name, 1_000] / table[name, 100])
        print(f"  {name:12s} {slope:.2f}   (theory {theory})")

    print("\nNUTS from mcmc.py, which finds its own settings")
    for d in (1, 10, 100, 1_000):
        sampler = NUTS(lambda x: (-0.5 * float(x @ x), -x), d, np.random.default_rng(d))
        kept, _ = sampler.sample(np.zeros(d), 2_000)
        worth = np.mean([plain_ess(split(kept[None, :, j])) for j in range(min(d, 8))])
        print(f"{d:10,d}   {sampler.gradients / worth:8.1f}")
        rows.append(("NUTS", d, sampler.gradients / worth))
    with open("dimensions.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["method", "dimensions", "evaluations"])
        writer.writerows((name, d, f"{value:.3f}") for name, d, value in rows)
