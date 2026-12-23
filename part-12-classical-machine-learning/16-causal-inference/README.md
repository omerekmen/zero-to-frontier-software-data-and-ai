# 12.16 Causal inference

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.15 Anomaly detection](../15-anomaly-detection/README.md) · [Code](code/)

A model can predict who will buy. It cannot say who buys *because of* the e-mail. This chapter is about the second question: what happens because of what we do? It covers A/B tests and the mistakes that spoil them, causal graphs, ways to learn from data that nobody randomized, and models that choose whom to treat. One idea runs through all of it. An answer needs a fair comparison, and most of the work goes into finding one.

## Level map

Read up to your level, then skim the next one. Each layer assumes the ones before it.

| Level | Read | You will be able to |
| --- | --- | --- |
| L1 | The big idea | Explain why people who got help can look worse off, what a lottery changes, and why a good prediction is no advice |
| L2 | Formal setup, worked example, Python | Define an effect; read a causal graph; compute a fair comparison, the size of a test, CUPED and a difference of differences by hand; write the methods and check them against libraries |
| L3 | Derivations, in practice, Rust | Derive the main formulas; run an A/B test that one can trust; choose the columns to hold fixed; test a result with a placebo; decide who gets the e-mail; build an experiment engine in Rust |
| L4 | Theory and proofs, at scale | Prove what a lottery guarantees and when a set of columns is enough; say what no data can tell; make an interval for people who cannot wait; keep a million customers in twelve numbers |
| L5 | Architecture and trade-offs | Design an experimentation platform; choose between a lottery, an accident of history and a model; run tests in a market; name the rules in the European Union |
| L6 | Frontier | Discuss models that learned causal inference in advance, simulated users, and why agreement between methods proves little |

**Prerequisites**

| Chapter | Used in | From level |
| --- | --- | --- |
| [1.8 Statistics](../../part-01-mathematical-foundations/08-statistics-and-inference.md) | Standard errors, tests, intervals | L2 |
| [1.7 Probability](../../part-01-mathematical-foundations/07-probability.md) | Conditional probability and expectation | L2 |
| [12.1 Linear regression](../01-linear-regression/README.md) | Holding columns fixed | L2 |
| [12.3 Logistic regression and GLMs](../03-logistic-regression-and-glms/README.md) | The chance of being treated | L2 |
| [12.4 Evaluation and metrics](../04-evaluation-and-metrics/README.md) | Data that a model has not seen | L3 |
| [12.9 Ensembles](../09-ensembles/README.md) | Boosted trees and forests | L3 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |

## [L1] The big idea

In the 1970s, a programme in the United States gave work and training to men who had a hard time finding a job. Did it help them? The obvious way to find out is to compare their earnings afterwards with those of other men.

| Group | Men | Mean earnings in 1978 |
| --- | --- | --- |
| Took part in the programme | 185 | $6,349 |
| Survey of the whole population | 15,992 | $14,847 |

The men who got help earned $8,498 less than the others. Did the programme do harm?

Of course not. It was made for people in trouble. In 1974, before it began, 71% of its men had earned nothing at all. In the survey it was 12%. They were poor before, so they were still poorer afterwards. The table compares two kinds of men, not two kinds of treatment.

But this programme did something rare. It had more applicants than places, and **a lottery** decided who got one. So there are 260 men who drew the losing lot. They were as young, as poor and as unlucky as the winners. In 1978 they earned $4,555. The programme was worth **$1,794** a year, more than a third of what the men would have earned without it.

The same men, the same year, the same programme. One comparison says minus $8,498, the other plus $1,794. More data would not have helped the first one. With a million men in the survey it would still be wrong, only with a smaller error bar. The economist Robert LaLonde published this comparison in 1986, and it still serves as the test for every new method.

![first_picture.csv from first_picture.py · 185 men in the programme, 260 who drew the losing lot, 15,992 in the survey](images/1-first-picture.png)

*first\_picture.csv from first\_picture.py · 185 men in the programme, 260 who drew the losing lot, 15,992 in the survey*

**What is an effect?** It is a comparison of two worlds: one in which a man took part, and one in which the same man did not. We only ever see one of the two. The other one, the **counterfactual**, did not happen. This is the basic problem of causal inference, and nobody can solve it for a single man. For groups there is a way out. The losers of the lottery show what would have become of the winners.

**Three different questions**

- **Seeing.** I meet a man from the programme. How much will he earn? Little. A prediction model answers this.
- **Doing.** I offer the programme to one more man. How much will it add? About $1,800. An experiment answers this, or a model with strong assumptions.
- **Imagining.** This man took part and has a job now. Would he have one without the programme? No data can show it for one person.

All chapters of Part XII so far were about seeing. This one is about doing.

**A good prediction can be bad advice.** A model once learned from hospital records that patients with pneumonia die less often if they also have asthma (Caruana and others, 2015). The data were correct. Patients with asthma went straight to intensive care, and that saved them. As a prediction, the rule is right. As advice, send them home, it would kill.

**Where it is used**

- **Products:** does the new page bring more orders, or was it a good week?
- **Medicine:** does the drug cure, or do healthier patients take it?
- **Advertising:** would the customers have come anyway? When eBay switched off the ads for its own name, it could measure no loss in the short run (Blake, Nosko and Tadelis, 2015)
- **Public policy:** schools, taxes, minimum wages
- **Operations:** did the release make the service slow, or was it Monday?

Often no lottery is possible. Nobody can make people smoke by lot. Then one compares people who are alike in everything that matters, or looks for a place where chance drew the lots by accident. Both ways need assumptions, and data alone cannot prove them. The rest of the chapter shows how far one gets, and how to test an answer as hard as one can.

## [L2] Formal setup

**Two outcomes.** Every person i has two possible outcomes: Y(1) with the treatment and Y(0) without it. T is 1 for a treated person and 0 for the others. We see only one of the two:

```math
Y = T\,Y(1) + (1 - T)\,Y(0)
```

The effect on a person is Y(1) − Y(0). Its mean over all people is the **average treatment effect** (ATE). Its mean over those who were treated is the effect on the treated (ATT):

```math
\text{ATE} = \mathbb{E}[\,Y(1) - Y(0)\,], \qquad \text{ATT} = \mathbb{E}[\,Y(1) - Y(0) \mid T = 1\,]
```

**What a plain comparison measures.** The difference between the two groups is the effect on the treated, plus the **selection bias**:

```math
\mathbb{E}[Y \mid T=1] - \mathbb{E}[Y \mid T=0] = \text{ATT} + \big(\,\mathbb{E}[Y(0) \mid T=1] - \mathbb{E}[Y(0) \mid T=0]\,\big)
```

The bracket says how different the groups would have been if nobody had been treated. For the job programme and the survey this reads −8,498 = 1,794 − 10,292. The bias is almost six times as large as the effect.

**A lottery** makes T independent of both outcomes. On average, the bracket is zero, and the difference of the means estimates the effect. Its standard error comes from the spread s and the size n of both groups:

```math
\text{SE} = \sqrt{\frac{s_1^2}{n_1} + \frac{s_0^2}{n_0}}
```

**How large must a test be?** A test should find an effect d with a probability of 80%, and raise a false alarm in 5% of the cases. For this, each group needs about

```math
n = \frac{16\,\sigma^2}{d^2}
```

people (derivation 2). Half the effect needs four times as many.

**Less noise.** Let X be a number from before the test, for example the spending of last year. **CUPED** (Deng and others, 2013) compares not Y, but

```math
Y' = Y - \theta\,(X - \bar{X}), \qquad \theta = \frac{\mathrm{cov}(X, Y)}{\mathrm{var}(X)}
```

The lottery makes X equal in both groups, on average. So the effect stays the same, and the variance falls to 1 − ρ² of its old value, where ρ is the correlation of X and Y.

**Causal graphs.** Draw an arrow from every cause to its direct effects. Then look at the paths between two columns, in any direction. There are only three kinds of nodes on a path:

| Name | On the path | What it does | If one holds it fixed |
| --- | --- | --- | --- |
| Chain | A → M → B | M passes the effect on | The path is blocked |
| Fork | A ← C → B | The common cause C makes A and B alike | The path is blocked |
| Collider | A → K ← B | Nothing. K is a common effect | The path is **opened** |

To hold a column fixed means to compare only rows with the same value, or to put the column into the regression. The last line surprises most people. Say a school admits pupils who are good at maths or good at sport. Among its pupils, the good athletes are worse at maths, although the two have nothing to do with each other. The school is the common effect, and everybody whom we look at has it.

**When is a comparison fair?** A set of columns S is enough if the treatment changes none of them, and if they block every path between treatment and outcome that starts with an arrow *into* the treatment. This is the **backdoor criterion** (Pearl, 1995). Then one may compare within each kind of person s, and mix the results in the same way for both treatments:

```math
\mathbb{E}[\,Y(t)\,] = \sum_{s} P(S = s)\; \mathbb{E}[\,Y \mid T = t,\, S = s\,]
```

This is called **standardization**.

**The same by weights.** Let e(x) be the chance that a person with the columns x is treated, the **propensity score**. Somebody who was treated although such people seldom are must speak for many others:

```math
\mathbb{E}[\,Y(1)\,] = \mathbb{E}\left[\frac{T\,Y}{e(X)}\right]
```

This needs **overlap**: e(x) must be neither 0 nor 1. If all large firms got a loan, nobody can say what large firms do without one.

**Both together.** Let m₁(x) and m₀(x) be the predicted outcomes with and without the treatment. The **doubly robust** estimate is the mean of

```math
m_1(x) - m_0(x) + \frac{T\,(Y - m_1(x))}{e(x)} - \frac{(1 - T)\,(Y - m_0(x))}{1 - e(x)}
```

It is right if either the predictions or the chances are right. Any model may supply them, if it predicts only rows that it has not seen (**cross-fitting**). The whole recipe is known as **double machine learning** (Chernozhukov and others, 2018).

**Experiments that nobody planned**

- **Difference of differences.** One group is changed, the other is not. Compare the two changes. This assumes that both would have moved in parallel otherwise.
- **Regression discontinuity.** A rule has a sharp border, for example 50% of the votes. Just above and just below it, people are alike.
- **Instrument.** Something random pushes some people towards the treatment, and reaches the outcome in no other way.

**For whom does it work?** The effect on people with the columns x is the **uplift**:

```math
\tau(x) = \mathbb{E}[\,Y(1) - Y(0) \mid X = x\,]
```

No row has a label for it, because nobody shows both outcomes. So a model for uplift is judged by groups. Sort the people of an experiment by the predicted uplift. Then measure what the treatment did among the first 10%, the first 20%, and so on. The gain at each step is the **uplift curve**. The area between it and the straight line of a random order is the **Qini** value.

## [L2] Worked example

Six small problems by hand. worked\_example.py checks every number.

### A fair mixture: kidney stones

In the 1980s, 700 patients in London had their kidney stones removed, half of them by open surgery and half through a small puncture (Charig and others, 1986). How many operations were a success?

|  | Open surgery | Puncture |
| --- | --- | --- |
| Small stones | 81 of 87 (**93.1%**) | 234 of 270 (86.7%) |
| Large stones | 192 of 263 (**73.0%**) | 55 of 80 (68.8%) |
| All | 273 of 350 (78.0%) | 289 of 350 (**82.6%**) |

Open surgery wins in both lines, and loses in the sum. This is **Simpson’s paradox** (Julious and Mullee, 1994). It is no mistake in the arithmetic. The doctors chose open surgery for the hard cases. The size of the stone influences the treatment, and it influences the success. It is a fork, so it must be held fixed.

Give both treatments the same mixture. Of all 700 patients, 357 had small stones and 343 large ones, which is 51% and 49%:

- Open surgery: 0.51 · 93.1% + 0.49 · 73.0% = **83.3%**
- Puncture: 0.51 · 86.7% + 0.49 · 68.8% = **77.9%**

Open surgery is 5.4 points better. The plain comparison made it look 4.6 points worse.

The same by weights: 87 of the 357 patients with small stones had open surgery. So each of them stands for 357/87 = 4.10 patients, and each one with a large stone for 343/263 = 1.30. The successes add up to 81 · 357/87 + 192 · 343/263 = 332.4 + 250.4 = 582.8 of 700, which is again 83.3%.

### How many customers does a test need?

Today 10% of the visitors buy. A change should be found if it lifts them to 11%. For yes and no, the variance is p(1 − p) = 0.09, so each group needs 16 · 0.09 / 0.01² = 14,400 visitors. The exact answer is 14,128. For half the effect it is 56,512.

### CUPED with eight customers

Four customers got the treatment, four did not. We know what each of them bought before.

|  | Treated | Not treated |
| --- | --- | --- |
| Before | 2, 4, 6, 8 | 2, 4, 6, 8 |
| After | 5, 6, 9, 10 | 2, 5, 6, 9 |
| After − (before − 5) | 8, 7, 8, 7 | 5, 6, 5, 6 |

The means after the test are 7.5 and 5.5. The effect is 2.00 with a standard error of 1.87, so there is nothing to see. The slope θ is 1, and the mean before is 5. The last line has the same means, but the large differences between the customers are gone. Now the effect is 2.00 with an error of 0.41. The same customers, the same effect, and less than a quarter of the noise.

### Difference of differences: cholera

In 1852, one of the water companies of London moved its pipe up the river, above the sewage. The other companies did not. John Snow counted the deaths from cholera per 10,000 people:

| Districts | 1849 | 1854 | Change |
| --- | --- | --- | --- |
| Partly with the new water | 130.1 | 84.9 | −45.2 |
| Only with the old water | 134.9 | 146.6 | +11.7 |

The second line shows what would have happened without the new pipe: things were getting worse. So the effect is −45.2 − 11.7 = **−56.9** deaths per 10,000.

### An offer that not everybody accepts

A lottery offers a free trial to half of the customers, and 40% of them accept. Later 12% of this half buy, and 10% of the other. The offer is worth 2 points. But 60% of the people never took the trial, so it cannot have changed them. The whole effect comes from the 40%, and for them it is 0.02/0.40 = **5 points**.

### Four kinds of customers

| Kind | Share | Buys with a mail | Buys without |
| --- | --- | --- | --- |
| Buys anyway | 10% | Yes | Yes |
| Never buys | 70% | No | No |
| Buys only with the mail | 15% | Yes | No |
| Buys only if left alone | 5% | No | Yes |

With a mail, 10% + 15% = 25% buy, without it 10% + 5% = 15%. The mail adds 10 points. But it works on one kind only, and it annoys another. A model that predicts who will buy after a mail finds the first and the third kind. An uplift model should find only the third.

## [L2] Python

Five short modules hold the methods, and the listings show them in full. The data and the experiments are in the [code bundle](code/).

| Script | What it does |
| --- | --- |
| data.py | Downloads the data, checks the files, prepares the tables |
| trial.py | Two groups by lot: effect, size of a test, CUPED, ratios, an interval for any time |
| graph.py | Causal graphs: which columns must be held fixed? |
| adjust.py | No lottery, but all common causes are known |
| natural.py | A sharp border, and a push from outside |
| uplift.py | For whom does it work, and how good is the answer? |

**The data**

| Data | Size | Source |
| --- | --- | --- |
| Job programme with a lottery | 185 + 260 men | R package causaldata (LaLonde, 1986) |
| Survey of the population | 15,992 men | R package causaldata |
| E-mail experiment of a shop | 64,000 customers | Kevin Hillstrom, MineThatData, 2008 |
| Orders of a record shop | 69,659 orders of 23,570 customers | CDNOW, 1997 to 1998 |
| Smokers, seen again after 11 years | 1,566 people | R package causaldata (NHEFS) |
| Elections to the US House | 11,735 districts and years | R package causaldata |
| Cholera in London | 4 numbers | John Snow, 1855 |

### Two groups by lot: trial.py

```python
"""Experiments with two groups: the effect and its uncertainty, the size that a test needs, a
check of the lottery, less noise from the past (CUPED), ratios, and an interval for people who
cannot wait."""

import math
from dataclasses import dataclass

import numpy as np
from scipy.stats import chi2, norm

type Array = np.ndarray


@dataclass(frozen=True)
class Effect:
    value: float
    error: float  # the standard error

    def interval(self, level: float = 0.95) -> tuple[float, float]:
        reach = float(norm.ppf(0.5 + level / 2)) * self.error
        return self.value - reach, self.value + reach

    def p_value(self) -> float:
        return float(2 * norm.sf(abs(self.value / self.error)))


def compare(y: Array, treated: Array) -> Effect:
    """The difference of the two means. The groups may vary by different amounts."""
    a, b = y[treated], y[~treated]
    error = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return Effect(float(a.mean() - b.mean()), error)


def group_size(spread: float, effect: float, power: float = 0.8) -> int:
    """How many people each group needs to find an effect with this probability."""
    z = float(norm.ppf(0.975) + norm.ppf(power))
    return math.ceil(2 * (z * spread / effect) ** 2)


def lottery_check(counts: Array, shares: Array) -> float:
    """A p-value: could a lottery with these shares have made groups of these sizes?"""
    expected = counts.sum() * shares / shares.sum()
    return float(chi2.sf(((counts - expected) ** 2 / expected).sum(), len(counts) - 1))


def without_past(y: Array, before: Array) -> Array:
    """CUPED: takes out what a number from before the experiment already explains."""
    slope = np.cov(before, y)[0, 1] / before.var(ddof=1)
    return y - slope * (before - before.mean())


def compare_ratio(total: Array, count: Array, treated: Array) -> Effect:
    """The difference of two ratios such as revenue per order. The lottery drew customers,
    so the uncertainty comes from the customers and not from the orders (delta method)."""
    ratios, variance = [], 0.0
    for group in (treated, ~treated):
        t, c = total[group], count[group]
        ratios.append(float(t.sum() / c.sum()))
        rest = t - ratios[-1] * c
        variance += rest.var(ddof=1) / len(t) / c.mean() ** 2
    return Effect(ratios[0] - ratios[1], math.sqrt(variance))


def anytime(effect: Effect, people: int, planned: int, level: float = 0.95) -> float:
    """Half the width of an interval that is right at all looks together. It is narrowest,
    compared with the usual one, when about as many people as planned have been seen."""
    start = planned / 8.2
    looks = (1 + start / people) * math.log((1 + people / start) / (1 - level) ** 2)
    return effect.error * math.sqrt(looks)
```

The class Effect goes through the whole chapter: a value and its standard error. The practice section uses each of these functions on real customers.

### Causal graphs: graph.py

```python
"""Causal graphs: arrows from causes to effects. They tell which columns must be held fixed
for a fair comparison, and which must not be touched."""

from collections.abc import Collection, Iterable
from itertools import combinations

type Graph = dict[str, set[str]]  # every node with its direct causes


def origins(graph: Graph, nodes: Iterable[str]) -> set[str]:
    """These nodes, and everything from which arrows lead to them."""
    found: set[str] = set()
    todo = list(nodes)
    while todo:
        node = todo.pop()
        if node not in found:
            found.add(node)
            todo.extend(graph[node])
    return found


def separated(graph: Graph, a: str, b: str, fixed: Collection[str] = ()) -> bool:
    """Are all paths between a and b blocked if some nodes are held fixed (d-separation)?
    Keep only the origins, link the causes of every common effect, forget the directions, and
    look for a way around the fixed nodes."""
    keep = origins(graph, {a, b, *fixed})
    links: dict[str, set[str]] = {node: set() for node in keep}
    for node in keep:
        for x, y in combinations({node, *graph[node]}, 2):
            links[x].add(y)
            links[y].add(x)
    seen, todo = set(fixed), [a]
    while todo:
        node = todo.pop()
        if node == b:
            return False
        if node not in seen:
            seen.add(node)
            todo.extend(links[node])
    return True


def fair_sets(
    graph: Graph, cause: str, effect: str, hidden: Collection[str] = ()
) -> list[set[str]]:
    """All smallest sets of columns that make the comparison fair (backdoor criterion): no
    column that the cause changes, and no open path once its own arrows are cut."""
    cut = {node: causes - {cause} for node, causes in graph.items()}
    allowed = [
        node
        for node in graph
        if node not in {effect, *hidden} and cause not in origins(graph, {node})
    ]
    fair: list[set[str]] = []
    for size in range(len(allowed) + 1):
        for chosen in map(set, combinations(allowed, size)):
            smaller = any(known <= chosen for known in fair)
            if not smaller and separated(cut, cause, effect, chosen):
                fair.append(chosen)
    return fair
```

A graph can have a huge number of paths, so nobody follows them one by one. The trick in separated is old (Lauritzen and others, 1990): if one links the causes of every common effect, “blocked” becomes an ordinary question about a map.

### Which columns belong into the model? which\_columns.py

A shop sends coupons, and not by lot. In a simulated world, a coupon adds exactly 1 to the spending. The program knows the graph and tries several sets of columns:

| Held fixed | Effect found | Variance explained | By the graph |
| --- | --- | --- | --- |
| Nothing | 1.82 | 13% | Not fair |
| Loyalty | 1.05 | 27% | **Fair** |
| Loyalty, past spending | **1.01** | 63% | **Fair** |
| Loyalty, region | 1.04 | 27% | **Fair** |
| Loyalty, newsletter | 0.69 | 33% | Not fair |
| Loyalty, visits | 0.59 | 30% | Not fair |
| Loyalty, thank-you note | −0.63 | 87% | Not fair |
| All six columns | −0.59 | **90%** | Not fair |

![the causal graph of the coupon world · 10 columns, 13 arrows · which_columns.py](images/2-the.png)

*the causal graph of the coupon world · 10 columns, 13 arrows · which\_columns.py*

Loyal customers get more coupons and spend more anyway, so loyalty must be in. Past spending only takes away noise: the standard error falls from 0.033 to 0.023. The other columns do harm:

- **Visits** to the shop are a consequence of the coupon. Holding them fixed hides a part of its effect.
- **The thank-you note** is sent to people who have a coupon or spend much. It is a common effect, and it turns the answer around.
- **The newsletter** existed before the coupon, and still does harm. Thrifty people and rich people read it. Thrift also leads to coupons, and income to spending.

The model with all columns is the best predictor by far, and it says that coupons cost money. **No measure of fit can choose the columns for a causal question.** The graph chooses them, and the graph comes from knowledge about the shop.

### No lottery: adjust.py

```python
"""Effects without a lottery, for the case that every common cause of treatment and outcome is
known. Any two models of scikit-learn do the learning."""

import math

import numpy as np
from sklearn.base import ClassifierMixin, RegressorMixin, clone
from sklearn.model_selection import StratifiedKFold

from trial import Effect

type Array = np.ndarray


def learn(
    x: Array,
    treated: Array,
    y: Array,
    outcome: RegressorMixin,
    chance: ClassifierMixin,
    folds: int = 5,
) -> tuple[Array, Array, Array]:
    """For every row, from models that have not seen it: the outcome with the treatment, the
    outcome without it, and the chance of being treated."""
    yes, no, share = (np.empty(len(y)) for _ in range(3))
    parts = StratifiedKFold(folds, shuffle=True, random_state=0)
    for known, new in parts.split(x, treated):
        a, b = known[treated[known]], known[~treated[known]]
        yes[new] = clone(outcome).fit(x[a], y[a]).predict(x[new])
        no[new] = clone(outcome).fit(x[b], y[b]).predict(x[new])
        share[new] = (
            clone(chance).fit(x[known], treated[known]).predict_proba(x[new])[:, 1]
        )
    return yes, no, share


def standardized(yes: Array, no: Array) -> float:
    """First way: predict both outcomes for everybody, and compare."""
    return float((yes - no).mean())


def weighted(y: Array, treated: Array, share: Array) -> float:
    """Second way: rows that seldom end up in their group speak for many others."""
    a, b = 1 / share[treated], 1 / (1 - share[~treated])
    return float(np.average(y[treated], weights=a) - np.average(y[~treated], weights=b))


def doubly_robust(
    y: Array, treated: Array, yes: Array, no: Array, share: Array
) -> Effect:
    """Both at once: the difference of the predictions, corrected by the weighted errors that
    they make where the truth is known. One of the two models may be wrong."""
    error = np.where(treated, (y - yes) / share, (no - y) / (1 - share))
    score = yes - no + error
    return Effect(float(score.mean()), float(score.std(ddof=1)) / math.sqrt(len(y)))


def on_the_treated(y: Array, treated: Array, no: Array, share: Array) -> Effect:
    """The effect on those who were treated: the others are weighted until they look like
    them. Again, what remains after the prediction is compared."""
    a, b = (y - no)[treated], (y - no)[~treated]
    odds = share[~treated] / (1 - share[~treated])
    weight = odds / odds.sum()
    others = float((weight * b).sum())
    variance = a.var(ddof=1) / len(a) + ((weight * (b - others)) ** 2).sum()
    return Effect(float(a.mean()) - others, math.sqrt(variance))
```

### Do people gain weight when they stop smoking? smoking.py

In 1971, a large survey in the United States questioned 1,566 smokers who were seen again in 1982. 403 of them had stopped. They had gained 2.5 kg more than the others. But they were also different from the start: older (46 years instead of 43), more often men, and they smoked fewer cigarettes a day. smoking.py holds nine columns fixed, in three ways:

| Method | Extra kilograms |
| --- | --- |
| Plain difference | 2.5 ± 1.0 |
| Standardized | 3.4 |
| Weighted | 3.4 |
| Doubly robust | **3.3 ± 1.0** |

The answer goes up, mainly because those who stopped were older, and older people gain less weight anyway. The three ways agree, and the chances of stopping lie between 5% and 71%, so there is overlap. Hernán and Robins work through the same data in their textbook, with nearly the same results.

What about causes that nobody wrote down? They cannot be ruled out, but one can ask how strong they would have to be. Leave out each of the nine columns in turn. The answer changes most without the column for men and women, by 0.2 kg. To wipe out 3.3 kg, a hidden cause would have to be more than ten times as important as that. For example, it would be 40 points more frequent among those who stopped, and add 8 kg by itself. That is hard to imagine.

### A border and a push: natural.py

```python
"""Experiments that nobody planned: a rule with a sharp border, and a nudge from outside."""

import math

import numpy as np

from trial import Effect, compare

type Array = np.ndarray


def jump(x: Array, y: Array, border: float, width: float) -> Effect:
    """Regression discontinuity: a straight line on each side of the border, in which close
    rows count more, and the step between the two at the border."""
    near = np.abs(x - border) < width
    gap, y = x[near] - border, y[near]
    right = (gap > 0).astype(float)
    weight = 1 - np.abs(gap) / width
    columns = np.column_stack([right, np.ones(len(gap)), gap, right * gap])
    inverse = np.linalg.inv((columns * weight[:, None]).T @ columns)
    slopes = inverse @ (columns * weight[:, None]).T @ y
    scores = columns * (weight * (y - columns @ slopes))[:, None]
    spread = inverse @ (scores.T @ scores) @ inverse
    return Effect(float(slopes[0]), math.sqrt(spread[0, 0] * len(y) / (len(y) - 4)))


def nudge(y: Array, took: Array, pushed: Array) -> Effect:
    """An instrument: a lottery that pushes some people to do something. The effect of doing it
    on those who react to the push is the effect of the push on y, divided by its effect on
    how many do it (Wald)."""
    ratio = compare(y, pushed).value / compare(took, pushed).value
    return Effect(
        ratio,
        compare(y - ratio * took, pushed).error / abs(compare(took, pushed).value),
    )
```

### For whom does it work? uplift.py

```python
"""Uplift: for whom does the treatment do most? Learned from an experiment, and judged by one."""

from collections.abc import Callable

import numpy as np
from sklearn.base import RegressorMixin, clone

type Array = np.ndarray
type Score = Callable[[Array], Array]


def two_models(x: Array, treated: Array, y: Array, model: RegressorMixin) -> Score:
    """One model for each group (T-learner). The uplift is the difference of the two."""
    yes = clone(model).fit(x[treated], y[treated])
    no = clone(model).fit(x[~treated], y[~treated])
    return lambda new: yes.predict(new) - no.predict(new)


def crossed(x: Array, treated: Array, y: Array, model: RegressorMixin) -> Score:
    """Everybody's effect is guessed with the model of the other group, and then learned
    (X-learner of Künzel and others, 2019)."""
    yes = clone(model).fit(x[treated], y[treated])
    no = clone(model).fit(x[~treated], y[~treated])
    a = clone(model).fit(x[treated], y[treated] - no.predict(x[treated]))
    b = clone(model).fit(x[~treated], yes.predict(x[~treated]) - y[~treated])
    share = treated.mean()
    return lambda new: (1 - share) * a.predict(new) + share * b.predict(new)


def curve(score: Array, treated: Array, y: Array) -> Array:
    """The gain per person if only the k people with the highest scores are treated, for all
    k. It comes from an experiment on people whom the model has not seen."""
    order = np.argsort(-score, kind="stable")
    t, v = treated[order], y[order]
    a, b = np.cumsum(t), np.cumsum(~t)
    yes = np.cumsum(v * t) / np.maximum(a, 1)
    no = np.cumsum(v * ~t) / np.maximum(b, 1)
    return (yes - no) * np.arange(1, len(v) + 1) / len(v)


def qini(score: Array, treated: Array, y: Array) -> float:
    """The area between the curve and the straight line of a random order."""
    gain = curve(score, treated, y)
    line = gain[-1] * np.arange(1, len(gain) + 1) / len(gain)
    return float((gain - line).mean())
```

Note what curve needs: an experiment. Without people who were treated by lot, nobody can say whether an uplift model is any good.

### Checks: checks.py

Effects, errors and p-values for plain means, CUPED and ratios agree with tea-tasting 2.0 to all six printed digits. For 2,000 random graphs, networkx gives the same answer about blocked paths every time. The step in the elections equals that of rdrobust, and the worth of a visit that of linearmodels. The doubly robust estimate for the smokers is 3.32 with an error of 0.52, here and in DoubleML 0.11.

## [L3] Derivations

Nine short derivations: two for the lottery, two for less noise and for ratios, one for observational data, two for experiments that nobody planned, one for models, and one for hidden causes.

### 1. Effect plus bias

The treated show Y(1), the others show Y(0). Put in, and take out again, what the treated would have shown without the treatment:

```math
\mathbb{E}[Y(1) \mid T=1] - \mathbb{E}[Y(0) \mid T=0] = \mathbb{E}[\,Y(1) - Y(0) \mid T=1\,] + \text{bias}
```

```math
\text{bias} = \mathbb{E}[Y(0) \mid T=1] - \mathbb{E}[Y(0) \mid T=0]
```

A lottery makes T independent of Y(0), so the second part is zero. It also makes T independent of the effect, so the treated are like everybody else, and ATT = ATE.

### 2. Where the 16 comes from

With n people in each group, the standard error is σ√(2/n). An alarm needs a difference above 1.96 standard errors. If the true effect is d, the measured one scatters around d. It lies above the limit in 80% of the tests if d is another 0.84 standard errors higher:

```math
d = (1.96 + 0.84)\,\sigma\sqrt{\frac{2}{n}} \quad\Longrightarrow\quad n = \frac{2 \cdot 2.80^2\,\sigma^2}{d^2} \approx \frac{15.7\,\sigma^2}{d^2}
```

### 3. How much CUPED takes away

For any slope θ, the difference of the means of Y − θ(X − mean) has the right expected value, because the lottery makes X equal on average. So one is free to choose the θ with the smallest variance:

```math
\mathrm{var}(Y - \theta X) = \mathrm{var}(Y) - 2\theta\,\mathrm{cov}(X,Y) + \theta^2\,\mathrm{var}(X)
```

This is a parabola in θ. Its lowest point is at θ = cov(X, Y)/var(X), the slope of a regression of Y on X. There the variance is

```math
\mathrm{var}(Y)\left(1 - \frac{\mathrm{cov}(X,Y)^2}{\mathrm{var}(X)\,\mathrm{var}(Y)}\right) = \mathrm{var}(Y)\,(1 - \rho^2)
```

Instead of one column one can subtract the prediction of any model that was trained on data from before the test. Then its R² takes the place of ρ².

### 4. The error of a ratio

Let y be the dollars and x the orders of a customer. Revenue per order is R = mean(y)/mean(x), and r is its true value. Then

```math
R - r = \frac{\bar{y} - r\,\bar{x}}{\bar{x}}
```

In the numerator stands an ordinary mean, namely of y − r x over the customers, and its expected value is 0. With many customers the denominator hardly moves. So

```math
\mathrm{var}(R) \approx \frac{\mathrm{var}(y - r\,x)}{n\,\bar{x}^2}
```

where n counts the customers. The number of orders appears nowhere.

### 5. Weights and mixtures are the same

Take the weighted mean of the treated, and look at every kind of person s separately. A share e(s) of them is treated:

```math
\mathbb{E}\left[\frac{T\,Y}{e(S)}\right] = \sum_s P(s)\,\frac{e(s)\,\mathbb{E}[Y \mid T=1, s]}{e(s)} = \sum_s P(s)\,\mathbb{E}[Y \mid T=1, s]
```

The weight takes away exactly what the choice of the treatment has brought in. That is why both ways gave 83.3% for the kidney stones.

### 6. The difference of the differences

Say that without the treatment, every group has a level of its own, and every year moves all groups by the same amount. Then

|  | Before | After | Change |
| --- | --- | --- | --- |
| Treated group | a + u | a + v + effect | v − u + effect |
| Other group | b + u | b + v | v − u |

The difference of the changes is the effect. The levels a and b may be as different as they like. Only the movement must be the same, and this depends on the scale. In numbers, the new water saved 56.9 people per 10,000. In ratios, the deaths fell to 65% on one side and rose to 109% on the other. Both cannot be parallel at the same time.

### 7. Who reacts to a push?

A lottery Z pushes people to take D. There are those who always take it, those who never do, and a share c who take it only if they are pushed. Assume that nobody does the opposite, and that Z reaches the outcome only through D. Then the push changes nothing for the first two kinds, and

```math
\frac{\mathbb{E}[Y \mid Z=1] - \mathbb{E}[Y \mid Z=0]}{\mathbb{E}[D \mid Z=1] - \mathbb{E}[D \mid Z=0]} = \frac{c \cdot \text{effect on those who react}}{c}
```

The answer holds for the people who react, and for nobody else (Angrist, Imbens and Rubin, 1996).

### 8. Remainder against remainder

Let the treatment add τ, and let the other columns do anything: Y = τT + g(X) + noise. Predict both sides from X, and subtract. With m(X) for the predicted outcome and e(X) for the chance of being treated,

```math
Y - m(X) = \tau\,\big(T - e(X)\big) + \text{noise}
```

The unknown g has disappeared. What remains is a regression with one column (Robinson, 1988). For linear models, this is what “holding X fixed” means in 12.1. If τ is allowed to depend on X, the same line gives a loss for uplift models, the R-learner (Nie and Wager, 2021).

### 9. What a hidden cause does

A hidden yes-or-no cause adds g to the outcome. Among the treated it is more frequent than among comparable others, by a share d. Then the comparison is wrong by exactly g · d. A dangerous cause must do both: act strongly, and be unevenly spread.

For risks there is a famous version. Smokers get lung cancer about ten times as often as others. In the 1950s, some statisticians blamed an unknown gene. Cornfield and others (1959) replied that such a gene would have to be at least ten times as frequent among smokers. Nobody had seen anything like it. VanderWeele and Ding (2017) turned this into a formula: a hidden cause can explain a risk ratio RR only if it is tied to both sides with a ratio of at least RR + √(RR(RR − 1)), the **E-value**.

## [L3] In practice

Nine cases. The first five are about experiments, and how to read them. The next two do without a lottery. The eighth asks for whom something works, and the last is about customers who get in each other’s way.

### 1. An experiment from start to finish: email\_test.py

In 2008, Kevin Hillstrom published an experiment of a shop. A lottery put 64,000 customers into three groups. One group got an e-mail about men’s clothes, one got an e-mail about women’s clothes, and one got nothing. Then the shop watched for two weeks.

**Before: is the test large enough?**

| What is measured | Without a mail | Effect to be found | Customers needed per group |
| --- | --- | --- | --- |
| Visits to the website | 10.6% | 1 point more | 14,898 |
| Purchases | 0.57% | 0.1 points more | 89,377 |
| Spending per customer | $0.65 | $0.10 more | 210,800 |

Each group has about 21,300 customers. This is enough for visits, and far too few for small changes in spending. What matters most is usually the hardest to measure.

**During: is the lottery all right?** The groups have 21,306, 21,307 and 21,387 customers. Nine out of ten fair lotteries are more uneven than this (p = 0.90). If this number is tiny, say below 0.001, something is broken, and no result of the test can be trusted. A typical reason: the new page loads slowly, and some of its visitors leave before they are counted. The ten columns from before the test look alike too, to within 0.017 standard deviations.

**After: what happened?**

|  | Visits | Purchases | Spending per customer |
| --- | --- | --- | --- |
| No mail | 10.6% | 0.57% | $0.65 |
| The men’s mail adds | 7.7 points (7.0 to 8.3) | 0.68 points (0.50 to 0.86) | $0.77 (0.49 to 1.05) |
| The women’s mail adds | 4.5 points (3.9 to 5.2) | 0.31 points (0.15 to 0.47) | $0.42 (0.17 to 0.68) |

In brackets are the 95% intervals. Both mails work, and the one about men’s clothes works better. The intervals for the money are wide, because few customers buy, and some of them buy a lot.

A trap is close by. Spending *per buyer* is $113.53 with the men’s mail and $114.00 without any mail. Does the mail not work after all? This is no experiment any more. The mail decides who becomes a buyer, so the buyers of the two groups are different people. Always count everybody who was in the lottery.

### 2. The same customers, less noise: less\_noise.py

In half a year, the customers of the record shop spent $20.20 on average, with a standard deviation of $81.87. Most of them, 77%, bought nothing, and a few bought a lot. An effect of 10% is two dollars, hidden in all this noise. But the shop knows what the same people bought before:

| Taken from the past | Correlation with the spending in the test | Variance that is left |
| --- | --- | --- |
| December 1997 | 0.44 | 81% |
| The last three months of 1997 | 0.68 | 54% |
| All of 1997 | 0.67 | 56% |

less\_noise.py draws lots 4,000 times. Once nothing happens, and once the treated spend 10% more:

|  | False alarms | The 10% are found | Standard error |
| --- | --- | --- | --- |
| Plain difference | 4.9% | 43.9% | $1.09 |
| CUPED | 5.1% | **67.4%** | $0.82 |

![less_noise.csv from less_noise.py · 23,570 customers of a record shop, 4,000 lotteries](images/3-less-noise.png)

*less\_noise.csv from less\_noise.py · 23,570 customers of a record shop, 4,000 lotteries*

Two lines of code are worth as much as 80% more customers. There is one condition: the column must come from before the test. Exercise 8 shows what happens otherwise. The effect disappears.

### 3. Who was in the lottery? wrong\_unit.py

Revenue per order is a popular number. The shop has 69,659 orders, so why not compare the orders of the two groups? Because the lottery drew customers. One of them ordered 217 times, and all 217 orders fall into the same group. Here are 2,000 tests in which nothing happens at all:

| False alarms at 5% | Orders as rows | Customers as rows |
| --- | --- | --- |
| Dollars per order | 36.1% | 4.4% |
| Records per order | 39.4% | 4.5% |
| Share of orders above $50 | 33.2% | 5.0% |

A third of all tests would report something that is not there. compare\_ratio computes the same ratio, but takes its error from the customers. The rule is simple: **what was drawn by lot is a row.** If the lottery drew schools, cities or days, then the rows are schools, cities or days.

### 4. Looking every day: peeking.py

The customers enter the test one after another. After every 1,000, somebody looks at the result, and stops at the first p-value below 5%. Again, nothing is different between the groups. This is the share of tests with an alarm so far:

| Looks | 1 | 2 | 5 | 10 | 23 |
| --- | --- | --- | --- | --- | --- |
| Usual limit, 1.96 | 4.1% | 7.5% | 13.4% | 18.1% | **24.6%** |
| Limit for any time | 0.0% | 0.0% | 0.0% | 0.2% | **0.8%** |

![peeking.csv from peeking.py · 4,000 tests with customers of the record shop](images/4-peeking.png)

*peeking.csv from peeking.py · 4,000 tests with customers of the record shop*

Who looks often enough will find something. The function anytime sets a higher limit: 4.89 standard errors at the first look, and 3.04 at the last. Then the promise holds for all looks together. It has a price:

| True effect | Found with one look at the end | Found with the limit for any time | Customers needed until then, on average |
| --- | --- | --- | --- |
| 10% | 41.8% | 15.1% | 21,819 |
| 20% | 91.8% | 71.7% | 16,246 |
| 30% | 99.9% | 98.3% | 10,158 |
| 50% | 100% | 100% | 5,344 |

Small effects get lost, and large ones are found with a quarter of the customers. So the two belong together: one look at the end for the decision, and the limit for any time as a brake. A change that hurts the customers must not run until the last day.

### 5. What is a winner worth? winners.py and subgroups.py

A p-value below 5% does not mean that the result is right with 95% certainty. It depends on how many ideas are good. In winners.py, the good ones raise the spending by 10%, and the others do nothing:

| Winners that are no good | One idea in ten works | One idea in three works |
| --- | --- | --- |
| Plain difference | **35%** | 11% |
| CUPED | 26% | 7% |

One in ten is no exaggeration. Kohavi, Deng and Vermeer (2022) collected such rates: a third of the ideas at Microsoft improved what they were meant to improve, 15% at Bing, and 8% in the search of Airbnb.

The real winners have a problem too. They look like +15.0% instead of +10%. This test is a little small, so an idea gets over the limit only with some luck, and the luck is part of the result. With CUPED, they look like +12.2%. Whoever adds up the winners of a year promises too much.

**The best group.** After a test, somebody always asks where it worked best. subgroups.py looks for the best group in one half of the customers, and then at the same group in the other half. The men’s mail brings 7.7 extra visits per 100 customers:

| Groups looked at | Extra visits in the best group | The same group in the other half |
| --- | --- | --- |
| 30 | 13.5 | 12.0 |
| 295 | 22.1 | 8.2 |
| 930 | 27.8 | 10.5 |

The more groups, the better the best one looks, and the less is left of it. Choose on one half, and believe the other.

### 6. Can statistics replace the lottery? programme.py

Back to the job programme. LaLonde had an idea in 1986. Throw away the men who lost the lottery, take the survey instead, and see whether statistics can find the right answer, $1,794. Here eight columns are held fixed, among them age, school and the earnings of two years. The numbers are the effect on the treated in dollars, with one standard error in brackets:

| Method | Earnings in 1978, with the losing lot | Earnings in 1978, with the survey | Earnings in 1975, with the survey |
| --- | --- | --- | --- |
| Plain difference | 1,794 (671) | −8,498 (583) | −12,119 (248) |
| Regression | 1,595 | 1,199 | −1,083 |
| Prediction | 1,904 (607) | 1,274 (606) | −1,038 (245) |
| Twins: the most similar man | 1,441 | 2,125 | −1,426 |
| Weights | 1,766 (688) | 1,549 (759) | −1,392 (503) |
| Doubly robust, linear | 1,837 (782) | 1,389 (796) | −1,505 (523) |
| Doubly robust, boosting | 2,183 (697) | 1,459 (917) | −1,112 (274) |

The third column looks like a triumph. All six methods bring −8,498 close to the truth. Many papers stop here.

The last column asks the same six for the effect on the earnings of **1975**, before the programme began. The right answer is 0, because nothing can change the past. This is a **placebo test**. All six find a loss of 1,000 to 1,500 dollars. So the men in the survey differ in something that the columns do not show, and the good numbers for 1978 were partly luck. With the men who lost the lottery, the same test gives between 137 and 265 dollars, well inside the noise.

![programme.csv from programme.py · 185 men in the programme, 15,992 men in the survey](images/5-programme.png)

*programme.csv from programme.py · 185 men in the programme, 15,992 men in the survey*

Imbens and Xu (2025) repeated this with every modern method. If similar men are compared, all methods agree. But agreement does not make them right. Before anybody believes an effect without a lottery, it should have survived a placebo test.

### 7. Experiments that nobody planned: natural\_experiments.py

**A sharp border.** Does it help to hold the seat? After a victory, a party wins 68.4% of the votes at the next election to the US House, and after a defeat 38.5%. But it wins where it is strong anyway. So look only at close elections, where a few votes decided:

| Elections used | Step at 50% | Number of elections |
| --- | --- | --- |
| Within 5 points of the border | +9.2 points ± 1.6 | 2,441 |
| Within 10 points | +9.5 points ± 1.2 | 4,783 |
| Within 20 points | +9.6 points ± 0.9 | 8,854 |

![elections.csv from natural_experiments.py · 11,735 elections to the US House · lines fitted within 20 points of the border](images/6-elections.png)

*elections.csv from natural\_experiments.py · 11,735 elections to the US House · lines fitted within 20 points of the border*

The districts just above and just below 50% are alike, and still the votes jump by nine to ten points. Here too, one can ask for effects that cannot exist. At 35%, 40%, 60% and 65% nothing is decided, and the steps there lie between −0.6 and +0.7 points.

**A push.** What is one more visit to the website worth? Visitors without a mail spent $6.15 on average. But they came on their own, so they are not the people whom a mail brings. The e-mail experiment helps. The men’s mail added 0.0766 visits and $0.77 per customer, so an added visit is worth 0.770/0.0766 = **$10.05 ± 3.67**. The women’s mail gives $9.38 ± 5.58. This holds only if the mails work through visits alone. If they also make people buy more who would have come anyway, the number is too high.

### 8. Whom should the shop write to? who\_gets\_it.py and policy.py

First a small table. The customers are sorted by what they had bought before, and ± gives the 95% interval:

| Extra visits per 100 customers | Bought women’s clothes | Bought men’s clothes | Bought both |
| --- | --- | --- | --- |
| Women’s mail | 7.4 ± 1.0 | **1.1** ± 0.9 | 7.1 ± 2.5 |
| Men’s mail | 7.1 ± 1.0 | 6.9 ± 1.0 | 13.4 ± 2.5 |

The women’s mail does almost nothing for customers who only buy men’s clothes. The men’s mail works for everybody. Now the models learn on one half of the customers, and are judged on the other half. This is the area above a random order, in visits per 1,000 customers. From here on, ± is the standard deviation over the random halves:

| Who gets the mail first? | Women’s mail | Men’s mail |
| --- | --- | --- |
| Two linear models | 7.4 ± 0.9 | 1.8 ± 0.7 |
| Two boosted models | 6.7 ± 1.0 | 1.2 ± 1.4 |
| Crossed (X-learner) | 7.4 ± 0.9 | 1.4 ± 1.3 |
| **The table above, 3 lines** | 7.4 ± 1.0 | 2.1 ± 0.8 |
| Who visits anyway | 2.6 ± 0.6 | 3.6 ± 1.0 |
| Random numbers | 0.1 ± 1.2 | 0.2 ± 1.2 |

For the women’s mail, the choice is worth something: half of the mails bring 80% of the extra visits. But three lines of a table do this as well as any model. For the men’s mail, no model finds much, because there is not much to find. And if one asks for dollars instead of visits, the noise is about as large as the result.

![uplift.csv from who_gets_it.py · 42,693 customers, learned on one half and judged on the other, mean of ten splits](images/7-uplift.png)

*uplift.csv from who\_gets\_it.py · 42,693 customers, learned on one half and judged on the other, mean of ten splits*

**Is it worth choosing at all?** policy.py compares whole rules. A rule is judged by the customers who got, by chance, exactly what it wants for them:

| Rule | Visits per 1,000 customers |
| --- | --- |
| No mail | 106.3 |
| One of the three by lot | 146.1 |
| Women’s mail for everybody | 151.8 |
| **Men’s mail for everybody** | **182.8** |
| The better mail, by the table | 183.3 |
| The better mail, by a boosted model | 181.2 |

The model gains nothing over the simplest good rule: the difference is −1.5 ± 2.8. A beautiful uplift curve does not mean that a choice pays. Always compare it with the best single action for everybody.

### 9. Customers who get in each other’s way: marketplace.py

A taxi app gives a coupon to half of its riders, and they ask for 20% more rides. But all riders share the same 480 cars, and in a quarter of the hours there are too few. Then a rider with a coupon takes the car away from a rider without one. In this simulated city the truth is known. If everybody has a coupon, there are 11.6% more rides than if nobody has one.

| What the lottery draws | Effect found | Standard error |
| --- | --- | --- |
| Riders | +20.0% | 0.5% |
| Blocks of four hours, for the whole city | **+11.5%** | 0.7% |

The first test is precise and wrong. More riders would make it even more precise, and just as wrong. The second test gives everybody a coupon in some blocks of four hours, and nobody in the others. Such a **switchback test** compares the two worlds that one wants to know about (Bojinov, Simchi-Levi and Zhao, 2023). The same problem appears wherever people share something: an advertising budget, a delivery fleet, the seats of a theatre, or their friends in a social network.

### Common mistakes

| Mistake | What happens | Better |
| --- | --- | --- |
| Hold every column fixed that one has | A coupon worth +1 looks like −0.59 | Draw the graph first |
| Take the model with the best fit | The best fit got the sign of the effect wrong | Fit says nothing about causes |
| Stop at the first good p-value | 24.6% false alarms | A fixed end, or a limit for any time |
| Treat orders as rows | 36% false alarms | What was drawn by lot is a row |
| Compare only the buyers | The treatment decides who buys | Count everybody who was in the lottery |
| Use CUPED with a column from the test | −0.09 instead of 2.02 dollars | Only columns from before |
| Read “not significant” as “no effect” | A test with 44% power misses more than half | Show the interval |
| Believe the best of 295 groups | 22.1 becomes 8.2 | Look again on new people |
| Trust methods because they agree | Six methods agreed on a loss of more than 1,000 dollars that cannot exist | Placebo test |
| Read all coefficients of a regression as effects | Only the treatment was made comparable | One question, one graph, one regression |
| Draw riders by lot when they share cars | +20.0% instead of +11.6% | Draw hours or cities |

## [L3–L4] Rust

The lottery of an experiment runs inside the product. Every page asks it for a group, so it must be fast, and it must give the same answer on every server. The crate causal-rs has no dependencies.

| Module | What it does |
| --- | --- |
| lottery.rs | The group of a customer, without storing it |
| sums.rs | Six numbers per group: effect, CUPED, ratio, interval for any time |
| graph.rs | Fair sets of columns. A set of nodes is one number |
| forest.rs | A causal forest with honest trees |
| uplift.rs | The area under the uplift curve |
| rows.rs, random.rs, parallel.rs | A flat table, random numbers, work on all cores |

### A lottery without a memory: lottery.rs

```rust
//! The lottery. A customer gets the same group every time and on every machine, and nobody
//! has to store it. Tests with different names do not disturb each other.

/// Shares are given in parts of 10,000.
pub const ALL: u32 = 10_000;

pub struct Test<'a> {
    pub name: &'a str,
    /// The share of the customers who take part.
    pub traffic: u32,
    /// How the others are divided into groups.
    pub shares: &'a [u32],
}

/// 64 bits that look random and depend only on the input: FNV-1a over the bytes, then the
/// mixing steps of SplitMix64.
fn mix(bytes: impl Iterator<Item = u8>) -> u64 {
    let mut hash = bytes.fold(0xCBF2_9CE4_8422_2325, |hash: u64, byte| {
        (hash ^ u64::from(byte)).wrapping_mul(0x0100_0000_01B3)
    });
    hash = (hash ^ (hash >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    hash = (hash ^ (hash >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    hash ^ (hash >> 31)
}

impl Test<'_> {
    /// A number below 10,000. Every purpose has a lottery of its own.
    fn draw(&self, purpose: u8, customer: &str) -> u32 {
        let bytes = self.name.bytes().chain([0, purpose]).chain(customer.bytes());
        ((u128::from(mix(bytes)) * u128::from(ALL)) >> 64) as u32
    }

    /// The group of a customer, or nothing for a customer who does not take part.
    pub fn group(&self, customer: &str) -> Option<usize> {
        if self.draw(0, customer) >= self.traffic {
            return None;
        }
        let (place, mut end) = (self.draw(1, customer), 0);
        self.shares.iter().position(|share| {
            end += share;
            place < end
        })
    }
}
```

The group depends on nothing but the names of the test and of the customer. Three things follow. No server has to look up who belongs where. A customer who has signed in sees the same page on every device. And two tests know nothing of each other, because the name of the test goes into the mixture. There are two draws, one for “who takes part” and one for “which group”. So a test can grow from 5% of the customers to all of them, and nobody changes the group.

### Six numbers per group: sums.rs

```rust
//! What an experiment has to remember about a group: six numbers. `y` is what counts. `x` is
//! what was known before (for CUPED), or the lower part of a ratio.

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Sums {
    pub count: f64,
    pub x: f64, // means
    pub y: f64,
    xx: f64, // squares and products around the means
    xy: f64,
    yy: f64,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Effect {
    pub value: f64,
    pub error: f64,
}

impl Sums {
    /// One more customer (Welford's method).
    pub fn add(&mut self, x: f64, y: f64) {
        self.count += 1.0;
        let (dx, dy) = (x - self.x, y - self.y);
        self.x += dx / self.count;
        self.y += dy / self.count;
        self.xx += dx * (x - self.x);
        self.xy += dx * (y - self.y);
        self.yy += dy * (y - self.y);
    }

    /// Two parts of a group together, for example from two servers.
    pub fn merge(self, other: Self) -> Self {
        let count = self.count + other.count;
        let part = if count > 0.0 { other.count / count } else { 0.0 };
        let (dx, dy) = (other.x - self.x, other.y - self.y);
        let weight = self.count * part;
        Self {
            count,
            x: self.x + dx * part,
            y: self.y + dy * part,
            xx: self.xx + other.xx + dx * dx * weight,
            xy: self.xy + other.xy + dx * dy * weight,
            yy: self.yy + other.yy + dy * dy * weight,
        }
    }

    /// The variance of the mean of y - slope · x.
    fn variance(&self, slope: f64) -> f64 {
        let squares = self.yy - 2.0 * slope * self.xy + slope * slope * self.xx;
        squares / (self.count - 1.0) / self.count
    }
}

fn difference(a: &Sums, b: &Sums, slope: f64) -> Effect {
    let value = a.y - b.y - slope * (a.x - b.x);
    Effect { value, error: (a.variance(slope) + b.variance(slope)).sqrt() }
}

/// The difference of the means.
pub fn plain(a: &Sums, b: &Sums) -> Effect {
    difference(a, b, 0.0)
}

/// The same without what the past explains (CUPED).
pub fn without_past(a: &Sums, b: &Sums) -> Effect {
    let all = a.merge(*b);
    difference(a, b, if all.xx > 0.0 { all.xy / all.xx } else { 0.0 })
}

/// The difference of two ratios such as revenue per order (delta method).
pub fn ratio(a: &Sums, b: &Sums) -> Effect {
    let [p, q] = [a, b].map(|group| group.y / group.x);
    let variance = a.variance(p) / a.x.powi(2) + b.variance(q) / b.x.powi(2);
    Effect { value: p - q, error: variance.sqrt() }
}

/// Half the width of an interval that is right at all looks together.
pub fn anytime(effect: Effect, people: f64, planned: f64, alpha: f64) -> f64 {
    let start = planned / 8.2;
    let looks = (1.0 + start / people) * ((1.0 + people / start) / (alpha * alpha)).ln();
    effect.error * looks.sqrt()
}
```

Count, two means, and three sums of squares are enough for everything in the first four cases. Every server counts its own customers, and merge gives exactly what a single server would have counted. The variance of y − slope · x serves twice: with the slope of CUPED, and with the ratio itself in the place of the slope (derivation 4).

### Sets as numbers: graph.rs

```rust
//! Causal graphs with up to 64 nodes. A set of nodes is one number with 64 bits.

pub type Set = u64;

pub struct Graph {
    /// The direct causes of every node.
    causes: Vec<Set>,
}

fn members(mut set: Set) -> impl Iterator<Item = usize> {
    std::iter::from_fn(move || {
        let first = set.trailing_zeros() as usize;
        set &= set.wrapping_sub(1);
        (first < 64).then_some(first)
    })
}

/// Follows the links from a set until nothing new turns up.
fn spread(links: &[Set], start: Set, blocked: Set) -> Set {
    let (mut found, mut new) = (blocked, start & !blocked);
    while new != 0 {
        found |= new;
        new = members(new).fold(0, |all, node| all | links[node]) & !found;
    }
    found
}

impl Graph {
    pub fn new(nodes: usize, arrows: &[(usize, usize)]) -> Self {
        let mut causes = vec![0; nodes];
        arrows.iter().for_each(|&(from, to)| causes[to] |= 1 << from);
        Self { causes }
    }

    /// Are all paths between a and b blocked if some nodes are held fixed (d-separation)?
    pub fn separated(&self, a: usize, b: usize, fixed: Set) -> bool {
        let keep = spread(&self.causes, 1 << a | 1 << b | fixed, 0);
        let mut links = [0; 64];
        for node in members(keep) {
            let family = self.causes[node] | 1 << node;
            members(family).for_each(|member| links[member] |= family);
        }
        spread(&links, 1 << a, fixed) & 1 << b == 0
    }

    /// All smallest sets of columns that make a comparison fair (backdoor criterion).
    pub fn fair_sets(&self, cause: usize, effect: usize, hidden: Set) -> Vec<Set> {
        let mut cut = Self { causes: self.causes.clone() };
        cut.causes.iter_mut().for_each(|causes| *causes &= !(1 << cause));
        let taken = hidden | 1 << cause | 1 << effect;
        let allowed: Vec<Set> = (0..self.causes.len())
            .filter(|&node| taken & 1 << node == 0)
            .filter(|&node| spread(&self.causes, 1 << node, 0) & 1 << cause == 0)
            .map(|node| 1 << node)
            .collect();
        let mut fair: Vec<Set> = Vec::new();
        for size in 0..=allowed.len() {
            choose(&allowed, size, 0, &mut |chosen| {
                let smaller = fair.iter().any(|known| known & chosen == *known);
                if !smaller && cut.separated(cause, effect, chosen) {
                    fair.push(chosen);
                }
            });
        }
        fair
    }
}

/// Calls `visit` with every set of `size` nodes, added to `chosen`.
fn choose(nodes: &[Set], size: usize, chosen: Set, visit: &mut impl FnMut(Set)) {
    if size == 0 {
        return visit(chosen);
    }
    for (i, node) in nodes.iter().enumerate().take(nodes.len() + 1 - size) {
        choose(&nodes[i + 1..], size - 1, chosen | node, visit);
    }
}
```

The steps are those of graph.py. But a set of up to 64 nodes is a single number, and to unite two sets is a single instruction. This makes the search more than a hundred times as fast.

### Trees that look for differences: forest.rs

A random forest (12.9) predicts outcomes. A **causal forest** looks for groups in which the treatment works differently (Wager and Athey, 2018). Two changes make one out of the other. The first is the cut. Here is the function that chooses it:

```rust
    /// The cut that makes the effects on its two sides as different as possible.
    fn best(&mut self, rows: &[u32]) -> Option<(usize, u8)> {
        let (mut best, mut most) = (None, 0.0);
        for j in self.random.choose(self.settings.columns, self.columns.len()) {
            let Column { codes, cuts } = &self.columns[j];
            let mut bins = [Group::default(); BINS];
            for i in rows.iter().map(|&i| i as usize) {
                let (bin, side) = (&mut bins[usize::from(codes[i])], usize::from(self.treated[i]));
                bin.count[side] += 1.0;
                bin.sum[side] += self.y[i];
            }
            let whole = bins.iter().fold(Group::default(), |sum, bin| sum.plus(bin, 1.0));
            let mut left = Group::default();
            for (code, bin) in bins[..cuts.len()].iter().enumerate() {
                left = left.plus(bin, 1.0);
                let right = whole.plus(&left, -1.0);
                let sides = left.count.iter().chain(&right.count);
                let gain = left.size() * right.size() * (left.effect() - right.effect()).powi(2);
                if sides.copied().all(|n| n >= self.settings.leaf) && gain > most {
                    (best, most) = (Some((j, code as u8)), gain);
                }
            }
        }
        best
    }
```

A Group counts the people with and without the treatment, and adds up their outcomes. A cut is good if both sides are large, and if the treatment does something different on each of them.

The second change is **honesty**. If the same rows choose the cut and measure the effect, every tree repeats the mistake of case 5, where the best group looked too good. So one half of the rows of a tree chooses the cuts, and the other half fills the leaves. For a new customer, the leaves of all trees are laid together, each with the same weight. The difference of the two means in this crowd of similar people is the answer (Athey, Tibshirani and Wager, 2019).

### Tests

Fourteen tests run in cargo test. A lottery with the shares 50%, 30% and 20% gives groups of the right size. More traffic changes nobody’s group. If two tests both divide the customers into halves, a quarter of them are in the first half of both, as it should be. The numbers of the worked example come out: 2.00 ± 1.87 and 2.00 ± 0.41. Two servers count the same as one. Chain, fork and collider behave as in the table, and the coupon needs only loyalty. The forest finds a group that gains 1, and it finds nothing where nothing is. The number of threads does not change a single effect.

### What the Rust runs show

The program first compares itself with Python. Effects, errors, CUPED, the ratio and the interval for any time differ by at most 4 · 10⁻¹³. A graph with 16 nodes has the same five fair sets. All times are ranges over four runs:

| Task | Python | Rust, one thread | Rust, two threads |
| --- | --- | --- | --- |
| One draw of the lottery | 549–886 ns | 10.8–12.3 ns |  |
| One more customer in the six numbers | 3.5–5.4 ns, NumPy | 5.3–5.4 ns |  |
| 4,000 lotteries with 23,570 customers | 3.7–4.5 s | 468–483 ms | 315–336 ms |
| Fair sets of a graph with 16 nodes | 64–124 ms | 0.48–0.57 ms |  |
| Causal forest, 500 trees learn from 21,346 customers |  | 195–231 ms | 113–154 ms |
| The forest predicts 21,347 customers |  | 227–245 ms | 126–149 ms |

For the sums, NumPy is as fast as Rust. It works on whole columns in compiled code. The Rust version takes one customer at a time, as a running service has to.

Was the forest worth it? For the women’s mail, its area above a random order is 6.8 ± 0.5 visits per 1,000 customers. On the same halves, the table with three lines reaches 7.0 ± 0.7. The forest finds the group that everybody can see, and nothing more.

### Why no published crate

Crates for causal inference exist. But the three that do this work were between one week and two months old when this chapter was written, in December 2026. Two of them had been downloaded fewer than 200 times. Such a package may be good, but few people have looked at it yet, and it runs with all the rights of your account. Chapter [0.9](../../part-00-orientation/09-your-workstation.md) shows how to judge a new package. So the comparison with the code of other people is made in Python, with tea-tasting, DoubleML and rdrobust.

## [L4] Theory and proofs

Seven results. The first is about the lottery, the next two about graphs, the fourth about models, the fifth about what no data can tell, the sixth about looking often, and the last about uplift.

### 1. A lottery is right on average, and its error is honest

Take n fixed people. Each has two fixed outcomes, y(1) and y(0). Nothing is random but the lottery, which draws n₁ of them. The treated show a random sample of the list y(1), so their mean is right on average. The same holds for the others and the list y(0). So the difference of the means is right on average, without any assumption about the people.

**Its variance** (Neyman, 1923). Let c = y(1)/n₁ + y(0)/n₀ for each person. The difference of the means is the sum of c over the treated, minus a constant. The sum of n₁ values, drawn without putting any back, has the variance (n₁n₀/n) · S², where S² is the variance of the list c. Multiplying this out gives

```math
\mathrm{var} = \frac{S_1^2}{n_1} + \frac{S_0^2}{n_0} - \frac{S_\tau^2}{n}
```

S₁² and S₀² are the variances of the two lists, and Sτ² is the variance of the effects of the single people. Nobody can estimate the last term, because no person shows both outcomes. The usual formula leaves it out. So the interval is a little too wide if the treatment works differently on different people, and never too narrow because of it.

### 2. Why the graph may choose the columns

A graph says how the world makes the data: every node is drawn, given its direct causes. So the probability of a row is a product with one factor per node. To *set* the treatment to t means to remove its own factor and to leave all others as they are. Let p be the direct causes of the treatment. Then

```math
P(\text{row} \mid \text{set } t) = \frac{P(\text{row})}{P(t \mid p)}
```

Add this up over all nodes but the outcome y and the causes p. In the numerator, P(y, t, p) = P(y | t, p) · P(t | p) · P(p) remains, and one factor cancels:

```math
P(y \mid \text{set } t) = \sum_{p} P(p)\; P(y \mid t, p)
```

This is the mixture from the formal setup. So **the direct causes of the treatment are always enough.** Whoever knows how the treatment is handed out needs no other column. For a coupon, ask the person who wrote the rule.

Other sets do the same if they block every path that starts with an arrow into the treatment, and if the treatment changes none of them. Pearl (1995) proves this for all graphs.

### 3. A common effect makes strangers depend on each other

Let A and B be two independent causes, each present in half of the cases. K happens if at least one of them is present. Look only at the cases with K. If A is absent, B must be present. If A is present, B is present in half of the cases. So among the cases with K, the two causes depend on each other, although they have nothing to do with each other.

This has puzzled doctors for decades. In the United States in 1991, babies of mothers who smoke were born too light more often, and they died more often. But among the babies who were **too light**, those of smokers died less often, at 0.79 times the rate of the others (Hernández-Díaz, Schisterman and Hernán, 2006). Does smoking protect small babies? No. A low weight is a common effect of smoking and of other causes, some of them much worse, such as birth defects. If a small baby has a mother who does not smoke, there is another reason, and it is often a worse one. The weight is a consequence of the treatment, so it must not be held fixed.

### 4. Two chances, and why the error is so small

Let m be the true mean outcome of the treated with columns x, and e the true chance of being treated. The models say m̂ and ê. The doubly robust estimate of E\[Y(1)\] has the expected value

```math
\mathbb{E}\left[\hat{m} + \frac{e}{\hat{e}}\,(m - \hat{m})\right]
```

Subtract the truth, which is E\[m\]:

```math
\text{error} = \mathbb{E}\left[\frac{(\hat{m} - m)\,(\hat{e} - e)}{\hat{e}}\right]
```

It is a **product** of two errors. If one of them is zero, so is the product. In two\_chances.py the true effect is 1, and one model or the other does not know an important shape:

| Which model is right? | Predictions only | Weights only | Doubly robust |
| --- | --- | --- | --- |
| Both | 1.00 | 0.97 | 1.00 |
| Only the chance | 1.90 | 0.97 | **0.96** |
| Only the outcome | 1.00 | 1.89 | **1.00** |
| Neither | 1.90 | 1.89 | 1.90 |

The product also explains why flexible models are allowed. If both errors shrink like n^(−1/4), which is slow, the product shrinks like n^(−1/2). That is as fast as the noise of any mean.

This needs models that have not seen the row. Otherwise the noise of the row is already in the prediction, and m̂ − m is no longer independent of it. Boosted trees show the difference:

| Boosted trees that | Mean | Claimed error | True error | 95% intervals that contain 1 |
| --- | --- | --- | --- | --- |
| have seen the rows | 1.05 | 0.056 | 0.069 | **79%** |
| have not seen them | 1.01 | 0.079 | 0.075 | 95% |
| Predictions alone | 1.09 | None | 0.069 |  |

### 5. Three worlds, one table

Some people take a pill, and nobody drew lots. This is all the data:

|  | Well | Ill |
| --- | --- | --- |
| Pill | 40% | 10% |
| No pill | 25% | 25% |

Of those with the pill, 80% are well, and of the others 50%. Now let half of all people be careful, and half not. Three worlds give exactly this table:

|  | Who takes the pill (careful, others) | Well with it | Well without it | Effect on everybody |
| --- | --- | --- | --- | --- |
| World 1 | 80%, 20% | 90%, 40% | 90%, 40% | **0** |
| World 2 | 50%, 50% | 80%, 80% | 50%, 50% | **+30 points** |
| World 3 | 90%, 10% | 85%, 35% | 95%, 45% | **−10 points** |

The worlds differ only in what nobody sees. So no method can tell them apart: no larger model, and no larger table.

**What can be said without any assumption?** Half of the people took the pill, and 40% of all people were well with it. For the other half, nobody knows what the pill would have done: none of them could have been well with it, or all. So between 40% and 90% would be well if everybody took it. In the same way, between 25% and 75% would be well if nobody did. The effect lies between 40 − 75 = −35 and 90 − 25 = +65 points. For yes and no, these bounds are always exactly 100 points wide (Manski, 1990). So they always contain zero. **Without knowledge about how the treatment was chosen, data do not even tell the sign.**

### 6. An interval that is right at every moment

Let x₁, x₂, … be independent normal values with variance 1. Let S be the sum of the first n of them after subtracting the true mean. For each number λ, the quantity exp(λS − λ²n/2) is a **fair game**: whatever has happened so far, the expected next value is the present one. A mixture of fair games is again a fair game. Mix over all λ with a normal distribution of variance 1/a:

```math
M_n = \sqrt{\frac{a}{n + a}}\;\exp\left(\frac{S^2}{2(n + a)}\right), \qquad M_0 = 1
```

A fair game that starts with 1 and never becomes negative reaches 20 with a probability of at most 1/20 (Ville, 1939). For the proof, stop as soon as it reaches 20. On average one still holds at most 1, so this can happen in at most one of 20 games. With 1/α in the place of 20, the following holds for **all n at the same time**, with a probability of at least 1 − α:

```math
S^2 \lt (n + a)\,\ln\frac{1 + n/a}{\alpha^2}
```

Divide by n², take the root, and the function anytime stands there, with a as its start. Real data are not normal, but large groups make means that behave like it. Waudby-Smith and others (2024) made this exact.

**Where does 8.2 come from?** We want the interval to be narrow when the planned n is reached. With u = n/a, the width depends on (1 + 1/u) · ln((1 + u)/α²). Its derivative is zero if

```math
u = 2\ln\frac{1}{\alpha} + \ln(1 + u)
```

For α = 0.05 this gives u = 8.2. There the limit is √(1 + u) = 3.03 standard errors instead of 1.96. This is the price for looking as often as one likes.

### 7. Why uplift is so hard

An experiment has just enough people to find its effect. Now compare the effects in two halves of the people. Each half has half as many people, so each effect has twice the variance. The difference of the two has four times the variance.

So a difference between the halves that is as large as the effect itself needs **four times** as many people. If it is half as large as the effect, it needs **16 times** as many. This is one reason why the forest, the boosted trees and the X-learner did not beat a table with three lines.

For a single person, even an endless experiment says nothing. Take the four kinds of customers: 25% buy with a mail and 15% without it. This fits the table of the worked example, where the mail drives away 5%. It also fits a world in which it drives away nobody, and one in which it drives away 15% and wins 25% instead. The lottery shows both lists, but never which entries belong to the same person.

## [L4] At scale and in production

### What the parts cost

Ranges over four runs, on two cores. The uplift models learn from 21,346 customers and ten columns.

| Part | Cost |
| --- | --- |
| The group of one customer in one test | 10.8–12.3 ns in Rust, 549–886 ns in Python |
| One more customer in the six numbers | 5.3–5.4 ns in Rust |
| Two linear models for uplift | 6–8 ms to learn |
| Two boosted models | 90–100 ms |
| X-learner with boosted trees | 157–178 ms |
| Causal forest with 500 trees | 113–154 ms in Rust |

A page that takes part in 1,000 tests waits about 12 microseconds for its groups. If each test has three groups and 200 measured numbers, there are 600,000 sets of sums. With 48 bytes each, they need 29 MB. The arithmetic of experiments is cheap. The work lies in the data before it: who saw what, when did they see it, and what did they do afterwards?

### Count only those who could notice

Say a change concerns the checkout page, and one customer in ten gets there. Suppose that 10,000 people at the checkout are enough to find the effect. Then the test needs 100,000 customers, if it counts only those who get there. If it counts everybody, the effect is ten times smaller. By the formula, the test then needs 100 times 10,000 people, which is a million.

There is one condition: the rule for counting must be the same in both groups. “Reached the checkout” is fine, if the change comes only there. “Clicked the new button” is not, because the other group has no new button. The lottery check tells the difference. Run it on the customers who are counted.

### A few customers make most of the noise

In the record shop, the 24 customers who spent most are one in a thousand, and they make 47% of the variance. less\_noise.py cuts every customer off at a limit, before and during the test:

| Nobody counts for more than | Customers concerned | 10% found | The same with CUPED |
| --- | --- | --- | --- |
| No limit | 0% | 45% | 68% |
| $1,000 | 0.1% | 54% | 71% |
| **$500** | 0.4% | **59%** | **74%** |
| $200 | 2.0% | 55% | 66% |
| $100 | 5.5% | 44% | 51% |

A limit that concerns a few in a thousand helps, and a lower one cuts into the effect itself. The limit changes the question. A change that works only on the largest customers would be missed. So fix the limit before the test, and look at the largest customers separately.

### Many tests at the same time

Everybody is in many tests at once. This is no problem, because each test has a lottery of its own. Any other test is equally frequent in both groups, and adds only a little noise. The exceptions are changes that bite each other, such as white letters in one test and a white background in another. Put such tests into the same lottery, so that nobody gets both.

### Check every lottery, every day

At Microsoft, about 6% of all tests had groups of the wrong size (Fabijan and others, 2019). Typical reasons are a new page that is slower, a redirect that only one group goes through, and a filter against robots that catches more of one group. Let a program check every test every day, with a limit of 0.001. If the check fails, do not repair the numbers. Find the cause, and start again.

### Time

- **Whole weeks.** The customers of a Monday are not those of a Sunday.
- **The same window for everybody,** for example 14 days from the first visit. Otherwise the customers who came first count more.
- **The first days mislead.** People click on something because it is new, or dislike it because it is new. Look at the effect by the week in which people joined.
- **A group that waits.** Keep one customer in a hundred without all the new features for a year. The difference shows what the winners of the year are worth together.

## [L5] Architecture and trade-offs

The statistics of a test fit on one page. What makes experiments trustworthy is everything around them.

### Five questions before a test

1. **Which decision depends on it?** If nobody would act differently after a bad result, there is no need for a test.
2. **What is drawn by lot, and who shares something with whom?** Customers, if they do not disturb each other. Otherwise cities, hours or teams.
3. **Which number decides?** One, and it is named before the start. Beside it stand a few that must not get worse: complaints, cancellations, loading time.
4. **How large an effect would matter,** and how many people does that take?
5. **When does it end, and what stops it earlier?**

Write the answers down before the start. Afterwards, every result can be explained.

### The parts of a platform

| Part | What it does | In this chapter |
| --- | --- | --- |
| Register | The five answers, an owner, the dates. Tests that failed stay in it | winners.py needs the share of ideas that work |
| Lottery | The group of a customer, computed where the page is made | lottery.rs |
| Log of encounters | Who met the change for the first time, and when. Written in both groups at the same place | Count only those who could notice |
| Definitions | One definition of every number, the same for all tests | wrong\_unit.py |
| Sums | Six numbers per group, number and day | sums.rs |
| Analysis | Lottery check, CUPED, ratios, intervals | trial.py |
| Brake | Stops a test that does harm, at any time | peeking.py |

### Which method?

| Situation | Method | How to check it |
| --- | --- | --- |
| Lots can be drawn among people | A/B test with CUPED | Lottery check |
| People share something | Draw cities or hours by lot | Blocks of another length |
| Everybody will get it in the end | Draw the order by lot | The groups before their turn |
| It can only be offered | Offer it by lot, then divide by the share that accepts | Does the offer work in any other way? |
| A rule has a sharp border | Compare just above and just below | False borders. Do people crowd on one side? |
| Some regions changed, others did not | Difference of differences | Did they move in parallel in the years before? |
| All common causes are known and written down | Doubly robust | Placebo test, table of hidden causes |
| None of these | State bounds, or say “we do not know” |  |

Go down the list only as far as necessary. Each line needs more faith than the one before.

### Which library?

| Library | Good for | Remarks |
| --- | --- | --- |
| tea-tasting 2.0 | A/B tests with CUPED and ratios, on a table or inside a database | First choice for tests |
| DoubleML 0.11 | Double machine learning with any scikit-learn model | Agrees with adjust.py |
| statsmodels 0.15, linearmodels 7.1 | Regressions, difference of differences, instruments |  |
| rdrobust 2.1 | Sharp borders, with a good choice of the width | Agrees with natural.py |
| DoWhy 0.14 | From a graph to an estimate, with tests that try to refute it | Not used in this chapter |
| EconML, CausalML | Uplift and causal forests | No current version for Python 3.15 in December 2026 |

### Two warnings from advertising

An advertisement is shown to people who are likely to buy. So those who have seen it buy more, with or without it. **eBay** ran large experiments in which it switched its search advertisements off (Blake, Nosko and Tadelis, 2015). Those for searches with the name of the shop had no measurable effect in the short run, because these customers came anyway. Over all advertisements, the return was negative on average. Analyses without an experiment had reported many times more.

Can better statistics find this out without an experiment? Gordon, Moakler and Zettelmeyer (2023) took 663 advertising experiments at Facebook and hid the lottery. They had more than 5,000 columns per person, and modern methods such as double machine learning. For the first steps towards a purchase, the experiments showed a median effect of +29%. Double machine learning said +83%. Even that much data did not contain what mattered.

### The law in the European Union

This is an overview and no legal advice.

**Cookies.** A cookie that remembers the group of a visitor normally needs consent (ePrivacy Directive, Article 5(3)). France exempts the pure measurement of an audience, tests of this kind included, under strict conditions. Other countries, such as Ireland, ask for consent. A lottery with the customer number, on the server and for people who have signed in, needs no cookie. It is still a use of personal data, so it needs a legal basis and a place in the privacy notice (GDPR).

**Prices.** If a program sets a price for a single person, the shop must say so (Consumer Rights Directive, as changed by Directive (EU) 2019/2161). Think of this before an uplift model hands out discounts. In November 2026, the Commission proposed a Digital Fairness Act that would also limit unfair personal prices. It is not law yet.

**People.** In 2012, Facebook changed what almost 700,000 people saw, to find out whether moods are contagious. Nobody had asked them. The journal that printed the study later published an expression of concern (Kramer, Guillory and Hancock, 2014). A simple rule: do not run a test that you would not like to explain to the people in it. Where health, money or children are concerned, a simple rule is not enough. Ask people whose job is ethics.

### Running it

Watch these numbers every month:

- **Tests whose lottery check fails.** If their number rises, look for a fault in the platform.
- **Tests of nothing against nothing.** Run some all the time. About 5% of them should raise an alarm, and no more.
- **The share of ideas that work.** Without it, nobody can say what a winner is worth.
- **The sum of all winners, against the group that waits.** It is usually smaller than the reports.
- **Decisions that a test has changed.** If there are none, the tests are theatre.

## [L6] Frontier

As of December 2026. Most of the papers below are preprints, and their results are the authors’ own.

### Models that are trained once

Chapters [12.9](../09-ensembles/README.md) and [12.15](../15-anomaly-detection/README.md) met networks that learn from millions of artificial tables and then answer for a new table in one pass. For causal questions the idea is even more tempting. In an artificial world, the true effect is known, so a network can learn to read it from a table. **Do-PFN** (Robertson and others), **CausalPFN** (Balazadeh and others) and **CausalFM** (Ma and others) appeared within a few days of each other in June 2025. In November 2026, **FADO** (Flaxman and others) turned the idea to explanations. It does not say which columns a prediction uses, as SHAP does, but what would happen if one changed them.

The three worlds of the theory section show the limit. One table fits many worlds, and the network answers with a mixture of the worlds that it has been shown. The assumptions have not gone away. They have moved into the program that makes the training tables. Melnychuk and others (2026) found a second problem: such networks can carry a bias from their training that does not vanish, however much data one gives them. They also show how to correct it.

### Agreement is no proof

Almost forty years after LaLonde, Imbens and Xu (2025) looked at his question again, with all the methods that were invented since. Their result is sober. If one compares only people who have a counterpart in the other group, the modern methods give nearly the same answers. But they agree with each other, and not always with an experiment. The authors recommend what this chapter did in case 6: look at the overlap first, and run placebo tests.

This changes where the work goes. The choice between ten estimators matters little. What matters is how the treatment was handed out, and whether everything that played a role was written down.

### Tests without people

Tests are slow, and language models can play customers. So why not let 1,000 invented customers try both pages in one night? Two recent studies compared such simulations with tests that had really been run:

| Study | Past tests | How often the simulation had the right direction |
| --- | --- | --- |
| SimAB, Adobe (Rieder and others, 2026) | 47 | 67%, and 83% when it was confident |
| Agents built from real behaviour, Amazon (Benomar and others, 2026) | 40 | 75% to 80% |

This is better than a coin, and it may help to sort ideas. It is no replacement for a test: exercise 17 calculates what 67% is worth if most ideas do nothing. And a direction is not a size.

### Predictions that can only help

A more careful use of language models goes back to CUPED. Let a model predict, from everything that was known before the test, what each customer will do. Then use the prediction as the column X. If it is good, the noise falls. If it is nonsense, its correlation with the outcome is zero, and the result is that of the plain test. The lottery protects against a wrong effect in both cases. Arbour and others (2026) tried this on a collection of surveys, an e-mail test and a large platform. The gains are real but modest, and larger where there is much text.

### Open questions

- How can a network that was trained on artificial worlds say which worlds it has assumed?
- What replaces a placebo test if there is no “before”?
- How can one test changes whose effect takes years, such as trust?
- When many programs run tests on the same customers and on each other, what is still an independent lottery?
- Which effects may a company try out on people at all, and who decides?

## Summary

### Key results

- An effect compares two worlds, and everybody lives in only one of them. The whole chapter is about finding a fair stand-in for the other one.
- A plain comparison measures the effect plus the difference that was there before. For the job programme, the second part was almost six times as large as the first.
- A lottery removes this difference without any knowledge about the people.
- The graph chooses the columns, not the fit. A model that explained 90% of the spending said that coupons cost money.
- What was known before the test makes it sharper for free. CUPED found 67% of the effects instead of 44%.
- What was drawn by lot is a row. Orders instead of customers gave 36% false alarms.
- Looking every day needs a higher limit. With the usual one, a quarter of the tests find something that is not there.
- If one idea in ten works, a third of the winners are no good, and the good ones look better than they are.
- Six statistical methods agreed, and all of them failed the placebo test.
- Data without knowledge about the treatment do not even tell the sign of its effect.
- A sharp border or a random push can replace the lottery, for some people and with some faith.
- To find for whom something works needs many times more people. Three lines of a table did as well as every model, and one mail for everybody as well as every choice.
- If customers share something, draw lots among cities or hours.

### Numbers from this chapter

| Result | Value | Source |
| --- | --- | --- |
| Job programme, effect on earnings | $1,794 with the lottery, −$8,498 against a survey | first\_picture.py |
| Kidney stones, open surgery and puncture | 78.0% and 82.6%, with the same mixture 83.3% and 77.9% | worked\_example.py |
| A coupon worth 1, with the right column and with all six | 1.05 and −0.59 | which\_columns.py |
| Kilograms after the last cigarette | 2.5 plain, 3.3 ± 1.0 doubly robust | smoking.py |
| E-mail about men’s clothes | +7.7 visits per 100 customers, +$0.77 per customer | email\_test.py |
| A 10% effect, found without and with CUPED | 43.9% and 67.4% | less\_noise.py |
| False alarms with orders as rows, and with customers | 36.1% and 4.4% | wrong\_unit.py |
| False alarms after 23 looks | 24.6%, and 0.8% with the limit for any time | peeking.py |
| Winners that are no good, if one idea in ten works | 35%, with CUPED 26% | winners.py |
| Best of 930 groups, and the same group again | 27.8 and 10.5 visits per 100 | subgroups.py |
| Placebo test of six methods with the survey | −$1,038 to −$1,505 instead of 0 | programme.py |
| To win an election by a hair | +9.5 ± 1.2 points at the next one | natural\_experiments.py |
| One more visit | $10.05 ± 3.67 | natural\_experiments.py |
| Women’s mail to the best half of the customers | 80% of the extra visits | who\_gets\_it.py |
| Best mail for each customer, against one mail for all | −1.5 ± 2.8 visits per 1,000 | policy.py |
| Coupons in a taxi app, true effect and test among riders | +11.6% and +20.0% | marketplace.py |
| Doubly robust with one wrong model | 0.96 and 1.00 instead of 1 | two\_chances.py |
| One draw of the lottery | 10.8–12.3 ns | causal-rs |

### Formula sheet

| Concept | Formula |
| --- | --- |
| Average effect, and effect on the treated | E\[Y(1) − Y(0)\], and the same given T = 1 |
| Plain difference | Effect on the treated + E\[Y(0) given T = 1\] − E\[Y(0) given T = 0\] |
| Standard error | √(s₁²/n₁ + s₀²/n₀) |
| People per group | 16σ²/d² for 80% power, and for yes and no σ² = p(1 − p) |
| CUPED | Y − θ(X − mean of X), θ = cov(X, Y)/var(X), variance times 1 − ρ² |
| Ratio R = mean(y)/mean(x) | Variance of (y − Rx), divided by n times the squared mean of x |
| Interval for any time | Standard error · √((1 + a/n) ln((1 + n/a)/α²)), with a = planned n/8.2 |
| Standardization | Σ P(s) · E\[Y given t, s\] |
| Weights | 1/e for the treated, 1/(1 − e) for the others |
| Doubly robust | m₁ − m₀ + T(Y − m₁)/e − (1 − T)(Y − m₀)/(1 − e) |
| Its error | Error of the outcome times error of the chance |
| Difference of differences | (after − before) of the treated − (after − before) of the others |
| Instrument | Effect of the push on Y, divided by its effect on taking part |
| Hidden cause | Bias = its effect times the difference in its frequency |
| E-value | RR + √(RR(RR − 1)) |
| Bounds without assumptions, for yes and no | Always 100 points wide, always with zero inside |
| Winners that are no good | (1 − π) · 0.025, divided by itself + π · power |

### Glossary

| Term | Meaning |
| --- | --- |
| Potential outcomes | What would happen to a person with the treatment and without it |
| Counterfactual | The outcome that did not happen |
| ATE, ATT | The mean effect on everybody, and on those who were treated |
| Selection bias | The difference between the groups that has nothing to do with the treatment |
| Confounder | A common cause of treatment and outcome |
| Collider | A common effect of two columns |
| Mediator | A step on the way from the treatment to the outcome |
| Backdoor path | A connection that enters the treatment through an arrow into it |
| d-separation | All paths between two columns are blocked |
| Propensity score | The chance of being treated, given the columns |
| Overlap | Every kind of person exists with the treatment and without it |
| Cross-fitting | Every row is predicted by a model that has not seen it |
| Placebo test | Looking for an effect where there can be none |
| A/A test | A test in which both groups get the same |
| CUPED | Taking out of the outcome what the past explains |
| Power | The probability of finding an effect that exists |
| Winner’s curse | Results that got over a limit look larger than they are |
| Sample ratio mismatch | Groups whose sizes do not fit to the lottery |
| Instrument | A random push that reaches the outcome only through the treatment |
| Uplift | The effect on people with certain columns |
| Honest tree | One half of the rows cuts, the other half measures |
| Interference | The treatment of one person changes the outcome of another |
| Switchback test | The whole market is switched back and forth by lot |

### Cheat sheet

| Situation | What to do |
| --- | --- |
| Before anything else | Ask how the treatment was handed out, and draw the graph |
| You can draw lots | Do it |
| The test would take too long | CUPED, a limit for the largest customers, count only those who could notice |
| Somebody wants to look every day | The interval for any time |
| Revenue per order went up | Look at revenue per customer |
| The groups have the wrong sizes | Stop reading, find the cause |
| p = 0.04, and nobody can explain why | Repeat the test |
| It worked best for left-handed people on Tuesdays | Look again on new people |
| No lottery, but all causes are known | Doubly robust, overlap, placebo test |
| “We held everything fixed” | Which of these columns did the treatment change? |
| Somebody proposes an uplift model | Compare it with a small table, and with the best action for everybody |
| Customers share cars, budgets or friends | Lots among cities or hours |

## Exercises

Eighteen exercises, three per level. The numbers in the answer sketches are printed by exercises\_check.py in the [code bundle](code/).

**L1: concepts**

1. People who carry a lighter get lung cancer more often. Draw the graph. Does it help to throw the lighter away? And what if one compares only people with equally yellow fingers?
2. What would you draw by lot here, if anything? (a) A new colour for a button in a shop. (b) A new bus line. (c) A coupon in an app for meals. (d) Smoking.
3. “Members of our gym are healthier than other people, so the gym makes people healthy.” Name two other explanations. Which comparison would you rather see?

**L2: computing**

4. Of 50 students who took a course, 40 passed the exam. Of 150 others, 60 passed. Among the diligent ones, 36 of 40 passed with the course and 24 of 30 without it. Among the rest, it was 4 of 10 and 36 of 120. How much does the course help?
5. 4% of the visitors buy. How many visitors does each group need to find an increase to 4.4%? How long does this take with 5,000 visitors a day?
6. A lottery offers a training to 1,000 people, and 300 of them take it. Later, 120 of the 1,000 have a job, and 90 of another 1,000 without an offer. What is the offer worth? What is the training worth to those who took it?

**L3: deriving and building**

7. The arrows are A → C, B → C, A → T, C → T, C → Y, B → Y and T → Y. Is it enough to hold C fixed for the effect of T on Y? Find all smallest fair sets.
8. In less\_noise.py, let the treated place 10% more orders. Then use the number of orders during the test for CUPED, instead of the spending of 1997. What happens?
9. A change makes half of all buyers order once more, for 15 dollars. What does it do to the dollars per order, and to the dollars per customer?

**L4: proving and estimating**

10. A hidden cause that is tied to the treatment and to the outcome with the ratio x each can produce a risk ratio of at most x²/(2x − 1). Derive the E-value from this. How large is it for smoking and lung cancer, with a risk ratio of 10.7?
11. Somebody looks at a test four times, after 25%, 50%, 75% and 100% of the customers. How often is there a false alarm with the limit 1.96? Which limit brings this down to 5%?
12. Estimate the step in the elections with widths of 2, 5, 10, 20 and 40 points. What gets better, and what gets worse?

**L5: designing**

13. The taxi app of case 9 wants to try higher prices in the evening. The drivers see the prices too, and drive to where it pays. What do you draw by lot, for how long, and what do you measure?
14. A team tests 20 ideas a month with a power of 80%. One idea in ten works. How many real winners and how many false ones does it get each month? What would you change?
15. “35% of our sales come from recommendations.” What does this number measure? Design a test that shows what the recommendations are worth.

**L6: researching**

16. A network that was trained on artificial worlds reads effects from tables. Design a test that could show that it is wrong.
17. A simulation with invented customers finds the right direction in 67% of all tests. One idea in ten works. If the simulation likes an idea, how probable is it that the idea works? How would you use such a tool?
18. Nobody drew lots for the pill in the theory section. Show that the bounds without assumptions are always 100 points wide. Which bounds are left if the pill harms nobody? Look for other assumptions that narrow them, and say how one could check each.

### Answer sketches

**1.** Smoking causes both. Without the lighter, the risk stays the same. Yellow fingers are a trace of smoking. Among people with equally yellow fingers, the difference becomes smaller, but it does not disappear, because a trace is not the cause.

**2.** (a) Customers. (b) Hardly possible with a single line. Compare the change along the line with the change elsewhere, or let several cities draw lots for the order. (c) Cities or hours, because the customers share the couriers. (d) Nobody may be made to smoke. But one can draw lots for help with stopping, and learn from changes of the tobacco tax.

**3.** Healthy people like to join, and people who fall ill leave. Money and free time also lead to both. Better: draw lots for free places among people who would like to join, and count everybody who drew a lot, also those who never come.

**4.** Of all 200 students, 70 are diligent. With this mixture, 57.5% pass with the course and 47.5% without it. The course helps by 10 points. The plain comparison says 40.

**5.** The formula says 38,400 and the exact calculation 37,675. Two groups need 16 days. Take three whole weeks.

**6.** The offer is worth 3 points, and the training 0.03/0.30 = 10 points for those who took it. This holds if the offer helps in no other way.

**7.** No. C is a common cause of T and Y, so it must be held fixed. But it is also a common effect of A and B, and this opens the path T ← A → C ← B → Y. One of the two must be held fixed as well. The fair sets are {A, C} and {B, C}.

**8.** The effect disappears: −0.09 dollars instead of 2.02. The orders are the way on which the treatment works, and CUPED takes them out. With the spending of 1997, the result is 1.98.

**9.** The dollars per order fall by 3.96, because the additional orders are small. The dollars per customer rise by 1.68. The customers were drawn by lot, and the customers pay. So the second number counts.

**10.** x² − 2RR · x + RR = 0 has the larger solution RR + √(RR(RR − 1)). For 10.7 this is 20.9.

**11.** 12.6%. With the same limit at all four looks, 2.36 gives 5.0%.

**12.** The steps are 10.9 ± 2.4, 9.2 ± 1.6, 9.5 ± 1.2, 9.6 ± 0.9 and 9.4 ± 0.7 points. A wide strip has more elections and less noise. But a straight line must then describe a long way, and districts far from the border are no longer alike. It is a good sign that the answer hardly moves.

**14.** 1.6 real ones and 0.45 false ones, so 22% of the winners are no good. Repeat every winner once. Use CUPED before testing more ideas. And look for better ideas: with one in three, the share falls to 6%.

**15.** It counts sales after a click on a recommendation. Many of these customers would have found the same thing without it. Draw lots among customers, and let one group see a plain list of the most popular things for some weeks. Then compare all sales per customer, not only those after a click.

**16.** Take experiments, hide the lottery, and put a survey in the place of the losing lot, as LaLonde did. Ask for effects that cannot exist, such as the earnings before the programme. Give the network the table with the three worlds. An honest answer is a very wide interval. And count how often its intervals contain the truth, on worlds that its authors did not make.

**17.** If the simulation errs equally often in both directions, 18% of its favourites work, instead of 10%. In the cases in which it is confident, with 83%, it is 35%. This helps to decide what to test first. It does not help to decide what to launch.

**18.** The bounds are worst if all outcomes that nobody saw go one way, and best if they go the other way. The unseen shares are those of the treated and of the others, and together they are everybody. If the pill harms nobody, the bounds are 0 and +65 points.

### Unsolved exercises

Exercise 13 has no sketch; case 9 and the five questions before a test have what you need. Three more to try: draw the graph for a decision in your own work, and mark what nobody has written down; run a test of nothing against nothing on data that you have, 1,000 times, and count the alarms; and find a newspaper article that says “study shows that”, then look up whether anybody drew lots.

## Interview questions

Typical questions by level, with the points a strong answer makes.

### L2: junior

**What does “correlation is not causation” mean in practice?** Two groups can differ because of the treatment, or because they were different before. The men in a job programme earned $8,500 less than other men, but most of them had had no work when they joined. Compared with men who had lost a lottery for the same places, they earned $1,800 more. I always ask how people got into the group.

**Explain an A/B test to a colleague from marketing.** We draw lots. Half of the customers see the new page, and the other half the old one. Because of the lottery, the halves are alike in everything, also in what we do not know. So a difference afterwards comes from the page, or from chance. We say beforehand which number counts and how many customers we need. Then we wait until we have them.

**The p-value is 0.03. What does it say?** If the change did nothing, a difference as large as this one would appear in 3% of all tests. It does not say that the change works with a probability of 97%. That depends on how many ideas are good. If only one in ten is, a third of the winners can be false.

### L3: mid-level

**How do you plan the size of a test?** About 16 times the variance, divided by the square of the effect that would matter, for each group. From 10% to 11% of buyers that is 14,400 visitors per group, and for half the effect four times as many. If this is too much, I use what we know from before the test. In a record shop, CUPED found 67% of the effects instead of 44%. I also count only the customers who could notice the change.

**Which columns belong into a regression if you want an effect?** Common causes of the treatment and the outcome. Columns that only explain the outcome are welcome, because they reduce the noise. Steps on the way from the treatment to the outcome stay out, and so do common effects of the two. I draw the graph first. In a simulated shop, the model with all columns explained 90% of the spending, and got the sign of the effect wrong.

**Revenue per order went up by 5%, p = 0.001. What do you check?** First, who was drawn by lot. If it was customers and the test treats orders as separate rows, more than a third of such alarms are false. Then I look at the revenue per customer. The ratio also rises if small orders disappear. And I check that the groups have the right sizes.

**What does it mean if a test finds nothing?** That depends on the interval. If it goes from −0.1% to +0.1%, the change does not matter. If it goes from −5% to +8%, we have learned almost nothing. Without the interval, nobody can tell the two apart.

### L4: senior

**You cannot run a test. How do you estimate an effect?** I ask how the treatment was handed out. If there was a rule with a sharp border, I compare people just above and just below it. If some regions changed and others did not, I compare the changes, after a look at the years before. If I know all common causes, I use a doubly robust estimate with models that have not seen the rows. In each case I look for an effect that cannot exist, such as one in the year before. If I find one, I do not believe the rest.

**What does “doubly robust” protect against, and what not?** It combines a model of the outcome with a model of the chance of being treated. If one of them is right, so is the result, because its error is the product of the two errors. So flexible models are allowed. It does not protect against a common cause that nobody has written down. On the job programme, it said −$1,500 where the right answer was zero.

**A coupon test among riders showed +20%. After the launch, there are only 11% more rides. Why?** The riders share the cars. When cars are scarce, those with a coupon take them away from those without, so the test counted rides that had only changed hands. I would draw four-hour blocks for the whole city, or whole cities. In our simulation, this gave 11.5% where the truth was 11.6%.

**A colleague wants to build an uplift model. What do you ask?** Is there an experiment to learn from, and another to judge it? Does the effect differ between customers at all? To compare the effects of two halves of the customers needs at least four times as many people as the effect itself. I compare the model with a small table, and with the best single action for everybody. In a well-known e-mail experiment, the table was as good as any model, and one mail for everybody was as good as the best choice.

### L5: staff and principal

**Design a platform for experiments for 50 teams.** The lottery is a hash of the test’s name and the customer’s number, computed where the page is made. Each first encounter is logged in both groups at the same place. The numbers have one definition for everybody, and each test names one that decides and a few that must not get worse. From six sums per group come the effect, CUPED, ratios, and an interval for any time that stops harmful tests. A daily check compares the sizes of the groups. All tests stay in a register, the failed ones too, because the share of good ideas tells what a winner is worth. The hard part is not the code. It is that a team accepts a result it does not like.

**The winners of this year add up to +30%, but revenue grew by 4%. What happened?** Several things at once. Some winners are false. The real ones look larger than they are, because only lucky results get over the limit. Some effects came from novelty and faded. Some teams were winning customers from each other. And effects on a small part of the customers were counted as if everybody were concerned. I would repeat the largest winners, use larger tests, and keep a group of customers without the new features for a year. Its difference is the honest sum.

**A vendor says that simulated customers can replace your tests. What do you say?** I ask for the results on past tests whose outcome was never published. The studies that I know report the right direction in 67% to 80% of the cases. If one idea in ten works, 67% means that 18% of the favourites work instead of 10%. That helps to choose what to test next, and it saves nothing after that. I would run it beside our real tests for some months, and count.

## Further reading

One recommendation per need, then everything else this chapter cites. Entries with a linked DOI were checked in PubMed.

| Source | Why read it | Level |
| --- | --- | --- |
| Pearl and Mackenzie, *The Book of Why*, Basic Books, 2018 | Causal graphs as a story, almost without formulas | L1 |
| Kohavi, Tang and Xu, *Trustworthy Online Controlled Experiments*, Cambridge University Press, 2020 | How companies run tests, with all the traps | L2 |
| Cunningham, *Causal Inference: The Mixtape*, Yale University Press, 2021 (free online) | Borders, instruments and differences, with data and code | L2 |
| Hernán and Robins, *Causal Inference: What If*, Chapman & Hall/CRC, 2020 (free online) | The clearest textbook. It works through the smokers of this chapter | L3 |
| Kohavi, Deng and Vermeer, “A/B testing intuition busters: common misunderstandings in online controlled experiments”, KDD, 2022 | What a p-value does not say, and what a winner is worth | L3 |
| Deng, Xu, Kohavi and Walker, “Improving the sensitivity of online controlled experiments by utilizing pre-experiment data”, WSDM, 2013 | The paper that introduced CUPED | L3 |
| Imbens and Xu, “Comparing experimental and nonexperimental methods: what lessons have we learned four decades after LaLonde (1986)?”, Journal of Economic Perspectives 39(4):173–202, 2025 (arXiv:2406.00827) | The job programme with every modern method, and the placebo test | L3 |
| Pearl, “Causal diagrams for empirical research”, Biometrika 82(4):669–688, 1995 | The backdoor criterion with its proof | L4 |
| Chernozhukov, Chetverikov, Demirer, Duflo, Hansen, Newey and Robins, “Double/debiased machine learning for treatment and structural parameters”, Econometrics Journal 21(1):C1–C68, 2018 | Why any good model may help, if it has not seen the row | L4 |
| Waudby-Smith, Arbour, Sinha, Kennedy and Ramdas, “Time-uniform central limit theory and asymptotic confidence sequences”, Annals of Statistics 52(6):2613–2640, 2024 | Intervals for people who cannot wait | L4 |
| Wager and Athey, “Estimation and inference of heterogeneous treatment effects using random forests”, Journal of the American Statistical Association 113(523):1228–1242, 2018 | Causal forests, and errors for their answers | L4 |
| Gordon, Moakler and Zettelmeyer, “Close enough? A large-scale exploration of non-experimental approaches to advertising measurement”, Marketing Science 42(4):768–793, 2023 (arXiv:2201.07055) | 663 experiments against the best statistics | L5 |
| Melnychuk, Balazadeh, Feuerriegel and Krishnan, “Frequentist consistency of prior-data fitted networks for causal inference”, arXiv:2603.12037, 2026 | What models that are trained once can promise | L6 |

Also cited:

- **Stories.** LaLonde, “Evaluating the econometric evaluations of training programs with experimental data”, American Economic Review 76(4):604–620, 1986; Caruana, Lou, Gehrke, Koch, Sturm and Elhadad, “Intelligible models for healthcare”, KDD, 2015; Charig, Webb, Payne and Wickham on kidney stones, BMJ 292:879–882, 1986, [DOI](https://doi.org/10.1136/bmj.292.6524.879); Julious and Mullee, “Confounding and Simpson’s paradox”, BMJ 309:1480–1481, 1994, [DOI](https://doi.org/10.1136/bmj.309.6967.1480); Snow, *On the Mode of Communication of Cholera*, second edition, 1855; Hernández-Díaz, Schisterman and Hernán, “The birth weight ‘paradox’ uncovered?”, American Journal of Epidemiology 164(11):1115–1120, 2006, [DOI](https://doi.org/10.1093/aje/kwj275); Cornfield and others, “Smoking and lung cancer”, 1959, reprinted in International Journal of Epidemiology 38(5):1175–1191, 2009, [DOI](https://doi.org/10.1093/ije/dyp289).
- **Experiments.** Neyman, 1923, translated in Statistical Science 5(4):465–472, 1990; Ville, *Étude critique de la notion de collectif*, 1939; Fabijan, Gupchup, Gupta, Omhover, Qin, Vermeer and Dmitriev, “Diagnosing sample ratio mismatch in online controlled experiments”, KDD, 2019; Bojinov, Simchi-Levi and Zhao, “Design and analysis of switchback experiments”, Management Science 69(7):3759–3777, 2023 (arXiv:2009.00148).
- **Without a lottery.** Lauritzen, Dawid, Larsen and Leimer, “Independence properties of directed Markov fields”, Networks 20(5):491–505, 1990; Manski, “Nonparametric bounds on treatment effects”, American Economic Review 80(2):319–323, 1990; Robinson, “Root-N-consistent semiparametric regression”, Econometrica 56(4):931–954, 1988; Angrist, Imbens and Rubin, “Identification of causal effects using instrumental variables”, Journal of the American Statistical Association 91(434):444–455, 1996; VanderWeele and Ding, “Sensitivity analysis in observational research: introducing the E-value”, Annals of Internal Medicine 167(4):268–274, 2017, [DOI](https://doi.org/10.7326/M16-2607).
- **Uplift.** Athey and Imbens, “Recursive partitioning for heterogeneous causal effects”, PNAS 113(27):7353–7360, 2016, [DOI](https://doi.org/10.1073/pnas.1510489113); Künzel, Sekhon, Bickel and Yu, “Metalearners for estimating heterogeneous treatment effects using machine learning”, PNAS 116(10):4156–4165, 2019, [DOI](https://doi.org/10.1073/pnas.1804597116); Athey, Tibshirani and Wager, “Generalized random forests”, Annals of Statistics 47(2):1148–1178, 2019; Nie and Wager, “Quasi-oracle estimation of heterogeneous treatment effects”, Biometrika 108(2):299–319, 2021.
- **Companies.** Blake, Nosko and Tadelis, “Consumer heterogeneity and paid search effectiveness: a large-scale field experiment”, Econometrica 83(1):155–174, 2015; Kramer, Guillory and Hancock, “Experimental evidence of massive-scale emotional contagion through social networks”, PNAS 111(24):8788–8790, 2014, [DOI](https://doi.org/10.1073/pnas.1320040111).
- **Frontier.** Robertson and others, “Do-PFN: in-context learning for causal effect estimation”, arXiv:2506.06039, 2025; Balazadeh and others, “CausalPFN: amortized causal effect estimation via in-context learning”, arXiv:2506.07918, 2025; Ma, Frauen, Javurek and Feuerriegel, “Foundation models for causal inference via prior-data fitted networks”, arXiv:2506.10914, 2025; Flaxman, Carr, Jakob, Masiak and Sejdinovic, “FADO: learning causal explanations with prior-fitted networks”, arXiv:2611.15607, 2026; Rieder and others on SimAB, arXiv:2603.01024, 2026; Benomar, Łajewska, Perelli and Mansour, “Data-driven persona-conditioned agents for A/B test simulation”, arXiv:2609.01038, 2026; Arbour, Ben-Michael, Feller, Lal and Yuan, “AI-assisted variance reduction in randomized experiments”, arXiv:2606.08853, 2026.
- **Law.** Directive 2002/58/EC (ePrivacy), Article 5(3); Regulation (EU) 2016/679 (GDPR); Directive 2011/83/EU (consumer rights), Article 6, as changed by Directive (EU) 2019/2161; Commission proposal for a Digital Fairness Act, COM(2026) 1100, of 11 November 2026.
- **Data and programs.** The R package causaldata through Rdatasets (github.com/vincentarelbundock/Rdatasets) for the job programme in the version of Dehejia and Wahba (1999), the smokers (NHEFS), the elections of Lee, Moretti and Butler (2004) and Snow’s table; Hillstrom, “The MineThatData e-mail analytics and data mining challenge”, 2008; the CDNOW orders of Fader and Hardie, through the Python package lifetimes; tea-tasting 2.0.0, DoubleML 0.11.5, scikit-learn 1.10.0, networkx 3.7, rdrobust 2.1.3, linearmodels 7.1, NumPy 2.5.5 and SciPy 1.18.1.

---

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.15 Anomaly detection](../15-anomaly-detection/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
