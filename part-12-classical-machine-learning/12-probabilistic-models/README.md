# 12.12 Probabilistic models

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.11 Dimensionality reduction](../11-dimensionality-reduction/README.md) · [12.13 Time series →](../13-time-series/README.md) · [Code](code/)

A probabilistic model tells how data could have come about and treats everything unknown as a random quantity. This chapter covers three families of models (Bayesian networks, hidden Markov models and Gaussian processes) and the two general ways to compute with any model: sampling with Markov chains, and variational inference. It shows what each of them can answer, what it costs, and how to notice when the answer is wrong.

## Level map

Read up to your level, then skim the next one. Each layer assumes the ones before it.

| Level | Read | You will be able to |
| --- | --- | --- |
| L1 | The big idea | Explain what a model can answer when it tells a story about its data, why one good explanation takes weight off another, and why an answer without a range is half an answer |
| L2 | Formal setup, worked example, Python | Compute a small network, a hidden chain, a Gaussian process and a step of a sampler by hand, and implement all of them so that they match pgmpy, hmmlearn, scikit-learn, ArviZ and a published reference posterior |
| L3 | Derivations, in practice, Rust | Derive the algorithms; learn from many small groups, find hidden states without looking into the future, forecast from small tables with honest intervals, choose the next experiment, and notice when a sampler has failed; build it all in Rust |
| L4 | Theory and proofs, at scale | Say what exact answers cost, what error bars promise, how samplers slow down with the number of unknowns, and what variational inference gets wrong; plan for many rows and for daily updates |
| L5 | Architecture and trade-offs | Decide whether a probabilistic model pays, choose the model, the way to compute it and the library, and run posteriors in production |
| L6 | Frontier | Discuss networks that have learned Bayesian inference, beliefs inside language models, samplers that change their step on the way, and agents that write models |

**Prerequisites**

| Chapter | Used in | From level |
| --- | --- | --- |
| [1.7 Probability](../../part-01-mathematical-foundations/07-probability.md) | Conditional probability, Bayes’ rule, the normal distribution in several dimensions | L1 |
| [1.8 Statistics and inference](../../part-01-mathematical-foundations/08-statistics-and-inference.md) | Priors, posteriors, credible intervals, a first Metropolis sampler | L2 |
| [1.3 Linear algebra in depth](../../part-01-mathematical-foundations/03-linear-algebra-in-depth.md) | The Cholesky factor of a covariance matrix | L2 |
| [12.10 Clustering](../10-clustering/README.md) | Gaussian mixtures and expectation-maximization | L2 |
| [1.10 Information theory](../../part-01-mathematical-foundations/10-information-theory.md) | Relative entropy | L3 |
| [12.4 Evaluation and metrics](../04-evaluation-and-metrics/README.md) | Log loss, calibration, cross-validation | L3 |
| [12.7 SVMs and kernel methods](../07-svms-and-kernel-methods/README.md) | Kernels and kernel ridge regression | L3 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |
| [1.11 High-dimensional geometry](../../part-01-mathematical-foundations/11-high-dimensional-geometry.md) | Where the mass of a distribution lies | L4 |

## [L1] The big idea

It is three in the morning, and a service raises an alarm. Did the last release bring a bug, or is it only the traffic? A **probabilistic model** answers such a question by telling a story first: now and then a release has a bug, now and then the traffic is at a peak, and each of the two can set off the alarm. The story runs forwards, from causes to what we see. Then it is run backwards: the alarm rang, so how likely is each cause?

In this chapter’s example, a bug has a probability of 10% before the alarm and 50% after it. Then somebody notices that the traffic is at a peak, and the bug falls to 26%, although nobody has looked at the code. One good explanation takes weight off the other. No collection of past nights was needed, only the story and Bayes’ rule (1.7).

![One good explanation takes weight off the other. A small Bayesian network at three moments · computed by hand in the worked example](images/1-one-good-explanation-takes-weight-off.png)

*A small Bayesian network at three moments · computed by hand in the worked example*

**Everything unknown gets a distribution.** The model does not say “it is the bug”. It says how plausible every answer is. So you can weigh decisions, you can see when you know too little, and you can add what you learn later without starting again.

**Three kinds of stories.**

- **Things that influence each other** make a **Bayesian network**: a drawing of what depends on what, with a small table of probabilities at every point.
- **Something hidden that changes with time** and shows only its traces makes a **hidden Markov model**. A machine wears out, a market gets nervous, a speaker moves from sound to sound.
- **An unknown curve** of which a few points were measured makes a **Gaussian process**. It keeps all smooth curves that pass near the points. Where there are points, the curves agree. Between them they spread apart, and that spread is the error bar.

![Five measurements pull the curves together, and between them the doubt stays. first_picture.csv and first_points.csv from first_picture.py · a Gaussian process with the Matérn 5/2 kernel](images/2-five-measurements-pull-the-curves-together.png)

*first\_picture.csv and first\_points.csv from first\_picture.py · a Gaussian process with the Matérn 5/2 kernel*

**When the story is too large.** Small versions of these three models can be computed exactly. For most others there is no formula: the model of houses and counties in this chapter has 90 unknowns that all depend on each other. Two general ways lead on:

- **Sampling** (Markov chain Monte Carlo) walks around among the possible answers and spends in every region as much time as the region deserves. The places it has visited are the answer.
- **Variational inference** takes a simple shape and moves it until it fits the true answer as well as it can. That is faster, and usually too sure of itself.

**What can go wrong.** If the story is wrong, so are its percentages. In this chapter you will meet a model of the stock market that looks brilliant because it has seen the future, error bars that hold the truth in 84% of the cases instead of 95%, and a sampler that reports perfect health although it has missed 30% of the answer. Each of these has a check, and the checks are half of the craft.

**Where it is used.** To compare hospitals, schools or shops of very different sizes; to find genes in a genome; to choose the next expensive experiment, such as the settings of a large training run; to follow an aircraft through noisy radar; to say how likely it is that version B of a page beats version A; and wherever a decision needs a range and not only a number.

## [L2] Formal setup

**The model** is a joint distribution p(x, z) of what is seen, x, and of what is not, z. The unknowns z can be causes, hidden states, a curve, or the parameters of a formula. Once x has been seen, everything the model knows about z is in the **posterior**:

```math
p(z \mid x) = \frac{p(x, z)}{p(x)}, \qquad p(x) = \int p(x, z)\, dz
```

The numerator is easy: it is the story itself. The denominator, the **evidence**, is a sum or an integral over everything unknown. Nearly every method in this chapter is a way to compute it, or to do without it.

**A Bayesian network** (Pearl, 1988) is a graph with arrows and without cycles. Every variable has one table, its distribution given its parents, and the joint distribution is the product of the tables:

```math
p(x_1, \dots, x_m) = \prod_{j=1}^{m} p\big(x_j \mid \text{parents of } x_j\big)
```

Three patterns decide what tells us something about what:

| Pattern | Example | a and c are |
| --- | --- | --- |
| Chain a → b → c | Rain, wet road, long braking distance | Related, until b is known |
| Fork a ← b → c | Ice cream sales, summer, sunburn | Related, until b is known |
| Collider a → b ← c | Bug, alarm, traffic peak | Unrelated, until b or something that follows from b is known |

The last line is the alarm of the previous section: once the alarm is known, the two causes compete. **Variable elimination** answers p(target | seen). It keeps the part of each table that agrees with what was seen, and then sums out the other variables one at a time, each time multiplying only the tables that contain the variable.

**A hidden Markov model** has a state s\_t in {1, …, K} for every time t. The first state has the distribution π, the moves have the probabilities A\_ij = p(s\_{t+1} = j | s\_t = i), and every state shows a value with its own distribution p(x\_t | s\_t). Four questions have names of their own:

| Question | Name | Algorithm |
| --- | --- | --- |
| Where are we now, given all values so far? | Filtering | Forward pass |
| Where were we then, given all values? | Smoothing | Forward and backward pass |
| Which sequence of states is the most probable? | Decoding | Viterbi (1967) |
| Which π, A and distributions fit best? | Learning | Baum–Welch (1970), which is expectation-maximization (12.10) |

**A Gaussian process** (Rasmussen and Williams, 2006) is a distribution over functions f. The values at any set of points are jointly normal, with mean 0 and the covariance k(x, x′), a kernel (12.7). The measurements are y\_i = f(x\_i) plus normal noise of variance σ². Let K hold the kernel between all measured points, and k\_\* the kernel between them and a new point x. Then f(x) is normal with

```math
\text{mean} = k_*^{\top} (K + \sigma^2 I)^{-1} y
```

```math
\text{variance} = k(x, x) - k_*^{\top} (K + \sigma^2 I)^{-1} k_*
```

This chapter uses the Matérn 5/2 kernel, with one length scale ℓ\_j per feature:

```math
k(x, x') = \alpha^2 \left(1 + r + \tfrac{r^2}{3}\right) e^{-r}, \qquad r^2 = 5 \sum_j \frac{(x_j - x'_j)^2}{\ell_j^2}
```

The settings α, σ and ℓ\_j are chosen by the evidence, which has a formula here. Its first term rewards a good fit, and its second charges for flexibility:

```math
\ln p(y) = -\tfrac12\, y^{\top} (K + \sigma^2 I)^{-1} y - \tfrac12 \ln \left|K + \sigma^2 I\right| - \tfrac{n}{2} \ln 2\pi
```

**Markov chain Monte Carlo** builds a random walk whose visits follow the posterior in the long run. **Metropolis** (Metropolis et al., 1953) proposes a step from z to z′ and takes it with the probability min(1, p(x, z′)/p(x, z)). The evidence cancels. **Hamiltonian Monte Carlo** (Duane et al., 1987) gives the point a random push p and lets it roll across the landscape −ln p(x, z), so that it travels far and still ends in a plausible place. The energy to be conserved is

```math
H(z, p) = -\ln p(x, z) + \tfrac12\, p^{\top} M^{-1} p
```

**NUTS** (Hoffman and Gelman, 2014) ends every path when it starts to turn back, and finds the step size and the scales M during a warm-up. Three numbers tell whether the chains can be used:

- **R̂** compares chains with different starts. It should be below 1.01.
- The **effective sample size** says how many independent draws the correlated ones are worth.
- **Divergences** count paths that broke off, because the step was too coarse for a narrow place.

**Variational inference** (Jordan et al., 1999) picks a family of simple distributions q and looks for the member with the largest **evidence lower bound**:

```math
L(q) = \mathbb{E}_{q}\big[\ln p(x, z) - \ln q(z)\big] = \ln p(x) - KL\big(q(z)\,\|\,p(z \mid x)\big)
```

The family with one independent factor per unknown is called **mean field**.

**Library naming.**

| Idea | Python | Rust crates | This chapter’s code |
| --- | --- | --- | --- |
| Bayesian networks | pgmpy: DiscreteBayesianNetwork, VariableElimination | None in wide use | bayesnet.py, net::Network |
| Hidden Markov models | hmmlearn: GaussianHMM, CategoricalHMM; dynamax | bio: stats::hmm | hmm.py, hmm::Chain |
| Gaussian processes | scikit-learn: GaussianProcessRegressor; GPyTorch, GPJax | egobox-gp, friedrich | gp.py, gp::Gp |
| NUTS | PyMC, NumPyro, Stan (cmdstanpy), BlackJAX, nutpie | nuts-rs | mcmc.py, nuts::Sampler |
| Diagnostics | ArviZ: rhat, ess, summary |  | diagnostics.py, nuts::diagnose |
| Variational inference | PyMC: fit; NumPyro: SVI |  | vi.py |

In PyMC 6 you write the model once and can hand it to several samplers. ArviZ 1 stores the draws of all of them in the same tree of tables.

## [L2] Worked example

Five small problems, one for each idea. Everything can be checked by hand, and worked\_example.py prints it.

**1. The alarm.** A release has a bug with probability 0.1, and the traffic is at a peak with probability 0.2. The alarm rings with these probabilities:

| Bug | Peak | Before the alarm | Alarm rings | Product |
| --- | --- | --- | --- | --- |
| no | no | 0.9 · 0.8 = 0.72 | 0.05 | 0.036 |
| no | yes | 0.9 · 0.2 = 0.18 | 0.30 | 0.054 |
| yes | no | 0.1 · 0.8 = 0.08 | 0.90 | 0.072 |
| yes | yes | 0.1 · 0.2 = 0.02 | 0.95 | 0.019 |

The products add up to 0.181, the evidence. With a bug they add up to 0.091, so P(bug | alarm) = 0.091/0.181 = 0.503. If the traffic is known to be at a peak, only the second and the fourth row are left: 0.019/(0.054 + 0.019) = 0.260. If it is known to be normal, the bug rises to 0.072/(0.036 + 0.072) = 0.667.

**2. The machine.** It is fine or worn. A fine machine wears out overnight with probability 0.1, and a worn one is repaired with probability 0.3, so in the long run it is worn on a quarter of all days. It makes a bad part on 10% of its fine days and on 60% of its worn days. Seen on three days: good, bad, bad. The forward pass multiplies the prediction by the probability of what was seen:

| Day | Seen | Fine | Worn | Worn, given the days so far | Worn, given all three days |
| --- | --- | --- | --- | --- | --- |
| 1 | good | 0.75 · 0.9 = 0.675 | 0.25 · 0.4 = 0.1 | 0.129 | 0.414 |
| 2 | bad | (0.675 · 0.9 + 0.1 · 0.3) · 0.1 = 0.0638 | (0.675 · 0.1 + 0.1 · 0.7) · 0.6 = 0.0825 | 0.564 | 0.795 |
| 3 | bad | 0.0082 | 0.0385 | 0.824 | 0.824 |

The last row adds up to 0.0467, the probability of the three days. What was seen later changes the view of day 1: the machine was worn with probability 0.414 and not 0.129.

The most probable single path is worn, worn, worn, with a share of 0.378; fine, worn, worn has 0.364. So the best path starts with a worn machine, although day 1 taken alone was more likely fine. Both answers are right. They belong to different questions.

**3. A curve through two points.** Let the similarity of two places at the distance d be 2^(−d²): 1 at the same place, 1/2 at the distance 1, 1/16 at the distance 2. Measured without noise: 1 at the place 0, and 2 at the place 2. Halfway, both weights are 0.5/(1 + 1/16) = 0.471:

| Place | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| Mean | 0.471 · (1 + 2) = 1.412 | 2 | 0.974 | 0.122 |
| Standard deviation | √(1 − 0.471) = 0.728 | 0 | 0.866 | 0.998 |

At a measured place there is no doubt. Far away the answer returns to what was assumed before any measurement: mean 0, standard deviation 1.

**4. A walk through three rooms.** We want to spend our time in three rooms in the proportion 1 : 2 : 3. From every room, propose one of the other two with probability 1/2 each. Go if its weight is larger. If not, go with the probability new weight/old weight, and otherwise stay:

| From | To room 1 | To room 2 | To room 3 |
| --- | --- | --- | --- |
| Room 1 | 0 | 1/2 | 1/2 |
| Room 2 | 1/4 | 1/4 | 1/2 |
| Room 3 | 1/6 | 1/3 | 1/2 |

If the time is already split 1 : 2 : 3, the traffic between rooms 1 and 2 is 1 · 1/2 in one direction and 2 · 1/4 in the other. Every pair of rooms balances in this way, so the split stays as it is. And it is reached fast: starting in room 1, the distance to it is 0.167 after one step, 0.042 after two and 0.0026 after four. That is Metropolis, and it never needed the sum of the weights.

**5. A round shape for a narrow one.** Two unknowns have the standard deviation 1 each and the correlation 0.9. The best approximation by two independent normal variables has the standard deviation √(1 − 0.9²) = 0.436 for each, less than half of the truth, and the bound falls short of the evidence by −½ ln(1 − 0.9²) = 0.830. It finds the right place and reports far too little doubt.

## [L2] Python

Six scripts build the methods from scratch and check them against a library or a published answer. The listings show the methods. Helpers, the comparisons and the data are in the [code bundle](code/).

| Script | What it shows |
| --- | --- |
| bayesnet.py | Tables with named axes, and exact answers by variable elimination |
| hmm.py | Filtering, smoothing, the best path, and fitting |
| gp.py | A Gaussian process through one Cholesky factor, and the slope of its evidence |
| mcmc.py | Metropolis, and NUTS with its warm-up |
| diagnostics.py | R̂ and the effective sample size |
| vi.py | The best normal approximation, with random numbers that stay fixed |

**The data.** 299 eruptions of the Old Faithful geyser in a row (Azzalini and Bowman, 1990), 1,030 samples of concrete (Yeh, 1998), eight schools (Rubin, 1981), and networks from the bnlearn repository. data.py downloads them and checks every file.

### Networks: bayesnet.py

A table is an array with one named axis per variable. Multiplying tables and summing a variable out is a single call of einsum. The rest is bookkeeping: which tables are needed, and which variable goes first.

```python
"""Exact inference in a Bayesian network by variable elimination. Every table is an array
with one named axis per variable. A query multiplies tables and sums variables out."""

import math
from dataclasses import dataclass
from itertools import product
from typing import Any

import numpy as np

from data import network

type Array = np.ndarray


@dataclass(frozen=True)
class Table:
    names: tuple[str, ...]
    values: Array

    def given(self, seen: dict[str, int]) -> "Table":
        """The part of the table that agrees with what was seen."""
        index = tuple(seen.get(name, slice(None)) for name in self.names)
        return Table(tuple(n for n in self.names if n not in seen), self.values[index])


def multiply(tables: list[Table], without: str | None = None) -> Table:
    """The product of the tables, with one variable summed out."""
    names = list(dict.fromkeys(name for t in tables for name in t.names))
    keep = tuple(name for name in names if name != without)
    parts: list[Any] = []
    for t in tables:
        parts += [t.values, [names.index(name) for name in t.names]]
    return Table(keep, np.einsum(*parts, [names.index(n) for n in keep], optimize=True))


class Network:
    """The joint probability is the product of one table p(child | parents) per variable.
    The last axis of a table belongs to the child."""

    def __init__(self, tables: dict[str, Table]):
        self.tables = tables
        self.size = {name: t.values.shape[-1] for name, t in tables.items()}
        self.largest = 0  # entries in the largest product of the last query

    def ancestors(self, names: set[str]) -> set[str]:
        """The variables themselves and everything that leads to them."""
        found, todo = set(names), list(names)
        while todo:
            parents = set(self.tables[todo.pop()].names) - found
            found |= parents
            todo += parents
        return found

    def ask(self, target: str, seen: dict[str, int]) -> Array:
        """p(target | seen)."""
        needed = self.ancestors({target, *seen})  # the rest sums to 1
        tables = [self.tables[name].given(seen) for name in needed]
        hidden = sorted(needed - {target, *seen})

        def cost(name: str) -> int:
            joined = {n for t in tables if name in t.names for n in t.names}
            return math.prod(self.size[n] for n in joined)

        self.largest = 0
        while hidden:
            name = min(hidden, key=cost)  # the cheapest variable goes first
            self.largest = max(self.largest, cost(name))
            hidden.remove(name)
            message = multiply([t for t in tables if name in t.names], without=name)
            tables = [t for t in tables if name not in t.names] + [message]
        p = multiply(tables).values
        return p / p.sum()
```

**What it prints.** The chest clinic of Lauritzen and Spiegelhalter (1988) is a small, made-up network of eight variables: a visit to Asia, smoking, three diseases, an X-ray, shortness of breath, and a variable that means “tuberculosis or cancer”. Every new fact moves all three diseases:

| Known | Lung cancer | Tuberculosis | Bronchitis |
| --- | --- | --- | --- |
| Nothing | 0.055 | 0.010 | 0.450 |
| Short of breath | 0.103 | 0.019 | 0.834 |
| … and the X-ray shows something | 0.621 | 0.114 | 0.682 |
| … and the patient smokes | 0.724 | 0.075 | 0.714 |
| … or does not smoke, but has been to Asia | 0.126 | 0.632 | 0.459 |

The last two lines show the same X-ray and the same symptom with opposite conclusions. Listing all 256 cases gives the same numbers to 2 · 10⁻¹⁶, and pgmpy agrees on four networks with up to 76 variables. ALARM, a network for monitoring patients (Beinlich et al., 1989), has 37 variables and 1.7 · 10¹⁶ joint states. With three observations, the largest table on the way to any answer has 144 entries.

### Hidden states: hmm.py

All four algorithms work on log p(value | state), so any kind of value will do. The forward pass keeps its numbers near 1 by dividing by their sum at every step. Without that, the product of a few hundred probabilities would underflow to 0.

```python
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
```

**What it prints.** Eruptions of the geyser are short, about 2.0 minutes, or long, about 4.3. A mixture of two normal distributions (12.10) finds these two kinds too. The hidden Markov model also learns the order: after a short eruption a long one follows every time, and after a long one a short one follows with probability 0.553. That raises the log-likelihood of the 299 values from −298.1 to −239.8. The parameters agree with hmmlearn to 3 · 10⁻⁶, and the best path in all 299 places.

The model can also change its mind. The keepers noted two eruptions of the night only as “medium”, stored as 3 minutes. Judged by the past alone, each was short with probability 0.621. Once the next eruptions are known, it is 0.785.

### Gaussian processes: gp.py

Everything rests on the Cholesky factor of the covariance matrix, a triangular square root (1.3). With it, solving and the determinant are cheap. The gradient of the evidence turns the choice of the settings into an ordinary optimization.

```python
"""Gaussian process regression: predictions with error bars through one Cholesky factor,
and the evidence with its gradient, which chooses the settings of the kernel."""

from dataclasses import dataclass

import numpy as np
from scipy.linalg import cho_solve, cholesky, solve_triangular
from scipy.optimize import minimize
from scipy.spatial.distance import cdist
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel

from data import concrete

type Array = np.ndarray


def matern(r2: Array) -> tuple[Array, Array]:
    """The Matern 5/2 kernel for squared distances, and -2 times its derivative."""
    r = np.sqrt(5 * r2)
    decay = np.exp(-r)
    return (1 + r + r * r / 3) * decay, 5 / 3 * (1 + r) * decay


def evidence(settings: Array, x: Array, y: Array) -> tuple[float, Array]:
    """log p(y | x, settings) and its gradient. The settings are the logarithms of the
    signal variance, the noise variance and one length scale per feature."""
    signal, noise, *scales = np.exp(settings)
    z = x / scales
    k, slope = matern(cdist(z, z, "sqeuclidean"))
    root = cholesky(signal * k + noise * np.eye(len(y)), lower=True)
    alpha = cho_solve((root, True), y)
    value = -0.5 * y @ alpha - np.log(np.diag(root)).sum()
    w = np.outer(alpha, alpha) - cho_solve((root, True), np.eye(len(y)))
    m = signal * w * slope
    by_scale = m.sum(1) @ z**2 - np.einsum("ij,ij->j", z, m @ z)
    gradient = [0.5 * signal * (w * k).sum(), 0.5 * noise * np.trace(w), *by_scale]
    return value - 0.5 * len(y) * np.log(2 * np.pi), np.array(gradient)


@dataclass
class GP:
    """A Gaussian process with mean 0, a Matern 5/2 kernel and normal noise."""

    x: Array
    y: Array
    settings: Array

    def __post_init__(self) -> None:
        self.signal, self.noise, *self.scales = np.exp(self.settings)
        k = self.kernel(self.x) + self.noise * np.eye(len(self.y))
        self.root = cholesky(k, lower=True)
        self.alpha = cho_solve((self.root, True), self.y)

    def kernel(self, a: Array) -> Array:
        r2 = cdist(a / self.scales, self.x / self.scales, "sqeuclidean")
        return self.signal * matern(r2)[0]

    def predict(self, new: Array) -> tuple[Array, Array]:
        """Mean and standard deviation of a new measurement."""
        near = self.kernel(new)
        v = solve_triangular(self.root, near.T, lower=True)
        return near @ self.alpha, np.sqrt(self.signal - (v**2).sum(0) + self.noise)


def fit(x: Array, y: Array, start: Array | None = None) -> GP:
    """The settings with the largest evidence, by gradient ascent from one start."""

    def loss(settings: Array) -> tuple[float, Array]:
        value, gradient = evidence(settings, x, y)
        return -value, -gradient

    begin = np.append([0.0, np.log(0.1)], np.zeros(x.shape[1]))
    bounds = [(-10, 10)] * len(begin)
    found = minimize(loss, begin if start is None else start, jac=True, bounds=bounds)
    return GP(x, y, found.x)
```

**What it prints.** From 300 samples of concrete, with seven ingredients and the age as features, it predicts the strength of 730 others with a root mean squared error of 6.40 MPa. The 95% intervals hold 93.4% of them. Their half widths run from 8.6 to 32.8 MPa: the model knows where it knows little. The length scales tell which features matter. Age has the shortest one, 0.64 standard deviations, so the strength changes fast with it; the superplasticizer has the longest, 37.4, and hardly counts. scikit-learn finds the same evidence, −170.528, and the same predictions to 0.0005 MPa.

### Sampling: mcmc.py

Metropolis is ten lines. NUTS is longer, because it makes every choice itself. For each draw it gives the point a random push and follows the motion in both directions, doubling the path until one end turns back towards the other. The next draw is one of the points on the path, chosen with weights e^(−energy). The warm-up learns the step size from the share of accepted points, and one length scale per direction from the draws so far.

```python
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
```

**Eight schools** (Rubin, 1981) is the classic test. Eight schools coached their pupils for an exam. The gains were 28, 8, −3, 7, −1, 1, 18 and 12 points, with standard errors between 9 and 18. How much of the difference between the schools is real? The model gives every school its own effect, and lets the eight effects come from one normal distribution whose mean and spread are unknown too: ten unknowns, seen only through eight noisy numbers. posteriordb (Magnusson et al., 2025) publishes 10,000 reference draws for it.

|  | School 1 | School 3 | Mean of all schools | Spread between schools |
| --- | --- | --- | --- | --- |
| Measured | 28 | −3 |  |  |
| Posterior mean, mcmc.py | 6.22 | 3.99 | 4.41 | 3.57 |
| Posterior mean, reference | 6.15 | 3.91 | 4.41 | 3.60 |
| Posterior standard deviation, mcmc.py | 5.59 | 5.14 | 3.28 | 3.18 |

All ten means lie within 0.016 standard deviations of the reference. The answer itself is sobering: a gain of 28 points shrinks to 6, because the measurements are so noisy that most of the difference can be chance.

**How good are the draws?** NUTS spent 7.2 gradients per draw. Its 8,000 draws are worth at least 4,313 independent ones. The random walk, given the same number of evaluations and the best of four step sizes, reaches 122.

diagnostics.py computes R̂ and the effective sample size as in Vehtari et al. (2021), and agrees with ArviZ to within one draw. Four artificial cases show what the numbers see:

| Four chains of 1,000 draws | R̂ | Effective size, middle | Effective size, tails |
| --- | --- | --- | --- |
| Independent draws | 1.000 | 3,926 | 4,028 |
| Each draw correlated by 0.95 with the last | 1.057 | 93 | 178 |
| One chain shifted by 1 | 1.115 | 23 | 79 |
| One chain three times as wide | 1.152 | 3,900 | 32 |

The last line is why the tails get a number of their own: the middle looks perfect.

### Variational inference: vi.py

The bound is an average over q. Write a draw from q as z = m + Ls with standard normal s, and the bound has a gradient in m and L. The usual programs draw new s in every step and need a step size. This one draws 1,000 of them once and keeps them (Giordano, Ingram and Broderick, 2024), so that the bound becomes an ordinary function for an ordinary optimizer.

```python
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
```

**What it prints.** For the two unknowns of the worked example it finds the standard deviations 0.436 with independent factors, and the exact answer with a full covariance. For the eight schools the evidence can be computed by quadrature, and all numbers can be checked:

| Eight schools | Bound or evidence | Standard deviation of the log spread |
| --- | --- | --- |
| Exact | −31.311 | 1.17 |
| Independent factors | −31.579 | 0.78 |
| Full covariance | −31.547 | 0.82 |
| Independent factors, then weighting | −31.317 | 1.06 |

Both bounds stay below the evidence, as they must, and both report too little doubt about the spread. The last line repairs much of the damage: draw from q, and weight every draw by p/q. The method also grades itself. The number k̂ (Vehtari et al., 2024) measures how heavy the tail of the weights is. Below 0.7 the weighted draws can be trusted; here it is 0.65.

## [L3] Derivations

Eight short derivations: three for networks and chains, two for Gaussian processes, two for samplers, and one for variational inference.

### 1. Summing out early

Take a chain of four variables a → b → c → d with K states each. Written out, p(d) is a sum over K³ combinations. But a factor that does not contain a variable can be taken out of the sum over it:

```math
p(d) = \sum_{c} p(d \mid c) \sum_{b} p(c \mid b) \sum_{a} p(b \mid a)\, p(a)
```

Read from the right, each sum leaves a table of K numbers and costs K² products. A chain of m variables costs about mK² instead of K^m. In a general graph, summing out a variable multiplies all tables that contain it and leaves a new table over everything it was tied to. The largest of these tables decides the cost, and a good order keeps it small.

### 2. One recipe, two algorithms

Let α\_t(j) be the probability of the first t values together with s\_t = j. The state before must have been some i, so

```math
\alpha_t(j) = p(x_t \mid s_t = j) \sum_{i=1}^{K} \alpha_{t-1}(i)\, A_{ij}
```

This is derivation 1 for a chain. Put max in place of the sum, and δ\_t(j) becomes the probability of the best path that ends in j: the Viterbi algorithm. The step works for both, because multiplication distributes over the maximum as it does over the sum: max(ab, ac) = a · max(b, c) for a ≥ 0.

### 3. Smoothing, and learning from it

Once s\_{t+1} is known, later values say nothing more about s\_t. So look at two neighbouring states together:

```math
p(s_t = i, s_{t+1} = j \mid \text{all}) = p(s_{t+1} = j \mid \text{all})\; \frac{f_t(i)\, A_{ij}}{\sum_{l} f_t(l)\, A_{lj}}
```

Here f\_t is the filtered distribution at time t, and the fraction is Bayes’ rule for s\_t given s\_{t+1} and the values up to t. Summing over j gives the smoothed distribution of s\_t, and the pass moves on to t − 1. In hmm.py this is the line that computes both.

Added up over time, the same numbers are the expected number of moves from i to j. Dividing each row by its sum gives the new A. The new means and variances are weighted averages, as for a mixture (12.10). This is expectation-maximization, so the likelihood never falls.

### 4. The posterior of a curve

The measurements y and the value f(x) at a new place are jointly normal with mean 0. The covariance of y is C = K + σ²I, that between y and f(x) is k\_\*, and the variance of f(x) is k(x, x). Conditioning a normal distribution (1.7) on y gives the mean k\_\*ᵀC⁻¹y and the variance k(x, x) − k\_\*ᵀC⁻¹k\_\*.

Two things follow. The mean is kernel ridge regression (12.7) with the penalty σ²: the Gaussian process adds the error bar and the evidence. And the variance does not contain y. It says how far the point is from the measured ones, not how well the model has done there.

### 5. The slope of the evidence

Let C depend on a setting θ. From C⁻¹C = I follows d(C⁻¹) = −C⁻¹ dC C⁻¹, and the derivative of ln|C| is tr(C⁻¹ dC). With α = C⁻¹y:

```math
\frac{\partial \ln p(y)}{\partial \theta} = \tfrac12\, tr\left[\left(\alpha \alpha^{\top} - C^{-1}\right) \frac{\partial C}{\partial \theta}\right]
```

The matrix in round brackets is the same for all settings, so ten settings cost hardly more than one. At the best settings, ααᵀ and C⁻¹ agree in every direction that a setting can change.

### 6. Why Metropolis is right

Let π be the distribution we want, and let the proposal be symmetric. The flow from z to z′ is

```math
\pi(z)\, \min\left(1, \frac{\pi(z')}{\pi(z)}\right) = \min\big(\pi(z), \pi(z')\big)
```

times the probability of the proposal. The right side does not change when z and z′ are swapped, so as much flows back as forth, and π stays as it is. Any constant factor in π cancels in the ratio. That is why the evidence is never needed.

### 7. Why Hamiltonian steps may be long

The exact motion keeps H constant, so every end point would be accepted. The leapfrog method replaces the motion by steps of three moves: p changes by an amount that depends only on z, then z by an amount that depends only on p, then p again. Each move is a shear, which keeps volumes, and running the steps backwards with −p returns to the start. So the proposal is symmetric in the space of (z, p), and the rule of derivation 6 holds with

```math
\frac{\pi(z', p')}{\pi(z, p)} = e^{H(z, p) - H(z', p')}
```

The error in H grows with the square of the step size, not with the length of the path. A random walk pays for distance with rejections. This one pays with gradients.

### 8. The bound, and why it leads to narrow answers

Put p(x, z) = p(z | x) p(x) into the relative entropy of q and the posterior (1.10):

```math
KL\big(q \,\|\, p(z \mid x)\big) = \mathbb{E}_q\left[\ln \frac{q(z)}{p(x, z)}\right] + \ln p(x) = \ln p(x) - L(q)
```

The left side is never negative, so L(q) is a lower bound of the evidence, and raising it brings q closer to the posterior.

Let the posterior be normal with the precision matrix Λ, the inverse of the covariance Σ, and let q have independent factors with the variances v\_j. The part of the relative entropy that depends on them is ½ Σ\_j (Λ\_jj v\_j − ln v\_j), and it is smallest at v\_j = 1/Λ\_jj. That is the variance of z\_j when all other unknowns are known. The true variance Σ\_jj also contains what is not known about the others, so it is never smaller. For two unknowns with the correlation r, 1/Λ\_jj = 1 − r², the number of the worked example.

## [L3] In practice

Five jobs that come up again and again: judging small groups, finding hidden states, forecasting from a small table, choosing the next experiment, and checking that the computation worked.

### 1. Many small groups: small\_groups.py

Eighteen baseball players had been at bat 45 times each in the spring of 1970 (Efron and Morris, 1975). Their averages ran from 0.156 to 0.400. Who is good, and who was lucky? The rest of the season is known, so every answer can be checked. In PyMC the model is a few lines long:

```python
def batters(hits: Array, turns: int) -> pm.Model:
    """Every batter has a chance of his own; the chances come from one distribution."""
    with pm.Model() as model:
        typical = pm.Normal("typical", 0, 1.5)  # on the scale of log odds
        spread = pm.HalfNormal("spread", 1)
        z = pm.Normal("z", 0, 1, shape=len(hits))
        chance = pm.Deterministic("chance", pm.math.invlogit(typical + spread * z))
        pm.Binomial("hits", turns, chance, observed=hits)
    return model
```

The spread between the batters is learned like everything else. If it is 0, all players are the same. If it is large, each one stands for himself. What comes out lies in between, and is called **partial pooling**:

| Forecast for the rest of the season | Root mean squared error |
| --- | --- |
| Each batter’s own average so far | 0.0690 |
| The same average for all | 0.0397 |
| Partial pooling | 0.0384 |

The players’ own averages are the worst forecast, by far. Roberto Clemente had 0.400, the model expected 0.295, and he finished with 0.346. After 45 turns, he was the best of the 18 with a probability of only 0.18. The later averages lie inside the 90% intervals for 14 of the 18.

![Every batter leans on the others, and the error of the forecast falls from 0.069 to 0.038. baseball.csv from small_groups.py · 18 batters, 1970 · ordered by the average after 45 turns](images/3-every-batter-leans-on-the-others.png)

*baseball.csv from small\_groups.py · 18 batters, 1970 · ordered by the average after 45 turns*

Where groups do differ, the way in between beats both ends. Gelman and Hill (2007) study the radon in 919 houses of 85 counties in Minnesota; 22 counties have three houses or fewer. The table gives the error for houses left out of the fit, on the scale of the logarithm:

| Houses seen in the county | Houses tested | All counties the same | Each county on its own | Partial pooling | … with uranium in the soil |
| --- | --- | --- | --- | --- | --- |
| 0–4 | 172 | 0.790 | 0.850 | 0.763 | 0.742 |
| 5–14 | 285 | 0.879 | 0.862 | 0.837 | 0.819 |
| 15 and more | 462 | 0.734 | 0.689 | 0.689 | 0.689 |
| All | 919 | 0.792 | 0.777 | 0.751 | 0.741 |

Small counties lean on the others, large ones on themselves, and nobody has to say where small ends. A fact about the group, here the uranium, helps most where houses are few. The same model fits conversion rates per shop, error rates per machine, or ratings with few votes.

### 2. Hidden states, without looking ahead: hidden\_states.py

Stock markets have calm and nervous times. The data are 2,780 daily returns of the Standard and Poor’s 500 index in the 1990s. A model with three hidden states finds a calm one (standard deviation 0.45% a day), a usual one (0.77%) and a nervous one (1.46%), each lasting about 40 days at a time.

![A quarter of all days is nervous, and these days come in blocks. regimes.csv from hidden_states.py · 2,780 trading days · three hidden states, fitted to all days](images/4-a-quarter-of-all-days-is.png)

*regimes.csv from hidden\_states.py · 2,780 trading days · three hidden states, fitted to all days*

**How many states?** Fit on the first 1,500 days, and score the forecast of the next day on the 1,280 days after them. Higher is better:

| Forecast of the next day | Mean log density |
| --- | --- |
| One normal distribution | −1.884 |
| A mixture of three, without order | −1.785 |
| Student’s t | −1.673 |
| Normal, with the spread of the last 60 days | −1.537 |
| 2 hidden states | −1.572 |
| 3 hidden states | −1.533 |
| 4 hidden states | −1.536 |
| 5 hidden states | −1.608 |

The order of the days carries most of the information. Three states are enough, although the fit to the first 1,500 days keeps improving up to five. A plain moving window does as well, so the hidden states must earn their place in another way: they say in which regime you are, and with what probability.

**Does the model behave like the data?** Simulate 500 decades from it and compare. How long nervousness lasts comes out right: the size of a move and the size 20 days earlier have the correlation 0.13 in the data, and between 0.05 and 0.17 in the simulations. The worst day does not. The data have −7.1%, the simulated decades between −5.8% and −3.7%. This model is good for telling regimes apart, and dangerous for planning reserves.

**The state that knew the future.** A popular test of such a model holds the index only on days when the nervous state is unlikely. The parameters come from the first 1,500 days, the results from the 1,280 days after them:

| Hold the index when the state, …, is not nervous | Return a year | Standard deviation | Ratio |
| --- | --- | --- | --- |
| Always | 14.3% | 18.4% | 0.78 |
| … as judged from all days, | 14.8% | 7.4% | 1.99 |
| … as judged at the close of the same day, | 9.2% | 8.5% | 1.08 |
| … as expected the evening before, | 0.9% | 11.3% | 0.08 |

Only the last line can be traded, and it is worse than doing nothing. The smoothed state has seen the crash that it avoids. The filtered state at the close has seen the day’s own return. Smoothed states and best paths are for understanding the past. Anything that is decided today needs the state predicted from yesterday.

### 3. Forecasts from a small table: small\_tables.py

How strong will a mixture of concrete be? Root mean squared error in MPa on the samples left out, averaged over ten random splits:

| Samples to learn from | Ridge | Random forest | Boosting | Gaussian process | … with the logarithm of the age |
| --- | --- | --- | --- | --- | --- |
| 50 | 12.20 | 10.42 | 9.53 | 9.12 | 8.22 |
| 100 | 11.07 | 8.74 | 7.72 | 7.57 | 7.24 |
| 200 | 10.69 | 7.06 | 6.21 | 6.91 | 6.19 |
| 400 | 10.60 | 6.06 | 5.24 | 6.28 | 5.46 |
| 800 | 10.60 | 4.88 | 4.13 | 5.02 | 4.26 |

- **Up to about 100 rows the Gaussian process is the best of these models.** From a few hundred on, boosting (12.9) takes over.
- **One logarithm is worth many rows.** The kernel assumes that the function is equally smooth everywhere. Concrete gains strength quickly in the first days and slowly after a month. The logarithm of the age evens that out. Trees do not care about such a change; Gaussian processes do.

**The settings are uncertain too.** With 50 samples, ten settings are chosen from 50 numbers, and the intervals pretend that the choice was right. The better way puts a prior on the settings and averages the predictions over 100 draws from their posterior, here with the NUTS of mcmc.py:

| Settings | Inside the 95% interval, 50 samples | Mean log density | Inside, 100 samples | Mean log density |
| --- | --- | --- | --- | --- |
| Largest evidence | 83.9% | −5.57 | 88.4% | −3.42 |
| Prior, best settings | 89.0% | −3.54 | 90.6% | −3.33 |
| Prior, averaged over 100 draws | 94.2% | −3.43 | 93.8% | −3.26 |

### 4. The next experiment: tuning.py

If every trial costs hours, choose it with care. **Bayesian optimization** fits a Gaussian process to the results so far, and then tries the candidate with the largest **expected improvement** (Jones, Schonlau and Welch, 1998): it looks good, or is still uncertain, or both. With the best value so far f\*, the predicted mean μ and standard deviation s, and γ = (f\* − μ)/s, it is

```math
EI = s \left[\gamma\, \Phi(\gamma) + \varphi(\gamma)\right]
```

The test tunes six settings of a boosting model for the concrete data. All 1,200 candidates were tried in advance, so that searches can be repeated. The table gives the median of the best cross-validated error so far, over 50 guided and 2,000 random searches:

| Trials | At random | Guided | Random trials needed for the same result |
| --- | --- | --- | --- |
| 15 | 4.537 | 4.504 | 22 |
| 30 | 4.486 | 4.441 | 85 |
| 40 | 4.470 | 4.428 | 154 |
| 60 | 4.449 | 4.413 | 351 |

The first eight trials are random in both searches. After that, the guided search saves more the longer it runs. Its advantage in MPa is small, though: random search is hard to beat when many candidates are nearly as good as the best. Guide the search when a trial is expensive. When trials are cheap, run more of them.

### 5. Did the computation work? did\_it\_work.py

A sampler always returns numbers. Two experiments show how they can be wrong.

**The funnel.** Write the eight schools in the obvious way: every effect is drawn around the mean μ with the spread τ. When τ is small, all eight effects are squeezed together, and the posterior has a narrow neck. The step size that suits the wide part is too coarse for the neck, and the paths break off. The remedy is to write effect = μ + τz with a standard normal z, as mcmc.py and the batters above do. The posterior of z has no neck:

| Form of the model | Paths that broke off, of 8,000 | R̂ | Effective size of log τ | Draws with τ below 0.26 (true: 5%) |
| --- | --- | --- | --- | --- |
| Effects directly (centred) | 270 | 1.072 | 46 | 0.0% |
| The same, with smaller steps | 51 | 1.020 | 217 | 1.1% |
| Effect = μ + τz (not centred) | 3 | 1.001 | 4,052 | 5.1% |

![Written directly, the model keeps the sampler out of the neck that holds 5% of the posterior. funnel.csv from did_it_work.py · four chains of 2,000 draws for each form of the model](images/5-written-directly-the-model-keeps-the.png)

*funnel.csv from did\_it\_work.py · four chains of 2,000 draws for each form of the model*

The first line never visits the neck and says so three times over: broken paths, a high R̂, few effective draws. Smaller steps cost four times as many gradients and help only a little.

**Two hills.** A posterior has 30% of its mass around −8 and 70% around 8. If all four chains start at 5, R̂ is 1.00, the effective size is 2,580, and the share on the left is 0%. Everything looks perfect, and 30% of the answer is missing. With scattered starts, one chain ends on the left, and R̂ jumps to 1.53. The checks compare chains. They cannot report what no chain has seen.

**A routine that catches most failures:**

1. Draw parameters from the prior and simulate data. Do they look possible at all?
2. Run four chains from scattered starts.
3. Ask for R̂ below 1.01, an effective size above 400 in the middle and in the tails, and no divergences (Vehtari et al., 2021).
4. If paths break off, write the model in another way before you turn the knobs: centred when every group has much data, not centred when groups have little.
5. Simulate from the fitted model and compare with the data, as with the stock returns. A sampler can be right about a wrong model.

### Common mistakes

- **Reading a smoothed state as if it had been known at the time.** See the ratio of 1.99.
- **Taking the best path for the most probable state at each time.** They answer different questions (worked example, 2).
- **Forgetting the noise.** The interval for the curve is not the interval for the next measurement. Add σ² for the latter.
- **Reporting the highest point of the posterior.** In the radon model it lies where no draw ever lands (Theory, result 5).
- **Calling a prior uninformative because it is wide.** A normal prior with the standard deviation 10 on log odds says that most chances are practically 0 or 1. Simulate from it.
- **Letting a state shrink onto repeated values.** If the same number occurs many times, a hidden state or a mixture component can give it a spread of nearly 0 and an endless likelihood. Set a lower limit for the spread.
- **Comparing models by their evidence under vague priors.** The evidence depends on the width of the prior even when the predictions do not.

## [L3–L4] Rust

Two crates. probmodels-rs has no dependencies: exact answers from networks, hidden Markov models, Gaussian processes on several threads, and NUTS with its checks for everything else. probmodels-ext runs published crates on the same data. Both read the files that export\_for\_rust.py writes.

| Crate | Version | Role here |
| --- | --- | --- |
| probmodels-rs | this chapter | Networks, hidden chains, Gaussian processes, NUTS; 10 tests, timings |
| bio | 4.2.2 | Hidden Markov models |
| egobox-gp | 0.40.0 | Gaussian processes, made for tuning expensive designs |
| friedrich | 0.6.0 | Gaussian processes with a short interface |
| nuts-rs | 0.19.1 | NUTS and WALNUTS (Frontier); the sampler inside nutpie |

### The library

lib.rs holds the matrix, the inner product and the random numbers of 12.11. net.rs eliminates variables like bayesnet.py: every table is one flat vector, and a walk through a larger table is a counter with one step length per axis. models.rs contains the posteriors of the eight schools and of the radon model, with their gradients written out by hand. The listings show the two files that are worth reading in full, and the heart of a third.

**Hidden chains: hmm.rs.** The passes of hmm.py, without a new array at every step. The backward pass overwrites the filtered probabilities, so smoothing needs hardly any memory beyond its own result.

```rust
//! Hidden Markov models: filtering, smoothing, the most probable path, and fitting with
//! normal observations. `log_b` holds log p(value t | state k), one row per value.

use crate::Matrix;

/// A hidden chain: the probabilities of the first state, and of moves from row to column.
#[derive(Clone, Debug, PartialEq)]
pub struct Chain {
    pub start: Vec<f64>,
    pub moves: Matrix,
}

/// What all values together say about the states.
#[derive(Clone, Debug)]
pub struct Smoothed {
    pub states: Matrix,
    /// The expected number of moves from every state to every other.
    pub moves: Matrix,
    pub log_likelihood: f64,
}

impl Chain {
    /// The distribution one step later.
    fn step(&self, now: &[f64], next: &mut [f64]) {
        next.fill(0.0);
        for (&p, row) in now.iter().zip(self.moves.iter()) {
            for (n, m) in next.iter_mut().zip(row) {
                *n += p * m;
            }
        }
    }

    /// p(state t | values up to t), and the log-likelihood of all values.
    pub fn forward(&self, log_b: &Matrix) -> (Matrix, f64) {
        let mut filtered = Matrix::zeros(log_b.rows(), log_b.cols);
        let (mut expected, mut total) = (self.start.clone(), 0.0);
        for (t, row) in log_b.iter().enumerate() {
            let top = row.iter().copied().fold(f64::NEG_INFINITY, f64::max);
            let now = filtered.row_mut(t);
            for ((p, e), b) in now.iter_mut().zip(&expected).zip(row) {
                *p = e * (b - top).exp();
            }
            let sum: f64 = now.iter().sum();
            now.iter_mut().for_each(|p| *p /= sum);
            total += sum.ln() + top;
            self.step(filtered.row(t), &mut expected);
        }
        (filtered, total)
    }

    /// p(state t | all values), the expected moves and the log-likelihood.
    pub fn smooth(&self, log_b: &Matrix) -> Smoothed {
        let (mut states, log_likelihood) = self.forward(log_b);
        let k = log_b.cols;
        let (mut moves, mut expected) = (Matrix::zeros(k, k), vec![0.0; k]);
        for t in (1..log_b.rows()).rev() {
            let (past, later) = states.data.split_at_mut(t * k);
            let now = &mut past[(t - 1) * k..];
            self.step(now, &mut expected);
            for (e, &p) in expected.iter_mut().zip(&later[..k]) {
                *e = if *e > 0.0 { p / *e } else { 0.0 };
            }
            for (i, p) in now.iter_mut().enumerate() {
                let mut sum = 0.0;
                let counts = moves.row_mut(i);
                for ((c, m), ratio) in counts.iter_mut().zip(self.moves.row(i)).zip(&expected) {
                    let both = *p * m * ratio;
                    *c += both;
                    sum += both;
                }
                *p = sum;
            }
        }
        Smoothed {
            states,
            moves,
            log_likelihood,
        }
    }

    /// The single most probable sequence of states (Viterbi).
    pub fn best_path(&self, log_b: &Matrix) -> Vec<usize> {
        let k = log_b.cols;
        let log_moves: Vec<f64> = self.moves.data.iter().map(|m| m.ln()).collect();
        let mut score: Vec<f64> = self.start.iter().map(|p| p.ln()).collect();
        let mut back = vec![0; log_b.data.len()];
        for (t, row) in log_b.iter().enumerate() {
            if t > 0 {
                let options = |j: usize| (0..k).map(move |i| (i, i * k + j));
                let best = (0..k).map(|j| {
                    options(j)
                        .map(|(i, m)| (i, score[i] + log_moves[m]))
                        .max_by(|a, b| a.1.total_cmp(&b.1))
                        .expect("at least one state")
                });
                let best: Vec<(usize, f64)> = best.collect();
                for (j, (i, s)) in best.into_iter().enumerate() {
                    (back[t * k + j], score[j]) = (i, s);
                }
            }
            score.iter_mut().zip(row).for_each(|(s, b)| *s += b);
        }
        let last = (0..k).max_by(|&a, &b| score[a].total_cmp(&score[b]));
        let mut path = vec![last.expect("at least one state"); log_b.rows()];
        for t in (1..path.len()).rev() {
            path[t - 1] = back[t * k + path[t]];
        }
        path
    }
}

/// A hidden chain that shows a normal value in every state.
#[derive(Clone, Debug, PartialEq)]
pub struct NormalHmm {
    pub chain: Chain,
    pub mean: Vec<f64>,
    pub sd: Vec<f64>,
}

impl NormalHmm {
    pub fn log_b(&self, x: &[f64]) -> Matrix {
        let half_log = 0.5 * std::f64::consts::TAU.ln();
        let cells = x.iter().flat_map(|x| {
            self.mean.iter().zip(&self.sd).map(move |(m, sd)| {
                let z = (x - m) / sd;
                -0.5 * z * z - sd.ln() - half_log
            })
        });
        Matrix::new(cells.collect(), self.mean.len())
    }

    /// Expectation-maximization (Baum-Welch), until the gain per value is below `tolerance`.
    pub fn fit(mut self, x: &[f64], tolerance: f64) -> (Self, f64) {
        let mut last = f64::NEG_INFINITY;
        loop {
            let s = self.chain.smooth(&self.log_b(x));
            if s.log_likelihood - last < tolerance * x.len() as f64 {
                return (self, s.log_likelihood);
            }
            last = s.log_likelihood;
            for k in 0..self.mean.len() {
                let weight: f64 = s.states.column(k).sum();
                let sum = |f: &dyn Fn(f64) -> f64| -> f64 {
                    s.states.column(k).zip(x).map(|(p, &x)| p * f(x)).sum()
                };
                let mean = sum(&|x| x) / weight;
                self.mean[k] = mean;
                self.sd[k] = (sum(&|x| (x - mean).powi(2)) / weight).sqrt();
                let out: f64 = s.moves.row(k).iter().sum();
                let row = self.chain.moves.row_mut(k).iter_mut();
                row.zip(s.moves.row(k)).for_each(|(m, c)| *m = c / out);
            }
            self.chain.start = s.states.row(0).to_vec();
        }
    }
}
```

**The Cholesky factor, from gp.rs.** A Gaussian process spends most of its time here. The matrix is worked off in blocks of 64 columns. First the rows of the block itself are finished, then all rows below it, shared between the threads. split\_at\_mut and chunks\_mut hand every thread rows of its own, so the compiler can see that no two threads write to the same place.

```rust
/// The lower triangle L with L Lᵀ = A, from the lower triangle of A. Every thread finishes
/// its own rows, 64 columns at a time. `None` if A is not positive definite.
pub fn cholesky(a: &mut Matrix, threads: usize) -> Option<()> {
    let n = a.cols;
    for first in (0..n).step_by(64) {
        let end = (first + 64).min(n);
        let (done, below) = a.data.split_at_mut(end * n);
        for i in first..end {
            for j in first..=i {
                let (upper, row) = done.split_at_mut(i * n);
                if j < i {
                    let pivot = &upper[j * n..][..n];
                    row[j] = (row[j] - dot(&row[..j], &pivot[..j])) / pivot[j];
                } else {
                    row[i] = (row[i] - dot(&row[..i], &row[..i])).sqrt();
                    if row[i].is_nan() || row[i] <= 0.0 {
                        return None;
                    }
                }
            }
        }
        let done = &*done;
        let rows = (n - end).div_ceil(threads).max(1);
        thread::scope(|scope| {
            for part in below.chunks_mut(rows * n) {
                scope.spawn(move || {
                    for row in part.chunks_exact_mut(n) {
                        for j in first..end {
                            let pivot = &done[j * n..][..n];
                            row[j] = (row[j] - dot(&row[..j], &pivot[..j])) / pivot[j];
                        }
                    }
                });
            }
        });
    }
    Some(())
}
```

**NUTS: nuts.rs.** The sampler of mcmc.py. A model is any type with the trait Target: its size, and a function that returns the log density and writes the gradient. A path is a tree of stretches that are joined two by two; join decides which of their points survives, and whether the path still moves ahead. four\_chains shares the chains between two threads.

```rust
//! The No-U-Turn Sampler (Hoffman and Gelman, 2014; Betancourt, 2017), and two numbers
//! that tell whether its chains can be used.

use crate::{Matrix, Rng, dot};
use std::thread;

/// The logarithm of a density up to a constant; writes the gradient into the second slice.
pub trait Target: Sync {
    fn size(&self) -> usize;
    fn height(&self, x: &[f64], gradient: &mut [f64]) -> f64;
}

/// A place on a path, with its momentum and the gradient there.
#[derive(Clone)]
struct Point {
    x: Vec<f64>,
    p: Vec<f64>,
    g: Vec<f64>,
    height: f64,
}

/// A stretch of a path, and one of its points, drawn with the right probability.
struct Path {
    left: Point,
    right: Point,
    chosen: Point,
    log_weight: f64,
    momentum: Vec<f64>,
    goes_on: bool,
    accept: f64,
    steps: usize,
}

/// The draws of one chain after the warm-up, one row per draw.
pub struct Chain {
    pub draws: Matrix,
    pub broken: usize,
    pub gradients: usize,
}

pub struct Sampler<'a, T> {
    target: &'a T,
    rng: Rng,
    /// One squared length scale per direction.
    scale2: Vec<f64>,
    step: f64,
    gradients: usize,
    diverged: bool,
}

fn log_add(a: f64, b: f64) -> f64 {
    let (low, high) = (a.min(b), a.max(b));
    if low == f64::NEG_INFINITY {
        high
    } else {
        high + (low - high).exp().ln_1p()
    }
}

fn sum(a: &[f64], b: &[f64]) -> Vec<f64> {
    a.iter().zip(b).map(|(a, b)| a + b).collect()
}

impl<'a, T: Target> Sampler<'a, T> {
    pub fn new(target: &'a T, seed: u64) -> Self {
        Self {
            target,
            rng: Rng(seed),
            scale2: vec![1.0; target.size()],
            step: 1.0,
            gradients: 0,
            diverged: false,
        }
    }

    /// One leapfrog step: half a push, a slide, half a push.
    fn advance(&mut self, a: &Point, step: f64) -> Point {
        let mut next = a.clone();
        next.p
            .iter_mut()
            .zip(&a.g)
            .for_each(|(p, g)| *p += 0.5 * step * g);
        for ((x, p), s) in next.x.iter_mut().zip(&next.p).zip(&self.scale2) {
            *x += step * s * p;
        }
        next.height = self.target.height(&next.x, &mut next.g);
        self.gradients += 1;
        let push = next.p.iter_mut().zip(&next.g);
        push.for_each(|(p, g)| *p += 0.5 * step * g);
        next
    }

    fn energy(&self, a: &Point) -> f64 {
        let kinetic = a.p.iter().zip(&self.scale2).map(|(p, s)| s * p * p);
        0.5 * kinetic.sum::<f64>() - a.height
    }

    /// False as soon as the path turns back at one of its ends.
    fn ahead(&self, momentum: &[f64], ends: [&Point; 2]) -> bool {
        ends.iter().all(|end| {
            let along = end.p.iter().zip(&self.scale2).zip(momentum);
            along.map(|((p, s), m)| p * s * m).sum::<f64>() > 0.0
        })
    }

    /// The stretch `a` followed by the newer stretch `b`, on the right or on the left.
    fn join(&mut self, a: Path, b: Path, forward: bool, favour_new: bool) -> Path {
        let total = log_add(a.log_weight, b.log_weight);
        let reference = if favour_new { a.log_weight } else { total };
        let take = self.rng.uniform().ln() < b.log_weight - reference;
        let (accept, steps) = (a.accept + b.accept, a.steps + b.steps);
        let both_go_on = a.goes_on && b.goes_on;
        let (first, second, old_is_first) = if forward { (a, b, true) } else { (b, a, false) };
        let momentum = sum(&first.momentum, &second.momentum);
        let goes_on = both_go_on
            && self.ahead(&momentum, [&first.left, &second.right])
            && self.ahead(
                &sum(&first.momentum, &second.left.p),
                [&first.left, &second.left],
            )
            && self.ahead(
                &sum(&second.momentum, &first.right.p),
                [&first.right, &second.right],
            );
        Path {
            chosen: if take == old_is_first {
                second.chosen
            } else {
                first.chosen
            },
            left: first.left,
            right: second.right,
            log_weight: total,
            momentum,
            goes_on,
            accept,
            steps,
        }
    }

    /// 2^depth new points in one direction.
    fn grow(&mut self, end: &Point, depth: usize, forward: bool, start_energy: f64) -> Path {
        if depth == 0 {
            let point = self.advance(end, if forward { self.step } else { -self.step });
            let loss = self.energy(&point) - start_energy;
            let loss = if loss.is_finite() {
                loss
            } else {
                f64::INFINITY
            };
            self.diverged |= loss > 1000.0;
            return Path {
                left: point.clone(),
                right: point.clone(),
                log_weight: -loss,
                momentum: point.p.clone(),
                goes_on: loss <= 1000.0,
                accept: (-loss).exp().min(1.0),
                steps: 1,
                chosen: point,
            };
        }
        let a = self.grow(end, depth - 1, forward, start_energy);
        if !a.goes_on {
            return a;
        }
        let end = if forward { &a.right } else { &a.left };
        let b = self.grow(&end.clone(), depth - 1, forward, start_energy);
        self.join(a, b, forward, false)
    }

    fn start(&mut self, x: &[f64]) -> Point {
        let mut g = vec![0.0; x.len()];
        let height = self.target.height(x, &mut g);
        let scales = self.scale2.iter();
        let p = scales.map(|s| self.rng.normal() / s.sqrt()).collect();
        let x = x.to_vec();
        Point { x, p, g, height }
    }

    /// The next draw, and the mean acceptance probability on the way.
    fn draw(&mut self, x: &[f64]) -> (Vec<f64>, f64) {
        let start = self.start(x);
        let energy = self.energy(&start);
        self.diverged = false;
        let mut path = Path {
            left: start.clone(),
            right: start.clone(),
            log_weight: 0.0,
            momentum: start.p.clone(),
            goes_on: true,
            accept: 0.0,
            steps: 0,
            chosen: start,
        };
        for depth in 0..10 {
            let forward = self.rng.uniform() < 0.5;
            let end = if forward { &path.right } else { &path.left };
            let new = self.grow(&end.clone(), depth, forward, energy);
            if !new.goes_on {
                path.accept += new.accept;
                path.steps += new.steps;
                break;
            }
            path = self.join(path, new, forward, true);
            if !path.goes_on {
                break;
            }
        }
        (path.chosen.x, path.accept / path.steps as f64)
    }

    /// Doubles or halves the step until about every second one is accepted.
    fn first_step(&mut self, x: &[f64]) {
        let start = self.start(x);
        let energy = self.energy(&start);
        let good = |sampler: &mut Self| {
            let next = sampler.advance(&start, sampler.step);
            sampler.energy(&next) - energy < std::f64::consts::LN_2
        };
        let grow = good(self);
        while good(self) == grow {
            self.step *= if grow { 2.0 } else { 0.5 };
        }
    }

    /// Looks for the step size in every round, and for the length scales in all rounds but
    /// the first and the last.
    fn warm_up(&mut self, mut x: Vec<f64>, rounds: &[usize], wanted: f64) -> Vec<f64> {
        for (number, &length) in rounds.iter().enumerate() {
            self.first_step(&x);
            let (centre, mut error, mut log_mean) = ((10.0 * self.step).ln(), 0.0, 0.0);
            let mut seen = vec![(0.0, 0.0); x.len()];
            for i in 1..=length {
                let (next, accept) = self.draw(&x);
                x = next;
                for ((sum, squares), &x) in seen.iter_mut().zip(&x) {
                    *sum += x;
                    *squares += x * x;
                }
                error += (wanted - accept - error) / (i + 10) as f64;
                let log_step = centre - (i as f64).sqrt() / 0.05 * error;
                log_mean += (i as f64).powf(-0.75) * (log_step - log_mean);
                self.step = log_step.exp();
            }
            self.step = log_mean.exp();
            if number > 0 && number + 1 < rounds.len() {
                let n = length as f64;
                for (scale2, (sum, squares)) in self.scale2.iter_mut().zip(&seen) {
                    let variance = squares / n - (sum / n).powi(2);
                    *scale2 = (n * variance + 5e-3) / (n + 5.0);
                }
            }
        }
        x
    }

    /// The draws after the warm-up, from a start near 0.
    pub fn sample(mut self, draws: usize) -> Chain {
        let size = self.target.size();
        let start = (0..size).map(|_| 0.1 * self.rng.normal()).collect();
        let mut x = self.warm_up(start, &[75, 25, 50, 100, 200, 500, 50], 0.8);
        let (mut kept, mut broken) = (Vec::with_capacity(draws * size), 0);
        self.gradients = 0;
        for _ in 0..draws {
            x = self.draw(&x).0;
            kept.extend_from_slice(&x);
            broken += usize::from(self.diverged);
        }
        Chain {
            draws: Matrix::new(kept, size),
            broken,
            gradients: self.gradients,
        }
    }
}

/// Four chains on two threads.
pub fn four_chains<T: Target>(target: &T, draws: usize, seed: u64) -> Vec<Chain> {
    let run = move |c: u64| Sampler::new(target, 1_000 * seed + c).sample(draws);
    thread::scope(|scope| {
        let pairs = [0, 2].map(|c| scope.spawn(move || [run(c), run(c + 1)]));
        let chains = pairs.into_iter().flat_map(|p| p.join().expect("no panic"));
        chains.collect()
    })
}

/// R-hat and the effective sample size of one number, from its values in several chains.
/// Every chain is cut into two halves first.
pub fn diagnose(chains: &[Vec<f64>]) -> (f64, f64) {
    let half = chains[0].len() / 2;
    let parts = chains
        .iter()
        .flat_map(|c| [&c[..half], &c[c.len() - half..]]);
    let parts: Vec<Vec<f64>> = parts
        .map(|part| {
            let mean = part.iter().sum::<f64>() / half as f64;
            let mut centred: Vec<f64> = part.iter().map(|x| x - mean).collect();
            centred.push(mean);
            centred
        })
        .collect();
    let (m, n) = (parts.len() as f64, half as f64);
    let grand = parts.iter().map(|p| p[half]).sum::<f64>() / m;
    let gaps = parts.iter().map(|p| (p[half] - grand).powi(2));
    let between = gaps.sum::<f64>() / (m - 1.0);
    let covariance = |lag: usize| {
        let sums = parts.iter().map(|p| dot(&p[..half - lag], &p[lag..half]));
        sums.sum::<f64>() / (m * n)
    };
    let within = covariance(0) * n / (n - 1.0);
    let total = covariance(0) + between;
    let rho = |lag: usize| 1.0 - (within - covariance(lag)) / total;
    let (mut tau, mut last) = (-1.0, f64::INFINITY);
    for pair in 0..half / 2 {
        let first = if pair == 0 { 1.0 } else { rho(2 * pair) };
        let sum = first + rho(2 * pair + 1);
        if sum < 0.0 {
            tau += first.max(0.0);
            break;
        }
        last = sum.min(last); // Geyer's rule: positive and falling
        tau += 2.0 * last;
    }
    let draws = m * n;
    let r_hat = (total / within).sqrt();
    (r_hat, draws / tau.max(1.0 / draws.log10()))
}
```

### Tests

Ten tests of the public interface: the alarm of the worked example, with and without the peak; three networks that answer like Python to 10⁻¹²; the three days of the machine and its best path; the model of the geyser; a Cholesky factor that gives its matrix back, and the same one with one thread and with three; the Gaussian process of the concrete, with its evidence and its slope; gradients that are the slopes of their densities; the eight schools, within 0.06 standard deviations of the reference; the effective size of a chain whose correlation is known; and a distribution with the correlation 0.9 that the sampler has to find.

```
running 10 tests
test a_traffic_peak_explains_the_alarm_away ... ok
test cholesky_gives_the_matrix_back ... ok
test gradients_are_slopes ... ok
test networks_match_python ... ok
test the_effective_size_of_correlated_draws ... ok
test eight_schools_match_the_reference_posterior ... ok
test the_geyser_matches_python ... ok
test the_machine_of_the_worked_example ... ok
test the_sampler_finds_a_correlation ... ok
test the_gaussian_process_matches_python ... ok

test result: ok. 10 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.42s
```

### What the Rust runs show

**Networks and chains** give the answers of the Python scripts, in a fraction of their time. Ranges over four runs:

| Task | probmodels-rs | Python |
| --- | --- | --- |
| ALARM, 34 questions | 0.0009–0.0011 s | bayesnet.py, 0.009–0.012 s |
| Andes, 220 questions | 0.37–0.40 s | bayesnet.py, 2.5–2.6 s |
| Filtering a million steps, three states | 0.060–0.066 s | hmmlearn, 0.15–0.17 s |
| Smoothing them | 0.087–0.113 s | hmmlearn, 0.46–0.50 s |
| The best path | 0.047–0.072 s | hmmlearn, 0.06–0.07 s |

The crate bio finds the same best path for the geyser as hmm.rs, and the same log-likelihood, −239.816.

**A good start beats many starts.** Of 20 fits with three states to the stock returns, 19 find the best model, in 0.70–0.72 s for all of them. In forgetting.py only 46% did (Theory, result 2). There, the starts were drawn blindly. Here, the states begin with different spreads and tend to last, as market regimes do.

**Gaussian processes.** The ten settings for 300 samples of concrete are found in 0.29–0.30 s, with the evidence of the Python script. egobox-gp takes 1.9–2.0 s and predicts as well: an error of 0.380 against 0.382 standard deviations. For large matrices, the library behind SciPy stays ahead:

| Rows | 1,000 | 2,000 | 4,000 | 8,000 |
| --- | --- | --- | --- | --- |
| gp.rs, one thread | 0.044–0.060 s | 0.32–0.35 s | 2.4–2.7 s | 23.3–24.7 s |
| gp.rs, two threads | 0.028–0.040 s | 0.18–0.21 s | 1.4–1.7 s | 12.8–13.3 s |
| gp.py, with LAPACK | 0.035–0.041 s | 0.19–0.22 s | 1.16–1.18 s | 6.0–6.9 s |

With 8,000 rows, the matrix fills 512 MB. LAPACK is then twice as fast, because it moves less data between the memory and the processor.

**Sampling.** nuts.rs takes 0.37–0.41 s for four chains of the radon model. That is 3,600 to 4,090 effective draws per second, against 124 to 154 with mcmc.py. nuts-rs reaches 4,210 to 4,770.

**A wrong slope in friedrich.** The fit of this crate follows the slope of the evidence. For its Matérn 5/2 kernel, the slope in the length scale is wrong:

| Distance | 0 | 0.5 | 1 | 2 |
| --- | --- | --- | --- | --- |
| Slope stated by friedrich 0.6.0 | 1.6667 | 1.3977 | 0.7358 | 0.1382 |
| True slope | 0 | 0.2885 | 0.5764 | 0.4167 |

No length scale can change the similarity of a point with itself, so the first number has to be 0. The fit runs away, to a length scale of 949,365, and the error becomes 0.995 standard deviations: the model has learned nothing. With the settings it started from, the error is 0.417. The squared exponential, the exponential and the Matérn 3/2 kernel state the right slopes. A search of its issues on December 22, 2026 found no report of this. A test such as gradients\_are\_slopes finds such a mistake in a second, and every program with a hand-written gradient should have one.

## [L4] Theory and proofs

Seven results about what these methods can promise. Each one comes with an experiment; the scripts are in the [code bundle](code/).

### 1. Exact answers cost as much as the largest table

In general, exact inference in a Bayesian network is NP-hard (Cooper, 1990), and so is every approximation with a guaranteed error (Dagum and Luby, 1993). The reason is short: a network can hold a logical formula. Give every variable of the formula a coin, every clause a variable that is true when the clause is, and add a last variable that is true when all clauses are. Its probability is above 0 exactly if the formula can be satisfied. A fast program for all networks would decide every such formula.

Real networks are rarely that bad. What counts is not the number of variables but the largest table that elimination has to build, and this depends on the order (elimination\_cost.py):

| Network | Variables | Joint states | Largest table, cheapest variable first | Largest table, random order |
| --- | --- | --- | --- | --- |
| ALARM | 37 | 10¹⁶ | 144 | 62,208 |
| Hepar2 | 70 | 10²⁵ | 384 | 10¹³ |
| Hailfinder | 56 | 10³² | 3,267 | 10¹² |
| Andes | 223 | 10⁶⁷ | 10⁵ | 10²⁷ |
| Pigs | 441 | 10²¹⁰ | 10⁶ | 10⁵³ |
| Link | 724 | 10²⁷⁸ | 10⁸ | 10⁹⁸ |

For the largest network, a good order saves ninety powers of ten. But no order helps against a square grid, in which every variable is tied to its four neighbours: n × n variables with two states need a table of about 2ⁿ entries at least. For 30 × 30, taking the cheapest variable first leads to 2⁴⁴. Pictures are such grids, and so exact inference is out of the question for them.

### 2. A hidden chain forgets, for better and for worse

Start two filters on the same day, one of them sure that the market is calm, the other that it is nervous. How long do they disagree?

Without looking at any values there is a simple bound. Let δ = Σ\_j min\_i A\_ij be the part of the moves that does not depend on the state. In every step, with probability δ, both chains can be sent to the same state, and from then on they agree. So the disagreement shrinks at least by the factor 1 − δ with every step. Values that tell something about the state usually speed this up (forgetting.py, total variation distance, means over many starting days):

| Days | 5 | 10 | 20 | 40 | 60 |
| --- | --- | --- | --- | --- | --- |
| Two filters that see the returns | 0.797 | 0.477 | 0.135 | 0.011 | 0.001 |
| The same without returns | 0.912 | 0.824 | 0.659 | 0.406 | 0.245 |

For better: the start hardly matters after two months, and a long sequence can be cut into overlapping pieces that are computed at the same time.

For worse: the chain also forgets how long it has been in a state. The time in a state therefore always follows the geometric distribution p(d) = a^(d−1) (1 − a), where a is the probability of staying. The geyser does not obey:

| Long eruptions in a row | 1 | 2 | 3 | 4 | 5 | more |
| --- | --- | --- | --- | --- | --- | --- |
| Counted | 74 | 13 | 8 | 2 | 5 | 5 |
| Expected by the model | 59.2 | 26.4 | 11.8 | 5.3 | 2.4 | 1.9 |

A chi-squared test gives p = 0.0002. There are too many single long eruptions and too many very long runs. More states or states with a duration of their own can repair this.

The fit depends on its start as well. From 50 random starts, expectation-maximization finds the best three-state model of the stock returns in 46% of the cases, and the best four-state model in 10%. Start several times.

### 3. What the error bars of a Gaussian process promise

**They are a worst case.** Without noise, the standard deviation at x is the largest value that a function can have there if it is 0 at all measured points and has norm 1 in the space of the kernel (12.7).

Proof. In that space, f(x) = ⟨f, k\_x⟩, where k\_x is the kernel seen as a function of its other argument. If f is 0 at the points x\_i, it is perpendicular to every k\_{x\_i}. So only the part r of k\_x that is perpendicular to all of them counts, and f(x) = ⟨f, r⟩ ≤ ‖f‖ ‖r‖ = ‖r‖. For f = r/‖r‖ this is an equality. And ‖r‖² is what is left of k(x, x) after projecting, k(x, x) − k\_\*ᵀK⁻¹k\_\*, the variance of the Gaussian process. ∎

In error\_bars.py the standard deviation is 0.3591. The largest value among 20,000 random functions of norm 1 is 0.3591 too.

**So they are only as honest as the kernel.** Curves are drawn from one kernel, and fitted with another whose length scale, signal and noise are learned. How much of the true curve lies inside the 95% band, and how wide is the band to each side?

| The truth is | Fit Matérn 1/2 | Fit Matérn 3/2 | Fit Matérn 5/2 | Fit squared exponential |
| --- | --- | --- | --- | --- |
| Matérn 1/2 (rough) | 92.7%, ±0.67 | 79.5%, ±0.51 | 75.7%, ±0.48 | 67.3%, ±0.42 |
| Matérn 3/2 | 99.3%, ±0.36 | 92.2%, ±0.22 | 88.8%, ±0.20 | 81.3%, ±0.18 |
| Matérn 5/2 | 99.4%, ±0.32 | 94.3%, ±0.18 | 92.1%, ±0.16 | 86.7%, ±0.14 |
| Squared exponential (smooth) | 99.3%, ±0.27 | 95.1%, ±0.14 | 93.5%, ±0.12 | 91.5%, ±0.11 |

A kernel that is smoother than the truth is overconfident, and a rougher one is cautious. A step or two too rough costs little width. The squared exponential, the default of many programs, is the riskiest choice. In theory too, the posterior closes in on the truth fastest when kernel and truth are equally rough (van der Vaart and van Zanten, 2011).

### 4. How samplers slow down

Take d independent normal unknowns, the easiest case there is. A random step of size σ changes the log density by about −σ²d/2 on average, so the step must shrink like 1/√d or nothing is accepted. To get as far as the width of the distribution then takes about d steps. A leapfrog step of size ε makes an error of order ε² per unknown. These errors have random signs and add up to √d ε², so ε may shrink as slowly as d^(−1/4). dimensions.py counts the evaluations of the density or its gradient per independent draw:

| Unknowns | Random walk | One gradient step at a time (Langevin) | Hamiltonian |
| --- | --- | --- | --- |
| 1 | 4.4 | 1.3 | 2.0 |
| 10 | 33 | 3.5 | 2.6 |
| 100 | 280 | 9.7 | 5.5 |
| 1,000 | 3,129 | 24 | 11 |
| Growth, theory | d | d^(1/3) | d^(1/4) |
| Growth, measured from 100 to 1,000 | d^1.05 | d^0.40 | d^0.29 |

![For 1,000 unknowns, a random walk needs 3,129 evaluations per draw, Hamiltonian steps 11. dimensions.csv from dimensions.py · 1 to 1,000 independent normal unknowns · step sizes as theory recommends](images/6-for-1-000-unknowns-a-random.png)

*dimensions.csv from dimensions.py · 1 to 1,000 independent normal unknowns · step sizes as theory recommends*

The exponents are from Roberts, Gelman and Gilks (1997), Roberts and Rosenthal (1998) and Beskos et al. (2013). The first of these papers is also the source of the rule that a random walk should accept 23% of its steps: here it accepts 23% to 24% from 30 unknowns on. For NUTS on this distribution, Bou-Rabee and Oberdörster (2024) prove a mixing time of order d^(1/4), up to logarithms.

### 5. The highest point is not where the answer is

The density of d independent normal unknowns is highest at 0, but every draw lies at a distance of about √d from it (1.11): there is almost no room near the top. What is more, the highest point moves when the same model is written in another way, while the posterior itself does not.

The radon model shows both. Written with standard normal numbers z for its 85 counties, the density is highest where the spread between the counties is 1.98. The posterior mean of the spread is 0.15. At the highest point the vector z has the length 1.71; in 4,000 draws it was never shorter than 6.6. Written with the county levels themselves, the density has no highest point at all: it grows without limit as the spread goes to 0. Only averages over the posterior are the same in every form.

### 6. Variational inference gets at most one kind of doubt right

Independent factors cannot show a correlation, and derivation 8 says what happens instead: every spread shrinks to that of a conditional distribution. For d unknowns that all have the correlation r (too\_narrow.py, true spread 1):

| Correlation | 2 unknowns | 10 | 1,000 | Limit √(1 − r) |
| --- | --- | --- | --- | --- |
| 0.1 | [0.995](../../part-00-orientation/01-how-to-use-this-series.md) | 0.975 | 0.949 | 0.949 |
| 0.5 | [0.866](../../part-00-orientation/05-the-ml-recipe.md) | 0.742 | 0.707 | 0.707 |
| 0.9 | [0.436](../../part-00-orientation/09-your-workstation.md) | 0.333 | 0.316 | 0.316 |
| 0.99 | 0.141 | 0.105 | 0.100 | 0.100 |

Is there a better divergence? Margossian, Pillaud-Vivien and Saul (2025) prove that there is no perfect one. If the unknowns are correlated, independent factors can match at most one of three things: the variances, the variances with everything else known, or the total volume. KL(q ‖ p), the usual choice, matches the second.

For a posterior with two hills, the same divergence settles on one of them, because it is punished for putting mass where the posterior has none. Turned around, KL(p ‖ q) covers both hills and the empty valley between them.

![One direction of the divergence settles on a single hill, the other fills the valley. too_narrow.csv from too_narrow.py · hills at −2 and 2 with 30% and 70% of the mass](images/7-one-direction-of-the-divergence-settles.png)

*too\_narrow.csv from too\_narrow.py · hills at −2 and 2 with 30% and 70% of the mass*

In the radon model, the means come out right and the spreads too small, most of all for the number that matters most, the spread between the counties:

| Standard deviation of | Sampling | Independent factors |
| --- | --- | --- |
| Overall level | 0.037 | 0.024 |
| Effect of uranium | 0.088 | 0.062 |
| Effect of the first floor | 0.067 | 0.059 |
| Spread between counties | 0.049 | 0.024 |
| Noise | 0.018 | 0.017 |

### 7. With much data, every posterior is normal, right or wrong

If the model is right and has a fixed number of parameters, the posterior approaches a normal distribution around the best parameters, with the covariance of maximum likelihood (1.8), and the prior is forgotten. This is the Bernstein–von Mises theorem. For a share of 10% (normal\_limit.py), the total variation distance to that normal distribution is 0.070 after 100 trials, 0.022 after 1,000 and 0.0022 after 100,000, about 0.7/√n.

If the model is wrong, the posterior becomes just as narrow, around the best wrong parameters (Kleijn and van der Vaart, 2012). Take counts that vary more than a Poisson distribution allows, here with the variance 7.5 and the mean 3, and estimate their mean with a Poisson model. How often does the 95% interval contain the truth?

| Rows | The data are Poisson | The data vary more | … with an interval from the observed variance |
| --- | --- | --- | --- |
| 20 | 94.6% | 78.1% | 91.4% |
| 200 | 95.2% | 79.0% | 94.4% |
| 2,000 | 95.2% | 78.3% | 95.1% |

A hundred times as many rows make the interval ten times narrower and not one bit more honest. The limit, 78.5%, follows from the ratio of the two variances. More data cure ignorance, not a wrong model.

## [L4] At scale and in production

How far do the exact methods reach, which sampler is the fastest, when is a normal distribution enough, and what do you keep when new data arrive every month? Times are ranges over four runs on a machine with two cores.

### Networks and chains: exact and fast

For a network, the largest table counts, not the number of variables. Pigs has 441 variables and answers 438 questions in 0.12–0.14 s (bayesnet.py). Andes has half as many, and its 220 answers take 2.5–2.6 s.

A hidden Markov model costs a time proportional to the length of the sequence. A year of one value per minute has 525,600 steps, and the Rust filter does a million of them in less than 0.1 s. The best path has to remember one number per step and state; filtering alone needs only the last distribution, so it can run for ever on a sensor. A loop over NumPy arrays is the wrong tool for this: hmm.py needs 0.53–0.56 s for 100,000 steps, some 30 times as long per step as hmmlearn.

### Gaussian processes beyond ten thousand rows: gp\_scale.py

An exact Gaussian process keeps a matrix of n² numbers and needs about n³/3 operations. Twice as many rows take up to eight times as long, and choosing the settings repeats this dozens of times: 39–42 s for 2,000 rows. Two ideas lead further. In both, the settings come from a sample:

- **Inducing points** (Titsias, 2009). All rows speak to the new points, but only through m chosen places. The cost falls to n · m².
- **Neighbours** (Vecchia, 1988). Every new point asks only the k rows that are nearest to it, with an exact Gaussian process of its own.

The test predicts the logarithm of the price of 10,000 diamonds from 43,920 others.

![A hundred neighbours beat an exact process with 10,000 rows, in a fifth of the time. gp_scale.csv from runs/gp_points.py · fastest of the four runs · boosting is trained on all rows](images/8-a-hundred-neighbours-beat-an-exact.png)

*gp\_scale.csv from runs/gp\_points.py · fastest of the four runs · boosting is trained on all rows*

Whatever the way, the 95% intervals hold between 94.1% and 96.2% of the new prices. Boosting (12.9) has the smallest error, 0.0831 after 1.4–1.7 s, and no intervals. With this many rows, take a Gaussian process for its intervals or for a smooth function, not for the last bit of accuracy.

### Which sampler? samplers.py, nutpie\_run.py and the two crates

All of them run NUTS on the radon model with its 90 unknowns: four chains, 1,000 steps to warm up and 1,000 draws each. What counts is the effective number of draws of the worst unknown per second:

| Program | Before the first draw | Sampling | Effective draws | Per second |
| --- | --- | --- | --- | --- |
| mcmc.py, NumPy |  | 9.0–11.1 s | 1,380 | 124–154 |
| PyMC | 1.2–1.6 s | 5.5–6.0 s | 1,188 | 199–218 |
| PyMC with NumPyro | in the next column | 5.6–6.2 s | 552 | 90–98 |
| NumPyro | in the next column | 4.0–4.5 s | 1,340 | 297–335 |
| BlackJAX | 3.2–3.6 s | 0.54–0.55 s | 1,120 | 2,020–2,080 |
| nutpie | 3.4–3.9 s | 0.24–0.27 s | 610 | 2,240–2,500 |
| probmodels-rs |  | 0.37–0.41 s | 1,490 | 3,600–4,090 |
| nuts-rs |  | 0.11–0.13 s | 543 | 4,210–4,770 |

- **For a small model, preparing takes longer than sampling.** PyMC, JAX and nutpie first translate the model into machine code. If you fit the same model a thousand times, translate it once and pass in new data.
- **Effective draws count, not draws.** nuts-rs takes 8.3 gradients per draw and nuts.rs 14.8. Its draws are worth less and cost less, and in the end it is a little ahead.
- **Check that the parts fit together.** PyMC 6.5.1 cannot hand a model to BlackJAX 1.6 or newer, a known problem (issue 8367), so BlackJAX got the density itself.

### Many rows: a normal distribution will do (many\_rows.py)

Will the flight arrive at least 15 minutes late? A logistic regression with 27 weights learns from 100 to 30,000 flights and forecasts 50,000 others. Three ways to use its posterior: only the best weights, the average over a normal distribution around them (Laplace’s method), and the average over draws from NUTS. The table gives the log loss:

| Flights | Best weights | Normal, averaged | Sampled, averaged | Time, normal | Time, sampled |
| --- | --- | --- | --- | --- | --- |
| 100 | 0.5837 | 0.5690 | 0.5777 | 0.001–0.002 s | 0.8–0.9 s |
| 300 | 0.5423 | 0.5410 | 0.5415 | 0.001 s | 1.7–1.8 s |
| 1,000 | 0.5397 | 0.5390 | 0.5396 | 0.001–0.002 s | 3.5–3.6 s |
| 10,000 | 0.5291 | 0.5291 | 0.5291 | 0.012–0.013 s | 29–30 s |
| 30,000 | 0.5280 | 0.5280 | 0.5280 | 0.039–0.042 s | 90–99 s |

With 100 flights, nothing beats the plain share of late flights, 0.5566; averaging only limits the damage. With 10,000 the three agree, and the normal distribution takes a two-thousandth of the time. For the median weight, its centre is off by 0.03 to 0.06 standard deviations, and its spread by 2% at most. This is result 7 of the theory at work. It needs many rows for every unknown. In the radon model, where every county brings an unknown of its own, more rows do not help if they come from new counties.

### New data every month: updating.py

Yesterday’s posterior is today’s prior. If it is kept as a normal distribution, the 27 weights need a mean and a covariance, 756 numbers, and the flights themselves can be deleted. After twelve monthly updates with 327,346 flights, the weights differ from those of one fit to all flights by 0.20 standard deviations in the median and by 1.18 at most. Every update replaces the posterior by a normal distribution, and these small errors add up.

Should the past fade? Before each update, the old precision can be multiplied by a number below 1. The log loss of the forecasts for the next month:

| What still counts of the past | Mean over the months | Worst month |
| --- | --- | --- |
| January only, never updated | 0.5503 | 0.6749 |
| Everything | 0.5352 | 0.6513 |
| 7/10 a month | 0.5361 | 0.6734 |
| 1/10 a month | 0.5406 | 0.6973 |

Updating pays, forgetting does not, at least for these flights. Where habits change, it may be the other way round. The table costs little: make it for your own data, and make it again every year.

## [L5] Architecture and trade-offs

A probabilistic model hands over a distribution, not an answer. Somebody has to turn it into a decision, and something has to keep it fresh. Both usually take more work than the fit.

### Do you need one at all?

Ask which decision would come out differently if the answer had a width. If there is none, take something simpler.

| What you want | Often enough |
| --- | --- |
| One number for every row of a large table | Boosting (12.9) or a linear model |
| A probability per row, and many rows | Any classifier, calibrated on held-out rows (12.4) |
| An interval per row, and many rows | Two quantile models, widened until they hold as many held-out rows as promised (conformal prediction) |
| The mean of one large group | The mean with its standard error (1.8) |
| To compare many small groups, to see hidden states, to plan expensive trials, to weigh causes against each other, or to use what experts know | A probabilistic model |

### Which model?

| Situation | Choose | Why |
| --- | --- | --- |
| Some dozens of variables, and people know what depends on what: diagnosis, reliability | A Bayesian network | Any variable can be asked, given any others, and every answer can be traced |
| A sequence with a state that nobody sees | A hidden Markov model | Exact, in a time proportional to the length |
| A smooth function with up to a few thousand measurements, or with expensive ones | A Gaussian process | Honest widths where data are few, and a rule for the next trial |
| Many groups with few rows each | A model with partial pooling, sampled | Small groups learn from the others |
| A story of your own: doses, demand, wear | A program in PyMC, NumPyro or Stan | You write the story, and the sampler does the rest |
| A simulator without a formula for its probabilities | A network trained on its runs (Frontier) | Runs are all it needs |

### How to compute it?

| Way | What you get | What it costs | Choose it when |
| --- | --- | --- | --- |
| Exact sums and linear algebra | The answer | Grows with the largest table, or with n³ | Always, if the model allows it |
| NUTS | The answer, up to an error that can be measured | Thousands of gradients | There are up to some thousand unknowns: the standard |
| A normal distribution around the best parameters | Nearly the answer, if rows are many and unknowns few | One fit | There is much data (At scale) |
| Independent factors | Good means, and widths that are too small | Some hundred gradients | Only the means matter |
| A trained network | As good as its training | A long training, then milliseconds | The same model is asked thousands of times |

### Which library?

| Need | Python | Rust |
| --- | --- | --- |
| Bayesian networks | pgmpy, for now with Python 3.14 | net.rs of this chapter |
| Hidden Markov models | hmmlearn; hmm.py for observations it does not know | bio, or hmm.rs |
| Gaussian processes | scikit-learn up to a few thousand rows, GPyTorch beyond | egobox-gp, or gp.rs |
| A model of your own | PyMC, with nutpie or NumPyro behind it when it takes too long | nuts-rs, with the density and its gradient written by hand |

### Decisions around the model

- **Who owns the priors?** With little data they decide the answer, so they are assumptions of the business and not settings of a program. Write each one down with its reason, keep it in version control, and have it signed by somebody who knows the subject.
- **Keep the draws, not only the means.** From draws you can answer questions that nobody has asked yet: how likely is it that shop A beats shop B? 4,000 draws of the 90 numbers of the radon model take 2.9 MB. For a million customers they would take 32 GB per number, so keep a mean and a spread there, or 200 draws: they fix a mean to within 7% of a standard deviation.
- **Fit at night, answer by day.** Sampling belongs into a batch job. The service reads draws, or a table made from them. If an answer must follow new data within milliseconds, choose a model with an exact update: a filter, a network, or a pair such as Beta and binomial (1.8).
- **Keep the decision outside the model.** The posterior says what is plausible, the costs say what to do. If a missing part costs nine times as much as a spare one, the right stock is the 90% quantile of the demand, not its mean. That rule is a separate piece of code with an owner of its own.
- **Partial pooling has losers.** It lowers the average error by pulling small groups towards the middle, the bad ones too. A small clinic with a real problem looks harmless for longer. Decide with the people concerned whether that is acceptable, and show the probability of a problem instead of a rank (exercise 13).
- **How often to fit again?** Updating with new data forgets nothing, not even what is no longer true. Decide how fast old data may fade, and test it on forecasts (At scale).

### Running it

- **A gate before every release.** A nightly fit goes live only if R̂, the effective sample sizes and the divergences pass, if the answers have not jumped without a reason, and if a simulated data set still looks like the real one. Otherwise yesterday’s posterior stays (exercise 15).
- **Test the program on invented data.** Draw parameters from the prior, simulate, fit, and look: the 80% intervals must hold the true values in about 80% of the cases (Talts et al., 2018; exercise 16). This finds mistakes in the model code that no diagnostic of a chain can see.
- **Watch the coverage.** Of the outcomes that arrive, 80% should fall inside yesterday’s 80% intervals. Few models have an alarm that needs so little tuning.
- **Watch the gradients per draw.** When the data drift into a shape with a narrow neck, the time of a fit can multiply overnight, long before the answers look odd.
- **Save** the model code, the priors, the version of the data, the seeds, the versions of the libraries, the draws and the results of the checks.

## [L6] Frontier

Five questions are open and busy: whether a sampler can find its own step on the way, whether inference can be learned once for all data sets, what a language model believes while it reads, how large an exact Gaussian process can get, and who writes the models. Several results below are preprints of 2026; treat their numbers as claims of their authors.

### A step that adapts on the way

NUTS uses one step size for the whole landscape. In a funnel, that step is too coarse for the neck and too fine for the rest. WALNUTS (Bou-Rabee, Carpenter, Kleppe and Liu, 2026) decides anew on every stretch of the path: it halves the step until the energy holds, in a way that keeps the posterior exactly right. Since October 2026 it is part of nuts-rs (0.19.1). Here are the eight schools of practice 5 once more, with four chains of 10,000 draws each (probmodels-ext):

| Form of the model, sampler | Paths that broke off | Gradients per draw | Draws with τ below 0.26 (true: 5%) | R̂ | Effective size of log τ |
| --- | --- | --- | --- | --- | --- |
| Centred, NUTS | 200 | 11.3 | 17.9% | 1.723 | 6 |
| Centred, WALNUTS | 99 | 43.5 | 5.3% | 1.010 | 304 |
| Not centred, NUTS | 29 | 6.6 | 5.0% | 1.000 | 15,087 |
| Not centred, WALNUTS | 0 | 8.7 | 4.9% | 1.000 | 15,787 |

The first line is worth six independent draws, so its 17.9% means nothing. The new sampler enters the neck and finds the right share. But writing the model in the other form gives fifty times as many effective draws for a fifth of the gradients. A good sampler forgives a bad form. It does not replace a good one.

### Inference that is learned

A sampler starts from nothing with every data set. A network can learn the whole way from data to posterior instead: draw parameters from the prior, simulate data from them, and train the network to state the parameters with the right amount of doubt. Afterwards an answer takes milliseconds. This **simulation-based inference** needs no formula for the probabilities, only a simulator, and is used from particle physics to epidemiology (Cranmer, Brehmer and Louppe, 2020). Its weak spot is data unlike anything simulated, because the network answers all the same. One remedy lets it learn from real data without labels too: prior times likelihood, divided by the posterior, must give the same evidence for every value of the parameters, and deviations are punished (Mishra et al., 2026).

TabPFN carries the idea over to tables. A transformer is trained on many invented tables. Then it reads a table and the new rows together, and returns a distribution for each new row in a single pass (Müller et al., 2022; Hollmann et al., 2025). On data sets with up to 10,000 rows, its authors report better classifications after 2.8 seconds than from the strongest competitors after four hours of tuning. TabPFN-3 (May 2026) is said to beat boosting that was tuned for eight hours, on tables with up to one million rows and 200 features.

The prior of such a network is the program that invented its tables. You cannot read it like a formula, so check the coverage of its answers on your own data. This chapter has no run of its own: the weights were out of reach for the machine that ran its programs.

### What a language model believes while it reads

Train a transformer to continue sequences from a hidden Markov model. To do that well, it has to keep track of the hidden state, as the filter of this chapter does. Shai et al. (2024) found that it does: the probabilities of the states can be read from its activations with a linear map, and they draw the same figure, often a fractal, that the true filter draws. Exercise 17 shows the effect in small.

Balcells et al. (2026) show sequences from 40 hidden Markov models to six open language models that were not trained for this. The belief appears in their activations as well, with an R² of 0.83 to 0.99 where it is clearest, and changing it there changes the predictions accordingly. The simplest model of this chapter has become a measuring instrument for the largest.

### Exact curves over millions of points

The Gaussian processes of this chapter end at some ten thousand rows, or approximate (At scale). Gyger, Furrer and Sigrist (2026) join the two usual approximations: inducing points for the large outline, neighbours for what is left. gp2Scale (Noack et al., 2026) stays exact. Its kernels are 0 for pairs that have nothing to do with each other, and learn which ones these are, so almost the whole covariance matrix consists of zeros. The authors report more than ten million points.

### Who writes the model?

Language models do more and more of it:

- **From a description to a program.** RefineStat (Kanda, Ugare and Misailovic, 2026) holds small language models to valid distributions and parameters. If the diagnostics fail, it has them write the prior or the likelihood anew.
- **Improvement in a loop.** With AutoStan (Dürr, 2026), an agent writes a Stan model, runs it, and keeps a change if held-out data are predicted better and the sampler does not complain. On five data sets it arrived at partial pooling, robust noise and other ideas of this chapter without being told.
- **Translation.** Alchemize, from the PyMC project, has a language model carry a PyMC program over to another language, and repeat until the log density and its gradient agree.

The checks of this chapter make this possible, since an agent can only improve what it can measure. They do not say whether the story is true. That still takes somebody who knows the subject.

### Open questions

- Can an approximation come with a proof of how wrong it is, for less than the price of sampling?
- How do you read, and choose, the prior of a network that was trained on invented tables?
- How do you notice that a model is wrong in a way that matters for the decision?
- Do language models hold such beliefs about the world they talk about, or only about short sequences?

## Summary

### Key results

- A probabilistic model tells how the data could have come about, and Bayes’ rule turns the story around. Everything unknown gets a distribution, so a decision can weigh what is known against what is not.
- Networks, hidden Markov models and Gaussian processes have exact answers. The price is the largest table, or n³. For other models there are sampling and variational inference.
- Filtering knows the past, smoothing the future as well. A test of a trading rule on smoothed states measures the future.
- A Gaussian process gives every point a mean and an error bar. The error bar is as honest as the kernel, and with few data the settings are uncertain too.
- Partial pooling lets small groups learn from the others. In both examples it beat judging each group alone and treating all groups alike.
- A sampler always returns numbers. Several scattered starts, R̂, the effective sample size, divergences and simulated data show most failures, but no check sees a hill that no chain has visited.
- Write models with groups so that no narrow neck arises: effect = mean + spread · standard normal number.
- A random walk pays for every unknown, Hamiltonian Monte Carlo only for the fourth root of their number.
- Independent factors find good means and report too little doubt, and no other divergence repairs everything at once.
- With many rows for every unknown, the posterior is nearly normal and one fit replaces sampling. That holds for wrong models too, and makes them sure of themselves.

### Numbers from this chapter

| Result | Value | Source |
| --- | --- | --- |
| P(bug \| alarm), and with a traffic peak | 0.503 and 0.260 | worked\_example.py |
| 18 batters, error of the forecast | 0.0690 each on his own, 0.0397 all the same, 0.0384 with partial pooling | small\_groups.py |
| Radon in 919 houses left out in turn | 0.777 with each county on its own, 0.741 with partial pooling and uranium | small\_groups.py |
| Holding an index unless the state is nervous, return to spread | 1.99 with smoothed states, 0.08 with the evening before, 0.78 without any rule | hidden\_states.py |
| Strength of concrete from 100 samples, error | 7.24 MPa with a Gaussian process, 7.72 with boosting | small\_tables.py |
| 95% intervals with 50 samples | 83.9% inside with the best settings, 94.2% averaged over settings | small\_tables.py |
| 40 guided trials | As good as 154 at random | tuning.py |
| Eight schools written directly | 270 of 8,000 paths broke off; no draw in the neck that holds 5% | did\_it\_work.py |
| Two hills, all chains started in one | R̂ = 1.00, and 30% of the posterior missing | did\_it\_work.py |
| ALARM, 37 variables, largest table | 144 in a good order, 62,208 in a random one | elimination\_cost.py |
| Two filters that start in different states | Distance 0.477 after 10 days, 0.001 after 60 | forgetting.py |
| 95% bands from a kernel that is too smooth | 67.3% of a rough curve inside | error\_bars.py |
| One independent draw of 1,000 unknowns | 3,129 evaluations with a random walk, 11 with Hamiltonian steps | dimensions.py |
| Standard deviation of the spread between counties | 0.049 by sampling, 0.024 with independent factors | too\_narrow.py |
| Poisson model for counts that vary more | 95% intervals hold the truth in 78.1% with 20 rows, 78.3% with 2,000 | normal\_limit.py |
| Prices of diamonds from 43,920 others | 100 neighbours 0.0869 in 5.0–5.7 s, exact with 10,000 rows 0.0905 in 28–29 s | gp\_scale.py |
| 10,000 flights, 27 weights | Normal approximation 0.012–0.013 s, sampling 29–30 s, the same log loss | many\_rows.py |
| Radon model, effective draws per second | mcmc.py 124–154, nutpie 2,240–2,500, nuts-rs 4,210–4,770 | samplers.py, probmodels-ext |
| Forecasts of a filter learned from data | Log loss 0.5199, against 0.5196 for the true filter | exercises\_check.py |

### Formula sheet

| Concept | Formula |
| --- | --- |
| Posterior | p(z \| x) = p(x, z)/p(x) |
| Bayesian network | p(x₁, …, x\_m) = Π\_j p(x\_j \| parents of x\_j) |
| Forward step | α\_t(j) = p(x\_t \| s\_t = j) Σ\_i α\_{t−1}(i) A\_ij |
| Best path | The same with max in place of the sum |
| Time in a state | p(d) = a^(d−1) (1 − a), mean 1/(1 − a) |
| Gaussian process, C = K + σ²I | mean k\_\*ᵀC⁻¹y, variance k(x, x) − k\_\*ᵀC⁻¹k\_\* |
| Evidence | ln p(y) = −½ yᵀC⁻¹y − ½ ln\|C\| − (n/2) ln 2π |
| Slope of the evidence | ½ tr\[(ααᵀ − C⁻¹) ∂C/∂θ\], α = C⁻¹y |
| Expected improvement | s\[γΦ(γ) + φ(γ)\], γ = (f\* − μ)/s |
| Metropolis | Accept with min(1, p(x, z′)/p(x, z)) |
| Energy | H(z, p) = −ln p(x, z) + ½ pᵀM⁻¹p |
| Leapfrog step | p ← p + (ε/2) ∇ln p(x, z); z ← z + εM⁻¹p; p ← p + (ε/2) ∇ln p(x, z) |
| Work per independent draw | d for a random walk, d^(1/3) for Langevin, d^(1/4) for Hamiltonian steps |
| Effective sample size of N draws | N/(1 + 2 Σ\_t ρ\_t), with the correlations ρ\_t at the distance t |
| Evidence lower bound | E\_q\[ln p(x, z) − ln q(z)\] = ln p(x) − KL(q ‖ posterior) |
| Independent factors for a normal posterior | Variances 1/Λ\_jj, Λ = Σ⁻¹ |
| Normal limit | Centre: the best parameters; covariance: (−∇² ln p)⁻¹ there |

### Glossary

| Term | Meaning |
| --- | --- |
| Prior, posterior | The distribution of the unknowns before and after seeing the data |
| Evidence | The probability of the data under the whole model |
| Collider | A common effect of two causes; once it is known, the causes compete |
| Variable elimination | Summing out the variables one at a time, with small tables |
| Filtering, smoothing | The hidden state given the past, or given all values |
| Length scale | How far a feature has to move before the function changes |
| Expected improvement | What the next trial can be expected to gain |
| Partial pooling | Estimating groups together, with a spread between them that is learned |
| Shrinkage | The pull of an estimate towards the middle of all groups |
| Effective sample size | How many independent draws the correlated ones are worth |
| Divergence of a sampler | A path that broke off because the step was too coarse |
| Funnel | A posterior with a narrow neck, where the spread between groups is small |
| Centred, not centred | Writing the effects directly, or as mean plus spread times a standard normal number |
| Mean field | An approximation with one independent factor per unknown |
| k̂ | How heavy the tail of the weights is when draws from an approximation are weighted |
| Coverage | How often intervals contain the truth |
| Simulation-based inference | Learning the way from data to posterior from simulated pairs |

### Cheat sheet

| Situation | What to do |
| --- | --- |
| Causes and symptoms, structure known | Bayesian network; eliminate the cheapest variable first |
| A decision today from a hidden state | Filter or predict, never smooth |
| How many hidden states? | Compare forecasts on later data, not the fit |
| Fewer than some hundred rows, smooth problem | Gaussian process, one length scale per feature, sensible transformations first |
| Very few rows and honest intervals | Average over the settings |
| A trial costs hours | Some random trials, then expected improvement |
| Groups of very different sizes | Partial pooling, not centred where groups are small |
| Paths break off | Write the model in the other form first, take smaller steps second |
| R̂ above 1.01 | Look at the chains: too short, or in different hills? |
| Sampling takes too long | A compiled sampler; with many rows a normal approximation; variational inference if only means matter |
| Any approximation | Test the coverage on simulated data |
| After the launch | Watch how many outcomes fall inside the 80% intervals |

## Exercises

Eighteen exercises, three per level. The numbers in the answer sketches are printed by exercises\_check.py in the [code bundle](code/).

**L1: concepts**

1. Which model fits each task, and why? (a) Which of 40 possible faults explains the symptoms of a wind turbine? (b) When did a machine wear out, judging by the noise it makes every minute? (c) The soil was sampled at 60 places. How much phosphorus is there in between? (d) Which of 500 drivers are late more often than others, when some of them have made only ten trips?
2. Two forecasts for tomorrow’s orders, each with an interval of 90%. A says 900 to 1,100, B says 600 to 1,500. Which one is better?
3. A friend is late, and it is raining. Explain with this example how knowing one cause takes weight off another. Then find an effect whose causes do not compete.

**L2: computing**

4. The alarm of the worked example, but on release days, when a bug has the probability 0.3. Compute P(bug | alarm), and the same with a traffic peak.
5. The machine of the worked example makes a good part on the fourth day. How probable was that? How probable is it now that the machine was worn on each of the four days?
6. Repeat the curve through two points with noise of variance 0.25 in both measurements.

**L3: deriving and building**

7. The network asia links a trip to Asia, smoking, three diseases and their signs. Compute P(lung cancer | trip, abnormal x-ray, short breath) by elimination. Then estimate it from 10,000 samples in two ways: keep only the samples that agree with what was seen, or fix what was seen and weight every sample by its probability. Compare the errors.
8. In the motorcycle data, a dummy’s head is accelerated in a crash, and the noise changes on the way. Fit a Gaussian process with one noise level and check the 95% intervals before and after 14 milliseconds. Then let the noise change with time.
9. Remove 60 of the 299 eruptions of the geyser. How does a hidden Markov model handle the gaps, and how often does it name the missing ones correctly?

**L4: proving and estimating**

10. Show that elimination in a chain of variables with K states needs no table with more than K² entries, and in a ring none with more than K³.
11. A posterior is normal with the covariance Σ. How much evidence do independent factors lose? Compute it for the correlation 0.9 and 2, 10 and 100 unknowns.
12. A model has 10,000 unknowns. Its density takes 1 ms and its gradient 3 ms. Estimate from the table in Theory, result 4, how long 1,000 independent draws take with a random walk and with Hamiltonian steps.

**L5: designing**

13. A health authority wants to publish a ranking of 200 clinics by their rate of complications. Some treat 30 patients a year, others 3,000. What do you propose?
14. A training run costs 2,000 dollars and has eight settings, and you may pay for 40 runs. Plan the search.
15. A model of the demand on 40,000 shelves is fitted again every night. Which checks have to pass before the new posterior goes live, and what happens if one fails?

**L6: researching**

16. Test an approximation without knowing the truth: draw 300 data sets of eight schools from the prior, compute 80% intervals by sampling and with independent normal factors, and count how often the true value lies outside.
17. Can a model that has never heard of hidden states learn to filter? Let the machine of the worked example make 100,000 parts, and predict the next one from the last 1, 2, 5 and 10 with logistic regression. Compare it with the true filter.
18. Does the evidence choose the kernel that predicts best? Try four kernels on 200 samples of concrete, ten times.

### Answer sketches

**1.** (a) A Bayesian network: engineers know which fault causes which symptom. (b) A hidden Markov model: a state that nobody sees, and its traces over time. (c) A Gaussian process with the coordinates as inputs, known in geology as kriging. (d) Partial pooling: ten trips say little, and the other drivers say how much to trust them.

**2.** One day cannot tell. Over many days, intervals of 90% must hold the truth nine times out of ten. Among the forecasts that do, the narrower one is better. A narrow interval alone proves nothing: in practice 3, those of the best settings held 84% instead of 95%.

**3.** The rain explains the delay, so it becomes less likely that the friend has forgotten you. Causes do not compete when the effect needs both of them. Bread that has risen speaks for fresh yeast and for a warm kitchen, and neither takes anything away from the other.

**4.** The four products are now 0.028, 0.042, 0.216 and 0.057. P(bug | alarm) = 0.273/0.343 = 0.796, and with a peak 0.057/0.099 = 0.576. The same alarm means more when bugs are common.

**5.** The machine is worn on day 4 with the probability 0.594 before the part is seen, so a good part had the probability 0.406 · 0.9 + 0.594 · 0.4 = 0.603. Afterwards it is 0.394. Given all four days: 0.394, 0.752, 0.752 and 0.394. The symmetry is no accident. Good, bad, bad, good reads the same backwards, and so does a chain of two states that has been running for long.

**6.** The diagonal grows to 1.25, so both weights are 0.5/1.3125 = 0.381. The mean is 1.143 and the standard deviation √(1 − 0.381) = 0.787. Noise pulls the answer towards 0 and leaves more doubt.

**7.** 0.4443. Only 0.1% of the samples agree with what was seen, about ten of 10,000, and the error is 0.182. The weighted samples all count, and the error is 0.013. To get as far by keeping and throwing away takes 200 times as many samples.

**8.** With one noise level, every interval is about 48 g wide to each side. Before 14 ms, where almost nothing happens, all 21 points lie inside, and after it 93%. The total looks perfect and is wrong twice. A second Gaussian process, fitted to the logarithm of the squared errors, gives ±9 g before and ±52 g after, with 100% and 96% inside.

**9.** Give every state the same probability for a missing value, that is, set its row of log\_b to 0. The passes then sum over it. In 20 repetitions, 82.8% of the missing eruptions are named correctly. Always saying “long” reaches 65.8%.

**10.** Start at an end of the chain. The first variable shares a table with one neighbour only, so the product has K² entries, and after summing it out the chain is shorter by one. In a ring every variable has two neighbours, so the first product has K³ entries and leaves a smaller ring. For three states the program finds 9 and 27.

**11.** With Λ = Σ⁻¹, the best factors have the variances 1/Λ\_jj, and KL(q ‖ p) = ½(Σ\_j ln Λ\_jj + ln|Σ|). That gives 0.830, 1.735 and 2.900 nats. The bound falls short by exactly this amount, and vi.py finds the same 1.735 for 10 unknowns.

**12.** The random walk needs ten times the 3,129 evaluations of 1,000 unknowns, so 1,000 draws take 8.7 hours. The Hamiltonian steps grow by 10^(1/4) to 19 gradients, and 1,000 draws take 58 seconds.

**13.** No ranking. Fit a model with partial pooling that takes the age and the illness of the patients into account. Publish an interval for every clinic, and the probability that its rate exceeds a limit that was fixed beforehand. Say openly that a small clinic with a problem shows up later, and add up several years for it. Before the first publication, check on past years that the intervals hold the rates of the following year.

**15.** R̂ below 1.01 and an effective sample size above 400 for everything that is served; hardly any divergences; about 80% of yesterday’s sales inside the 80% intervals; the usual number of rows; no jump of the forecasts beyond what the last months have shown; and a fit that ends in time. If one check fails, yesterday’s posterior stays, somebody is told which number failed, and after a few days a simple forecast takes over, such as the mean of the last four weeks.

**16.** With sampling, 21% of the true means and 19% of the true spreads lie outside, close to the 20% that were promised. With independent normal factors it is 27% and 39%. No reference posterior was needed for this, only the model itself.

**17.** Nearly. The log loss is 0.5349 for the share of bad parts, 0.5228 with the last part, 0.5202 with two, 0.5199 with five and with ten, and 0.5196 for the filter that knows the machine. Five parts are enough because the chain forgets (Theory, result 2). Large networks do the same with much richer chains (Frontier).

**18.** Not here. The evidence prefers Matérn 3/2 (−89.2), followed by 5/2 (−91.8), the squared exponential (−96.2) and 1/2 (−99.2). New samples are predicted best by 1/2 (−0.407), then 3/2 (−0.435), 5/2 (−0.442) and the squared exponential (−0.460). Within a data set, the two orders have a rank correlation of 0.12 on average. The evidence is the product of the forecasts of every value from the ones before it, so it also counts the early ones, made from hardly any data. To choose by forecasts, use held-out data.

### Unsolved exercises

Exercise 14 has no sketch; practice 4 and the architecture section name the parts of an answer. Three more to try: give the states of hmm.rs a duration of their own and see whether the runs of the geyser come out right; replace the fixed step of nuts.rs by one that is halved where the error is large (Frontier); and take a table with many small groups from your own work and compare the three forecasts of practice 1 on the next month.

## Interview questions

Typical questions by level, with the points a strong answer makes.

### L2: junior

**What is the difference between a prior, a likelihood and a posterior?** The prior says how plausible every value of the unknowns is before the data. The likelihood says how probable the data are for each of these values. Multiply the two, divide by the sum over all values, and you have the posterior. In this chapter, a bug goes from 10% to 50% when the alarm rings, and back to 26% when a traffic peak turns out to explain the alarm as well.

**What is a hidden Markov model, and what can you ask it?** A state that nobody sees moves with fixed probabilities, and every state shows a value with a distribution of its own. You can ask where the chain is now (filtering), where it was at any time given all values (smoothing), which whole path is the most probable (Viterbi), and which parameters fit best (Baum–Welch). Each pass takes a time proportional to the length times the square of the number of states.

**What does a Gaussian process give you that boosting does not?** For every new point a mean and a standard deviation that grows where data are missing. That helps with small tables and expensive measurements, and it lets you choose the next experiment. It costs n³ operations, and it needs a kernel that fits the problem. On the concrete data, it was better than boosting with 50 or 100 samples and worse from about 400 on.

### L3: mid-level

**Filtering or smoothing: does it matter which one a backtest uses?** It decides everything. Smoothed states have seen the future. In this chapter’s example, a rule for holding a stock index had a ratio of return to spread of 1.99 with smoothed states, 1.08 with states known at the close, and 0.08 with what could be known the evening before. Always holding gave 0.78.

**How do you know that a Markov chain has converged?** I never know, I can only fail to find a problem. I run four chains from scattered starts and look at R̂ (below 1.01), the effective sample size in the middle and in the tails (above 400) and the divergences (none). Then I simulate from the fitted model and compare with the data. If all chains start in the same hill, they can agree perfectly and miss the other one.

**500 shops have conversion rates, and some had ten visitors. How do you compare them?** Not by the raw rates, because the best and the worst will be the shops with the fewest visitors. I let every shop have its own rate, drawn from a common distribution whose spread is learned. Small shops are pulled to the middle, large ones speak for themselves. I report intervals and the probability of being above a limit. For 18 baseball players, this cut the error of the forecast from 0.069 to 0.038.

**What is the evidence lower bound?** The mean of ln p(x, z) − ln q(z) over the approximation q. It equals the log evidence minus KL(q ‖ posterior), so making it larger brings q closer to the posterior, and the evidence itself is not needed. This direction of the divergence punishes q for being where the posterior is not. That is why the approximation comes out too narrow.

### L4: senior

**Why does a random walk fail with many unknowns, and why does Hamiltonian Monte Carlo do better?** The step of the walk must shrink like 1/√d, and since it has no direction, it needs about d steps for one independent draw. Hamiltonian Monte Carlo follows the gradient over long distances, and its errors partly cancel, so its cost grows like d^(1/4). With 1,000 normal unknowns I measured 3,129 evaluations per draw against 11.

**Your sampler reports 270 divergences. What do you do?** I look where they happen. If they gather where a spread between groups is small, it is a funnel. Then I write the effects as mean plus spread times a standard normal number, and look again. Smaller steps come second: in the example they cost four times as many gradients and still missed most of the neck. I do not ignore the warning, because the share of draws in the neck was 0% instead of 5%.

**What do the error bars of a Gaussian process guarantee?** Only as much as the kernel. For all functions that fit the kernel, they are the worst case. If the truth is rougher than the kernel, they are too narrow: in simulations, 95% bands of the squared exponential held 67% of a rough curve. With few data, the settings are uncertain as well, and averaging over them repaired the coverage from 84% to 94%. I check the coverage on held-out data before anyone relies on it.

**When is variational inference good enough?** When only means matter, or when the result can be tested. The k̂ of the weights p/q says whether weighted draws can be trusted. Better still, I simulate data sets from the prior and count how often the intervals hold the truth. For the spread between groups, the usual independent factors failed that test: 39% outside instead of 20%.

### L5: staff and principal

**The product team wants an interval on every price forecast. What do you propose?** First I ask which decision reads the interval. With millions of rows, I would keep the present model, add two quantile models and widen them until held-out rows are covered as promised. A probabilistic model pays where groups are small, or where doubt has to travel through several steps. In both cases somebody must own the coverage: it goes on the dashboard, split by segment, because a perfect average can hide two wrong halves.

**Every night, a model is sampled for six hours, and the data grow fast. What now?** Cheap changes that keep the answer come first: another way of writing the model, and a compiled sampler. Then I ask what has to be fitted every night. With much data the posterior is nearly normal, so yesterday’s posterior can be the prior of today: in the example with flights, 756 numbers replaced 327,346 rows. Approximations come last, tested against a full run on a part of the data. And I would find out whether anybody needs the result every night.

**A dashboard is to show “the ten worst clinics”. What are your concerns?** Without pooling, the list shows the smallest clinics. With pooling, a small clinic with a real problem is hidden for longer. Ranks jump from year to year even when nothing has changed. I would show intervals and the probability of exceeding a limit that was fixed beforehand, account for how ill the patients are, test the model on past years, and settle with the clinics who reads the numbers and what follows from them.

## Further reading

One recommendation per need, then everything else this chapter cites. Entries with a linked DOI were checked in PubMed.

| Source | Why read it | Level |
| --- | --- | --- |
| Ghahramani, “Probabilistic machine learning and artificial intelligence”, Nature 521:452–459, 2015, [DOI](https://doi.org/10.1038/nature14541) | The idea and its uses in eight pages | L1 |
| McElreath, *Statistical Rethinking*, second edition, CRC Press, 2020 | A first course that starts with counting and ends with models for groups | L2 |
| The example gallery of PyMC (pymc.io), and Abril-Pla et al., “PyMC: a modern, and comprehensive probabilistic programming framework in Python”, PeerJ Computer Science 9:e1516, 2023, [DOI](https://doi.org/10.7717/peerj-cs.1516) | Models of every kind, ready to run | L2 |
| Rabiner, “A tutorial on hidden Markov models and selected applications in speech recognition”, Proceedings of the IEEE 77(2):257–286, 1989 | The classic text, algorithm by algorithm | L3 |
| Rasmussen and Williams, *Gaussian Processes for Machine Learning*, MIT Press, 2006 (gaussianprocess.org/gpml) | The standard book, free online; read chapters 2, 4 and 5 first | L3 |
| Betancourt, “A conceptual introduction to Hamiltonian Monte Carlo”, arXiv:1701.02434, 2017 | Why it works, with pictures before formulas | L3 |
| Vehtari, Gelman, Simpson, Carpenter and Bürkner, “Rank-normalization, folding, and localization: an improved R̂ for assessing convergence of MCMC”, Bayesian Analysis 16(2):667–718, 2021 | The checks for chains as they are used today | L3 |
| Blei, Kucukelbir and McAuliffe, “Variational inference: a review for statisticians”, Journal of the American Statistical Association 112(518):859–877, 2017 | The bound and its algorithms, from the ground up | L4 |
| Koller and Friedman, *Probabilistic Graphical Models*, MIT Press, 2009 | Networks in full, with proofs | L4 |
| Murphy, *Probabilistic Machine Learning: Advanced Topics*, MIT Press, 2023 (probml.github.io) | The reference for every family of this chapter | L4 |
| Gelman, Vehtari, McElreath and others, *Bayesian Workflow*, Chapman & Hall/CRC, 2026 | How experts build, check and compare models, with many worked cases | L5 |
| Gelman and Shalizi, “Philosophy and the practice of Bayesian statistics”, British Journal of Mathematical and Statistical Psychology 66(1):8–38, 2013, [DOI](https://doi.org/10.1111/j.2044-8317.2011.02037.x) | Why a model must be able to fail | L5 |
| Cranmer, Brehmer and Louppe, “The frontier of simulation-based inference”, Proceedings of the National Academy of Sciences 117(48):30055–30062, 2020, [DOI](https://doi.org/10.1073/pnas.1912789117) | Inference when there is only a simulator | L6 |
| Hollmann et al., “Accurate predictions on small data with a tabular foundation model”, Nature 637:319–326, 2025, [DOI](https://doi.org/10.1038/s41586-024-08328-6) | A network that has learned to predict tables | L6 |

Also cited:

- **Networks.** Pearl, *Probabilistic Reasoning in Intelligent Systems*, Morgan Kaufmann, 1988; Lauritzen and Spiegelhalter, “Local computations with probabilities on graphical structures and their application to expert systems”, Journal of the Royal Statistical Society B 50(2):157–224, 1988; Beinlich, Suermondt, Chavez and Cooper, “The ALARM monitoring system: a case study with two probabilistic inference techniques for belief networks”, AIME 89, pp. 247–256, 1989; Cooper, “The computational complexity of probabilistic inference using Bayesian belief networks”, Artificial Intelligence 42(2–3):393–405, 1990; Dagum and Luby, “Approximating probabilistic inference in Bayesian belief networks is NP-hard”, Artificial Intelligence 60(1):141–153, 1993.
- **Hidden chains.** Viterbi, “Error bounds for convolutional codes and an asymptotically optimum decoding algorithm”, IEEE Transactions on Information Theory 13(2):260–269, 1967; Baum, Petrie, Soules and Weiss, “A maximization technique occurring in the statistical analysis of probabilistic functions of Markov chains”, Annals of Mathematical Statistics 41(1):164–171, 1970. In biology: Churchill, “Stochastic models for heterogeneous DNA sequences”, Bulletin of Mathematical Biology 51(1):79–94, 1989, [DOI](https://doi.org/10.1007/BF02458837); Krogh, Brown, Mian, Sjölander and Haussler, “Hidden Markov models in computational biology: applications to protein modeling”, Journal of Molecular Biology 235(5):1501–1531, 1994, [DOI](https://doi.org/10.1006/jmbi.1994.1104). For stock returns: Rydén, Teräsvirta and Åsbrink, “Stylized facts of daily return series and the hidden Markov model”, Journal of Applied Econometrics 13(3):217–244, 1998.
- **Gaussian processes.** Vecchia, “Estimation and model identification for continuous spatial processes”, Journal of the Royal Statistical Society B 50(2):297–312, 1988; Jones, Schonlau and Welch, “Efficient global optimization of expensive black-box functions”, Journal of Global Optimization 13:455–492, 1998; Titsias, “Variational learning of inducing variables in sparse Gaussian processes”, AISTATS 2009, PMLR 5:567–574; van der Vaart and van Zanten, “Information rates of nonparametric Gaussian process methods”, Journal of Machine Learning Research 12:2095–2119, 2011; Gyger, Furrer and Sigrist, “Vecchia-inducing-points full-scale approximations for Gaussian processes”, Journal of Machine Learning Research 27(115):1–60, 2026; Noack, Risser, Luo, Tekriwal and Pandolfi, “gp2Scale: a class of compactly supported non-stationary kernels and distributed computing for exact Gaussian processes on 10 million data points”, ICML 2026 (arXiv:2512.06143).
- **Sampling.** Metropolis, Rosenbluth, Rosenbluth, Teller and Teller, “Equation of state calculations by fast computing machines”, Journal of Chemical Physics 21(6):1087–1092, 1953; Duane, Kennedy, Pendleton and Roweth, “Hybrid Monte Carlo”, Physics Letters B 195(2):216–222, 1987; Roberts, Gelman and Gilks, “Weak convergence and optimal scaling of random walk Metropolis algorithms”, Annals of Applied Probability 7(1):110–120, 1997; Roberts and Rosenthal, “Optimal scaling of discrete approximations to Langevin diffusions”, Journal of the Royal Statistical Society B 60(1):255–268, 1998; Nesterov, “Primal-dual subgradient methods for convex problems”, Mathematical Programming 120(1):221–259, 2009; Beskos, Pillai, Roberts, Sanz-Serna and Stuart, “Optimal tuning of the hybrid Monte Carlo algorithm”, Bernoulli 19(5A):1501–1534, 2013; Hoffman and Gelman, “The No-U-Turn Sampler: adaptively setting path lengths in Hamiltonian Monte Carlo”, Journal of Machine Learning Research 15:1593–1623, 2014; Bou-Rabee and Oberdörster, “Mixing of the No-U-Turn sampler and the geometry of Gaussian concentration”, arXiv:2410.06978, 2024; Bou-Rabee, Carpenter, Kleppe and Liu, “The within-orbit adaptive leapfrog no-U-turn sampler”, Journal of Machine Learning Research 27(113):1–64, 2026.
- **Checks.** Talts, Betancourt, Simpson, Vehtari and Gelman, “Validating Bayesian inference algorithms with simulation-based calibration”, arXiv:1804.06788, 2018; Vehtari, Simpson, Gelman, Yao and Gabry, “Pareto smoothed importance sampling”, Journal of Machine Learning Research 25(72):1–58, 2024; Magnusson et al., “posteriordb: testing, benchmarking and developing Bayesian inference algorithms”, AISTATS 2025, PMLR 258:1198–1206.
- **Variational inference.** Jordan, Ghahramani, Jaakkola and Saul, “An introduction to variational methods for graphical models”, Machine Learning 37:183–233, 1999; Giordano, Ingram and Broderick, “Black box variational inference with a deterministic objective: faster, more accurate, and even more black box”, Journal of Machine Learning Research 25(18):1–39, 2024; Margossian, Pillaud-Vivien and Saul, “Variational inference for uncertainty quantification: an analysis of trade-offs”, Journal of Machine Learning Research 26(202):1–41, 2025.
- **Groups and large samples.** Efron and Morris, “Data analysis using Stein’s estimator and its generalizations”, Journal of the American Statistical Association 70(350):311–319, 1975; Rubin, “Estimation in parallel randomized experiments”, Journal of Educational Statistics 6(4):377–401, 1981; Gelman and Hill, *Data Analysis Using Regression and Multilevel/Hierarchical Models*, Cambridge University Press, 2007; Kleijn and van der Vaart, “The Bernstein–Von-Mises theorem under misspecification”, Electronic Journal of Statistics 6:354–381, 2012.
- **Frontier.** Müller, Hollmann, Pineda Arango, Grabocka and Hutter, “Transformers can do Bayesian inference”, ICLR 2022; Shai et al., “Transformers represent belief state geometry in their residual stream”, NeurIPS 2024 (arXiv:2405.15943); Mishra et al., “Robust amortized Bayesian inference with self-consistency losses on unlabeled data”, ICLR 2026 (arXiv:2501.13483); Grinsztajn et al., “TabPFN-3: technical report”, arXiv:2605.13986, 2026; Balcells et al., “Large language models develop belief state geometry in-context”, NeurIPS 2026; Kanda, Ugare and Misailovic, “RefineStat: efficient exploration for probabilistic program synthesis”, ICLR 2026 (arXiv:2509.01082); Dürr, “AutoStan: autonomous Bayesian model improvement via predictive feedback”, arXiv:2603.27766, 2026; the announcement of Alchemize by the PyMC project, May 14, 2026.
- **Data.** Silverman, “Some aspects of the spline smoothing approach to non-parametric regression curve fitting”, Journal of the Royal Statistical Society B 47(1):1–52, 1985 (the crash in exercise 8); Azzalini and Bowman, “A look at some data on the Old Faithful geyser”, Applied Statistics 39(3):357–365, 1990; Yeh, “Modeling of strength of high-performance concrete using artificial neural networks”, Cement and Concrete Research 28(12):1797–1808, 1998; Venables and Ripley, *Modern Applied Statistics with S*, fourth edition, Springer, 2002 (the stock returns); Scutari, “Learning Bayesian networks with the bnlearn R package”, Journal of Statistical Software 35(3):1–22, 2010 (the networks).

---

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.11 Dimensionality reduction](../11-dimensionality-reduction/README.md) · [12.13 Time series →](../13-time-series/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
