"""Seconds: networks, hidden chains and Gaussian processes as they grow. The same tasks
run in probmodels-rs."""

import time
from collections.abc import Callable
from typing import Any

import numpy as np
from hmmlearn.hmm import GaussianHMM

from bayesnet import load
from gp import GP, evidence
from hmm import NormalHMM, best_path, forward, smooth

type Array = np.ndarray


def clock(f: Callable[..., Any], *args: Any) -> tuple[Any, float]:
    t = time.perf_counter()
    result = f(*args)
    return result, time.perf_counter() - t


if __name__ == "__main__":
    print("Bayesian networks: every variable, given three others")
    for name in ("alarm", "hailfinder", "andes", "pigs"):
        net = load(name)
        rng = np.random.default_rng(1)
        seen = {n: 0 for n in rng.choice(sorted(net.tables), 3, replace=False)}
        rest = [n for n in net.tables if n not in seen]
        _, t = clock(
            lambda net=net, seen=seen, rest=rest: [net.ask(n, seen) for n in rest]
        )
        print(f"time net {name:10s} {len(rest):3d} answers   {t:.3f} s")

    print("\nHidden chains: 100,000 steps here, 1,000,000 steps in hmmlearn")
    rng = np.random.default_rng(0)
    for k in (3, 10):
        move = 0.9 * np.eye(k) + 0.1 / k
        model = NormalHMM(np.full(k, 1 / k), move, np.zeros(k), np.linspace(0.3, 2, k))
        x = rng.normal(size=1_000_000)
        log_b = model.log_b(x[:100_000])
        a, b, c = (
            clock(f, model.start, model.move, log_b)[1]
            for f in (forward, smooth, best_path)
        )
        print(
            f"time hmm.py   {k:2d} states: filter {a:.2f} s, smooth {b:.2f} s, path {c:.2f} s"
        )
        h = GaussianHMM(k)
        h.startprob_, h.transmat_ = model.start, model.move
        h.means_, h.covars_ = model.mean[:, None], model.sd[:, None] ** 2
        a, b, c = (
            clock(f, x[:, None])[1] for f in (h.score, h.predict_proba, h.predict)
        )
        print(
            f"time hmmlearn {k:2d} states: filter {a:.2f} s, smooth {b:.2f} s, path {c:.2f} s"
        )

    print("\nGaussian processes: the Cholesky factor, and the evidence with its slope")
    table = np.loadtxt("for_rust/diamonds.csv", delimiter=",")
    settings = np.array([0.0, np.log(0.01)] + [0.5] * 9)
    for n in (1_000, 2_000, 4_000, 8_000):
        x, y = table[:n, 1:], table[:n, 0]
        _, a = clock(GP, x, y, settings)
        line = f"time gp {n:5d} rows: ready to predict {a:.3f} s"
        if n <= 4_000:
            line += f", evidence and slope {clock(evidence, settings, x, y)[1]:.3f} s"
        print(line, flush=True)
