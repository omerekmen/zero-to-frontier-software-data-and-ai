"""Markov chain Monte Carlo from scratch: a random walk (Metropolis), and Hamiltonian
Monte Carlo that chooses its own path lengths and step sizes (NUTS)."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from data import EFFECT, ERROR, schools
from diagnostics import ess, r_hat

type Array = np.ndarray
type Target = Callable[[Array], tuple[float, Array]]  # log density + constant, gradient


def metropolis(
    target: Target, x: Array, step: float, draws: int, rng: np.random.Generator
) -> tuple[Array, float]:
    """A random walk that takes every step uphill and some of the steps downhill."""
    kept, accepted = np.empty((draws, len(x))), 0
    height = target(x)[0]
    for i in range(draws):
        proposal = x + step * rng.normal(size=len(x))
        new = target(proposal)[0]
        if np.log(rng.random()) < new - height:
            x, height, accepted = proposal, new, accepted + 1
        kept[i] = x
    return kept, accepted / draws


@dataclass
class Point:
    """A place on the path, with its momentum p and the gradient g."""

    x: Array
    p: Array
    g: Array
    height: float  # log density


@dataclass
class Path:
    """A stretch of a path, and one of its points, drawn with the right probability."""

    left: Point
    right: Point
    chosen: Point
    log_weight: float
    momentum: Array  # summed over all points
    goes_on: bool
    accept: float  # summed acceptance probabilities
    steps: int


class NUTS:
    """The No-U-Turn Sampler (Hoffman and Gelman, 2014; Betancourt, 2017)."""

    def __init__(self, target: Target, size: int, rng: np.random.Generator):
        self.target, self.rng = target, rng
        self.scale2 = np.ones(size)  # one squared length scale per direction
        self.step = 1.0
        self.gradients = 0
        self.diverged = False

    def move(self, a: Point, step: float) -> Point:
        """One leapfrog step: half a push, a slide, half a push."""
        p = a.p + 0.5 * step * a.g
        x = a.x + step * self.scale2 * p
        height, g = self.target(x)
        self.gradients += 1
        return Point(x, p + 0.5 * step * g, g, height)

    def energy(self, a: Point) -> float:
        return 0.5 * (self.scale2 * a.p**2).sum() - a.height

    def ahead(self, momentum: Array, *ends: Point) -> bool:
        """False as soon as the path turns back at one of its ends."""
        return all((self.scale2 * end.p) @ momentum > 0 for end in ends)

    def join(self, a: Path, b: Path, forward: bool, favour_new: bool) -> Path:
        """Stretch a followed by the newer stretch b, on the right or on the left."""
        total = np.logaddexp(a.log_weight, b.log_weight)
        reference = a.log_weight if favour_new else total
        take = np.log(self.rng.random()) < b.log_weight - reference
        first, second = (a, b) if forward else (b, a)
        momentum = a.momentum + b.momentum
        straight = (
            self.ahead(momentum, first.left, second.right)
            and self.ahead(first.momentum + second.left.p, first.left, second.left)
            and self.ahead(second.momentum + first.right.p, first.right, second.right)
        )
        return Path(
            first.left,
            second.right,
            b.chosen if take else a.chosen,
            total,
            momentum,
            a.goes_on and b.goes_on and straight,
            a.accept + b.accept,
            a.steps + b.steps,
        )

    def grow(self, end: Point, depth: int, forward: bool, start_energy: float) -> Path:
        """2^depth new points in one direction."""
        if depth == 0:
            new = self.move(end, self.step if forward else -self.step)
            loss = self.energy(new) - start_energy
            loss = loss if np.isfinite(loss) else np.inf
            self.diverged = self.diverged or loss > 1000
            accept = min(1.0, np.exp(-loss))
            return Path(new, new, new, -loss, new.p, loss <= 1000, accept, 1)
        a = self.grow(end, depth - 1, forward, start_energy)
        if not a.goes_on:
            return a
        end = a.right if forward else a.left
        b = self.grow(end, depth - 1, forward, start_energy)
        return self.join(a, b, forward, favour_new=False)

    def draw(self, x: Array, deepest: int = 10) -> tuple[Array, float]:
        """The next draw, and the mean acceptance probability on the way."""
        height, g = self.target(x)
        p = self.rng.normal(size=len(x)) / np.sqrt(self.scale2)
        start = Point(x, p, g, height)
        path = Path(start, start, start, 0.0, p, True, 0.0, 0)
        self.diverged, energy = False, self.energy(start)
        for depth in range(deepest):
            forward = bool(self.rng.random() < 0.5)
            end = path.right if forward else path.left
            new = self.grow(end, depth, forward, energy)
            if not new.goes_on:
                path.accept += new.accept
                path.steps += new.steps
                break
            path = self.join(path, new, forward, favour_new=True)
            if not path.goes_on:
                break
        return path.chosen.x, path.accept / path.steps

    def first_step(self, x: Array) -> None:
        """Doubles or halves the step until about every second one is accepted."""
        height, g = self.target(x)
        start = Point(x, self.rng.normal(size=len(x)) / np.sqrt(self.scale2), g, height)

        def loss() -> float:
            lost = self.energy(self.move(start, self.step)) - self.energy(start)
            return lost if np.isfinite(lost) else np.inf

        factor = 2.0 if loss() < np.log(2) else 0.5
        while (loss() < np.log(2)) == (factor == 2.0):
            self.step *= factor

    def warm_up(self, x: Array, rounds: tuple[int, ...], wanted: float) -> Array:
        """Looks for the step size with the wanted acceptance in every round, and for the
        length scale of every direction in all rounds but the first and the last."""
        for number, length in enumerate(rounds):
            self.first_step(x)
            centre, error, log_mean = np.log(10 * self.step), 0.0, 0.0
            seen = np.empty((length, len(x)))
            for i in range(length):
                x, accept = self.draw(x)
                seen[i] = x
                # dual averaging (Nesterov, 2009) steers the step size
                error += (wanted - accept - error) / (i + 11)
                log_step = centre - np.sqrt(i + 1) / 0.05 * error
                log_mean += (i + 1) ** -0.75 * (log_step - log_mean)
                self.step = np.exp(log_step)
            self.step = np.exp(log_mean)
            if 0 < number < len(rounds) - 1:
                self.scale2 = (length * seen.var(0) + 5e-3) / (length + 5)
        return x

    def sample(
        self,
        x: Array,
        draws: int = 1_000,
        rounds: tuple[int, ...] = (75, 25, 50, 100, 200, 500, 50),
        wanted: float = 0.8,
    ) -> tuple[Array, Array]:
        """The draws after the warm-up, and whether the path of each one broke off."""
        kept, broken = np.empty((draws, len(x))), np.empty(draws, bool)
        with np.errstate(over="ignore", invalid="ignore"):  # first steps can be wild
            x = self.warm_up(x, rounds, wanted)
            self.gradients = 0
            for i in range(draws):
                x, _ = self.draw(x)
                kept[i], broken[i] = x, self.diverged
        return kept, broken


def eight_schools(x: Array) -> tuple[float, Array]:
    """The log density of x = (z_1, ..., z_8, mu, log tau) in the model of Rubin (1981):
    effect_j = mu + tau z_j. Priors: z ~ N(0, 1), mu ~ N(0, 5^2), tau ~ half-Cauchy(5)."""
    z, mu, tau = x[:8], x[8], np.exp(x[9])
    pull = (EFFECT - mu - tau * z) / ERROR**2
    height = -0.5 * ((EFFECT - mu - tau * z) @ pull + z @ z + mu**2 / 25)
    ratio = (tau / 5) ** 2
    d_tau = tau * (z @ pull) + 1 - 2 * ratio / (1 + ratio)
    gradient = np.concatenate([tau * pull - z, [pull.sum() - mu / 25, d_tau]])
    return height - np.log1p(ratio) + x[9], gradient


if __name__ == "__main__":
    reference = schools()
    names = [f"school {i}" for i in range(1, 9)] + ["mean", "spread"]

    def report(chains: Array) -> tuple[Array, float, float]:
        z, mu, tau = chains[..., :8], chains[..., 8:9], np.exp(chains[..., 9:])
        values = np.concatenate([mu + tau * z, mu, tau], axis=-1)
        worth = min(ess(values[..., j]) for j in range(10))
        return values, worth, max(r_hat(values[..., j]) for j in range(10))

    begin = np.random.default_rng(1).normal(size=(4, 10))
    chains, work, divergences = np.empty((4, 2_000, 10)), 0, 0
    for c in range(4):
        nuts = NUTS(eight_schools, 10, np.random.default_rng([2, c]))
        chains[c], broken = nuts.sample(begin[c], 2_000)
        work, divergences = work + nuts.gradients, divergences + broken.sum()
    values, worth, hat = report(chains)
    print("Eight schools, NUTS: 4 chains of 2,000 draws after 1,000 for warming up")
    print(f"  R-hat at most {hat:.3f}, smallest effective size {worth:,.0f}")
    print(f"  {work / 8_000:.1f} gradients per draw, {divergences} divergences")
    print("            mean  reference    spread  reference")
    error = []
    for j, name in enumerate(names):
        ours, theirs = values[..., j].ravel(), reference[:, j]
        error.append((ours.mean() - theirs.mean()) / theirs.std())
        print(
            f"  {name:9s}{ours.mean():6.2f} {theirs.mean():10.2f} "
            f"{ours.std():9.2f} {theirs.std():10.2f}"
        )
    print(f"  means differ by at most {max(map(abs, error)):.3f} standard deviations")

    print("\nThe random walk with the same number of evaluations")
    for step in (0.1, 0.3, 0.5, 1.0):
        runs = [
            metropolis(eight_schools, begin[c], step, work // 4 + 1_000, rng)
            for c, rng in enumerate(np.random.default_rng([3, i]) for i in range(4))
        ]
        kept = np.array([x[1_000:] for x, _ in runs])
        _, worth_walk, hat = report(kept)
        rate = np.mean([a for _, a in runs])
        print(
            f"  step {step:g}: accepted {rate:.0%}, R-hat {hat:.3f}, "
            f"smallest effective size {worth_walk:,.0f}"
        )
