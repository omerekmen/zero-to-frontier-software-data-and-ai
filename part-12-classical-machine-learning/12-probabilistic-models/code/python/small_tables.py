"""Gaussian processes on small tables: the strength of concrete from 50 to 800 samples,
against other models; one logarithm; and settings that are uncertain themselves."""

import warnings

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp
from scipy.stats import norm
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import RidgeCV
from xgboost import XGBRegressor

from data import concrete
from gp import GP, evidence, fit
from mcmc import NUTS

type Array = np.ndarray

CENTRE = np.array([0.0, -2.5] + [1.0] * 8)  # what we expect of the log settings
WIDTH = np.array([1.0, 1.5] + [1.0] * 8)


def split(
    x: Array, y: Array, n: int, seed: int
) -> tuple[Array, Array, Array, Array, float]:
    """n random rows to learn from and the rest, standardized by the first."""
    order = np.random.default_rng(seed).permutation(len(y))
    a, b = order[:n], order[n:]
    centre, spread, level, unit = x[a].mean(0), x[a].std(0), y[a].mean(), y[a].std()
    spread[spread == 0] = 1
    new = (x - centre) / spread, (y - level) / unit
    return new[0][a], new[1][a], new[0][b], new[1][b], float(unit)


def averaged(x: Array, y: Array, seed: int) -> tuple[GP, list[GP]]:
    """The settings with the highest posterior density, and draws from their posterior."""

    def target(v: Array) -> tuple[float, Array]:
        if abs(v).max() > 9:
            return -np.inf, 0 * v
        value, slope = evidence(v, x, y)
        gap = (v - CENTRE) / WIDTH
        return value - 0.5 * gap @ gap, slope - gap / WIDTH

    def loss(v: Array) -> tuple[float, Array]:
        value, slope = target(v)
        return -value, -slope

    best = minimize(loss, CENTRE, jac=True).x
    sampler = NUTS(target, len(best), np.random.default_rng(seed))
    draws, _ = sampler.sample(best, 300, (50, 25, 50, 100, 50))
    return GP(x, y, best), [GP(x, y, v) for v in draws[::3]]


def judge(truth: Array, mean: Array, sd: Array) -> tuple[float, float]:
    """The share inside the 95% interval, and the mean log density, of an equal mixture of
    normal forecasts (one row each)."""
    below = np.mean(norm.cdf(truth, mean, sd), axis=0)
    density = logsumexp(norm.logpdf(truth, mean, sd), axis=0) - np.log(len(mean))
    return ((below > 0.025) & (below < 0.975)).mean(), density.mean()


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    raw, strength, names = concrete()
    logged = raw.copy()
    logged[:, names.index("age")] = np.log(raw[:, names.index("age")])
    print(
        "Root mean squared error in MPa on all other samples, means of 10 random splits"
    )
    print("samples   ridge  forest  boosting    GP  GP, log of the age")
    for n in (50, 100, 200, 400, 800):
        errors = []
        for seed in range(10):
            x, y, new, truth, unit = split(raw, strength, n, seed)
            x2, _, new2 = split(logged, strength, n, seed)[:3]
            guesses = [
                model.fit(x, y).predict(new)
                for model in (
                    RidgeCV(np.logspace(-3, 3, 20)),
                    RandomForestRegressor(300, random_state=0, n_jobs=2),
                    XGBRegressor(
                        n_estimators=500, learning_rate=0.05, max_depth=4, subsample=0.8
                    ),
                )
            ]
            guesses += [fit(x, y).predict(new)[0], fit(x2, y).predict(new2)[0]]
            errors.append([unit * np.sqrt(((g - truth) ** 2).mean()) for g in guesses])
        a, b, c, d, e = np.mean(errors, 0)
        print(f"{n:7d} {a:7.2f} {b:7.2f} {c:9.2f} {d:5.2f} {e:19.2f}", flush=True)

    print(
        "\nShare of the truth inside the 95% interval, and mean log density per sample"
    )
    print(
        "samples   largest evidence   prior, best settings   prior, averaged settings"
    )
    for n in (50, 100):
        results = []
        for seed in range(10):
            x, y, new, truth, unit = split(logged, strength, n, seed)
            best, draws = averaged(x, y, seed)
            row = []
            for models in ([fit(x, y)], [best], draws):
                parts = [model.predict(new) for model in models]
                mean, sd = (np.array(part) for part in zip(*parts, strict=True))
                inside, density = judge(truth, mean, sd)
                row += [inside, density - np.log(unit)]
            results.append(row)
        r = np.mean(results, 0)
        print(
            f"{n:7d}   {r[0]:6.1%} {r[1]:8.2f}   {r[2]:9.1%} {r[3]:9.2f}   "
            f"{r[4]:11.1%} {r[5]:9.2f}",
            flush=True,
        )
