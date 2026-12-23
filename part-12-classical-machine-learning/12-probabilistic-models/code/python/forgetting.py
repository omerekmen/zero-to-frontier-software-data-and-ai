"""What a hidden Markov model forgets: the state it started in, how long it has been in a
state, and the start of its own fit."""

import logging

import numpy as np
from hmmlearn.hmm import GaussianHMM
from scipy.stats import chisquare

from data import geyser, returns
from hidden_states import fit as fit_returns
from hmm import NormalHMM, best_path, forward
from hmm import fit as fit_normal

type Array = np.ndarray


def distance(p: Array, q: Array) -> float:
    """Total variation: the largest disagreement about any event."""
    return float(abs(p - q).sum(-1).mean() / 2)


if __name__ == "__main__":
    logging.disable()
    x = returns()
    model, _ = fit_returns(x[:1_500], 3)
    log_b = model.log_b(x)
    print("Two filters start on the same day, one sure of calm, one sure of nervous")
    sure = np.eye(3)
    lags = (1, 5, 10, 20, 40, 60, 100)
    pairs = []
    for day in range(0, len(x) - 100, 10):
        part = log_b[day : day + 100]
        pairs.append([forward(sure[s], model.move, part)[0] for s in (0, 2)])
    runs = np.array(pairs)
    print("  days later                  ", *(f"{lag:6d}" for lag in lags))
    gap = [distance(runs[:, 0, lag - 1], runs[:, 1, lag - 1]) for lag in lags]
    print("  mean disagreement           ", *(f"{g:6.3f}" for g in gap))
    blind = [
        distance(*(sure[[0, 2]] @ np.linalg.matrix_power(model.move, lag))[:, None])
        for lag in lags
    ]
    print("  without seeing any returns  ", *(f"{b:6.3f}" for b in blind))
    second = np.sort(abs(np.linalg.eigvals(model.move)))[-2]
    print(f"  second eigenvalue of the moves {second:.3f}: halves in ", end="")
    print(f"{np.log(0.5) / np.log(second):.0f} days")

    minutes = geyser()
    begin = NormalHMM(
        np.array([0.5, 0.5]), np.full((2, 2), 0.5), np.array([2.0, 4.0]), np.ones(2)
    )
    g, _ = fit_normal(minutes, begin)
    path = best_path(g.start, g.move, g.log_b(minutes))
    runs_of_long = [len(r) for r in "".join(map(str, path)).split("0") if r]
    stay = g.move[1, 1]
    print("\nLong eruptions of the geyser in a row: counted, and expected by the model")
    for length in (1, 2, 3, 4, 5):
        seen = sum(r == length for r in runs_of_long)
        expected = len(runs_of_long) * stay ** (length - 1) * (1 - stay)
        print(f"  {length}: {seen:3d} {expected:6.1f}")
    more = sum(r > 5 for r in runs_of_long)
    print(f"  more: {more} {len(runs_of_long) * stay**5:.1f}")
    counted = [sum(r == d for r in runs_of_long) for d in range(1, 6)] + [more]
    shares = np.append(stay ** np.arange(5) * (1 - stay), stay**5)
    p = chisquare(counted, len(runs_of_long) * shares, ddof=1).pvalue
    print(f"  chi-squared test of the model's rule: p = {p:.4f}")

    print("\nFifty random starts of the fit to the returns")
    for k in (2, 3, 4, 5):
        totals = []
        for seed in range(50):
            rng = np.random.default_rng([k, seed])
            h = GaussianHMM(
                k, n_iter=2_000, tol=1e-4, init_params="", covars_prior=1e-4
            )
            h.startprob_ = np.full(k, 1 / k)
            h.transmat_ = rng.dirichlet(np.ones(k), k)
            h.means_ = rng.choice(x, (k, 1), False)
            h.covars_ = np.full((k, 1), x.var())
            totals.append(h.fit(x[:, None]).score(x[:, None]))
        best, order = max(totals), np.sort(totals)
        print(
            f"  {k} states: {np.mean(best - order < 1):.0%} within 1 of the best "
            f"log-likelihood {best:,.1f}, median {np.median(order):,.1f}"
        )
