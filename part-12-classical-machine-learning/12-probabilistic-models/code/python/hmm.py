"""Hidden Markov models: filtering, smoothing, the most probable path, and fitting with
normal observations (Baum-Welch). Every step works on log_b, the logarithm of
p(value at time t | state k), so any kind of observation will do."""

from dataclasses import dataclass

import numpy as np
from hmmlearn.hmm import GaussianHMM
from sklearn.mixture import GaussianMixture

from data import geyser

type Array = np.ndarray


def forward(start: Array, move: Array, log_b: Array) -> tuple[Array, Array]:
    """p(state t | values up to t), and log p(value t | values before t)."""
    filtered, log_p = np.empty_like(log_b), np.empty(len(log_b))
    expected = start
    for t, row in enumerate(log_b):
        joint = expected * np.exp(row - row.max())  # the largest factor is 1
        filtered[t] = joint / joint.sum()
        log_p[t] = np.log(joint.sum()) + row.max()
        expected = filtered[t] @ move
    return filtered, log_p


def smooth(start: Array, move: Array, log_b: Array) -> tuple[Array, Array, float]:
    """p(state t | all values), the expected number of moves from i to j, and the
    log-likelihood of all values."""
    filtered, log_p = forward(start, move, log_b)
    smoothed, moves = filtered.copy(), np.zeros_like(move)
    for t in range(len(log_b) - 2, -1, -1):
        expected = filtered[t] @ move
        ratio = np.divide(smoothed[t + 1], expected, where=expected > 0, out=0 * start)
        both = filtered[t][:, None] * move * ratio  # p(state t, state t + 1 | all)
        smoothed[t] = both.sum(1)
        moves += both
    return smoothed, moves, log_p.sum()


def best_path(start: Array, move: Array, log_b: Array) -> Array:
    """The single most probable sequence of states (Viterbi)."""
    with np.errstate(divide="ignore"):
        score, log_move = np.log(start) + log_b[0], np.log(move)
    back = np.empty(log_b.shape, int)
    for t in range(1, len(log_b)):
        options = score[:, None] + log_move
        back[t] = options.argmax(0)
        score = options.max(0) + log_b[t]
    path = np.empty(len(log_b), int)
    path[-1] = score.argmax()
    for t in range(len(log_b) - 1, 0, -1):
        path[t - 1] = back[t, path[t]]
    return path


@dataclass
class NormalHMM:
    start: Array
    move: Array
    mean: Array
    sd: Array

    def log_b(self, x: Array) -> Array:
        z = (x[:, None] - self.mean) / self.sd
        return -0.5 * z**2 - np.log(self.sd) - 0.5 * np.log(2 * np.pi)


def fit(x: Array, model: NormalHMM, tol: float = 1e-9) -> tuple[NormalHMM, float]:
    """Expectation-maximization from a given start, until the gain per value is < tol."""
    last = -np.inf
    while True:
        p, moves, total = smooth(model.start, model.move, model.log_b(x))
        if total - last < tol * len(x):
            return model, total
        last, weight = total, p.sum(0)
        mean = x @ p / weight
        sd = np.sqrt(((x[:, None] - mean) ** 2 * p).sum(0) / weight)
        model = NormalHMM(p[0], moves / moves.sum(1, keepdims=True), mean, sd)


if __name__ == "__main__":
    np.set_printoptions(precision=3, suppress=True)
    x = geyser()
    begin = NormalHMM(
        np.array([0.5, 0.5]), np.full((2, 2), 0.5), np.array([2.0, 4.0]), np.ones(2)
    )
    model, total = fit(x, begin)
    print(f"{len(x)} eruptions, two hidden states")
    print(f"  means {model.mean}, spreads {model.sd}")
    print(f"  moves from short {model.move[0]}, from long {model.move[1]}")
    print(f"  log-likelihood {total:.3f}")
    mixture = GaussianMixture(2, random_state=0, tol=1e-9, max_iter=9_999).fit(
        x[:, None]
    )
    print(
        f"  the same without order (mixture): {mixture.score(x[:, None]) * len(x):.3f}"
    )

    theirs = GaussianHMM(2, init_params="", covars_prior=0, n_iter=999, tol=1e-9)
    theirs.startprob_, theirs.transmat_ = begin.start, begin.move
    theirs.means_, theirs.covars_ = begin.mean[:, None], begin.sd[:, None] ** 2
    theirs.fit(x[:, None])
    log_b = model.log_b(x)
    p = smooth(model.start, model.move, log_b)[0]
    path = best_path(model.start, model.move, log_b)
    log_p, theirs_p = theirs.score_samples(x[:, None])
    print("\nLargest difference from hmmlearn")
    print(f"  means {abs(theirs.means_[:, 0] - model.mean).max():.0e}")
    print(f"  moves {abs(theirs.transmat_ - model.move).max():.0e}")
    print(f"  smoothed probabilities {abs(theirs_p - p).max():.0e}")
    print(
        f"  most probable path {(theirs.predict(x[:, None]) != path).sum()} of {len(x)}"
    )
    print(f"  log-likelihood {abs(log_p - total):.0e}")

    filtered, _ = forward(model.start, model.move, log_b)
    print("\nWhat comes next?")
    for name, state in (("short", 0), ("long", 1)):
        after = model.move[state]
        print(
            f"  after a {name} one: {after @ model.mean:.2f} minutes expected, ", end=""
        )
        print(f"short with probability {after[0]:.3f}")
    doubt = np.flatnonzero(p.max(1) < 0.9)
    print(f"  eruptions with a state less certain than 90%: {len(doubt)}")
    for t in doubt[:4]:
        print(f"    {x[t]:.2f} minutes: short {filtered[t, 0]:.3f} now, ", end="")
        print(f"{p[t, 0]:.3f} once the rest is known")

    machine_b = np.log([[0.9, 0.4], [0.1, 0.6], [0.1, 0.6]])
    start, move = np.array([0.75, 0.25]), np.array([[0.9, 0.1], [0.3, 0.7]])
    p, moves, total = smooth(start, move, machine_b)
    print("\nThe machine of the worked example")
    print(f"  worn: {p[:, 1]}, path {best_path(start, move, machine_b)}")
    print(f"  probability of the three days {np.exp(total):.6f}")
