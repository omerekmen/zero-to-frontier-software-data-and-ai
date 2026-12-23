# 12.15 Anomaly detection

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.14 Recommender systems](../14-recommender-systems/README.md) · [12.16 Causal inference →](../16-causal-inference/README.md) · [Code](code/)

A bank card pays in two countries within an hour. A pump gets warm for no reason. For one day, a whole city stops taking taxis. Anomaly detection finds what does not fit, mostly without ever having seen an example of it. This chapter covers robust statistics, neighbours, isolation forests and one-class models. It also covers what decides whether any of them is useful: how many alarms are false, which alarms belong together, and what a handful of labelled cases is worth.

## Level map

Read up to your level, then skim the next one. Each layer assumes the ones before it.

| Level | Read | You will be able to |
| --- | --- | --- |
| L1 | The big idea | Explain why an ordinary number can be alarming, why the largest number may be a mistake of the clock, and why most alarms about rare things are false |
| L2 | Formal setup, worked example, Python | Compute robust z-scores, distances that know about correlation, outlier factors, expected cuts and p-values by hand; write six detectors and check them against the libraries |
| L3 | Derivations, in practice, Rust | Derive the detectors; turn 483 alarms into 7 calls; choose a detector; use a handful of labels; find attacks that hide in a crowd; say why a row was flagged; do it all in Rust |
| L4 | Theory and proofs, at scale | Say when rare means strange, how strange rows hide each other, how to keep a promise about false alarms, where to put a limit beyond the largest value ever seen, and what each method costs |
| L5 | Architecture and trade-offs | Design the way from a score to a person and back; choose a detector and a library; name the rules for payments in the European Union |
| L6 | Frontier | Discuss detectors that need no training, language models that write detectors, and why so many good results did not last |

**Prerequisites**

| Chapter | Used in | From level |
| --- | --- | --- |
| [1.8 Statistics](../../part-01-mathematical-foundations/08-statistics-and-inference.md) | Mean, median, standard deviation, p-values | L2 |
| [12.4 Evaluation and metrics](../04-evaluation-and-metrics/README.md) | AUC, precision, average precision | L2 |
| [12.6 k-NN and naive Bayes](../06-k-nn-and-naive-bayes/README.md) | Neighbours and distances | L2 |
| [12.8 Decision trees](../08-decision-trees/README.md) | Cuts and depth, for isolation forests | L2 |
| [12.7 SVMs and kernel methods](../07-svms-and-kernel-methods/README.md) | Kernels and support vectors, for one-class models | L3 |
| [12.9 Ensembles](../09-ensembles/README.md) | Boosted trees, for labelled cases | L3 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |
| [1.7 Probability](../../part-01-mathematical-foundations/07-probability.md) | Densities and tails of distributions | L4 |

## [L1] The big idea

On Tuesday, 27 January 2015, a snow storm kept New York at home. The chart shows how many people took a taxi in every half hour of that day. The grey band shows what the other Tuesdays looked like.

![storm.csv from first_picture.py · Numenta Anomaly Benchmark, taxi passengers](images/1-storm.png)

*storm.csv from first\_picture.py · Numenta Anomaly Benchmark, taxi passengers*

Something is clearly wrong here. But look at the numbers alone. At seven in the evening, the taxis had 11,967 passengers in half an hour. That is a perfectly ordinary number. Values like it occur on 212 of the 215 days in the table. It is only strange **for seven in the evening**, when 23,664 is usual.

A program that asks “is this number very large or very small?” finds nothing on this day. The table has 10,320 half hours, from July to January. Only one of them is more than three standard deviations away from the mean, and it is not in the storm.

So the first step is not a clever program but a question: **unusual compared to what?** Compare every half hour with the same half hour of other weeks, and the strange days stand out by themselves.

![first_picture.csv from first_picture.py · one bar per day; blue: the thirteen strangest days](images/2-first-picture.png)

*first\_picture.csv from first\_picture.py · one bar per day; blue: the thirteen strangest days*

Nobody gave this program a calendar. Still, the thirteen strangest days of seven months are the storm, six public holidays, and the six days next to them. Thanksgiving, Christmas and New Year are there, and also Independence Day, Labor Day and Martin Luther King Day.

This table is a well-known test for such programs, and it comes with an official list of five anomalies. The last three holidays are not on it. A program that finds them loses points (Wu and Keogh, 2021). And the one very large number? On 2 November at one in the morning, the table has 39,197 passengers. The official list explains it with the marathon of that Sunday. In truth, the clocks went back that night, and the hour from one to two happened twice. The largest number of all is a mistake of the clock.

**Three ways to be strange**

- **A value that never occurs.** A body temperature of 45 °C.
- **An ordinary value in the wrong place.** 11,967 passengers at seven in the evening.
- **Ordinary values that do not go together.** Ten small withdrawals from the same account within ten minutes.

The first kind is easy to find. The other two need something to compare with.

**An alarm is a question, not an answer.** The program says “this is unusual”. It cannot say “this is bad”. Christmas is unusual too, and nobody should be called at night because of it. Somebody has to look, and that takes time.

**Rare things make most alarms false.** Say that one payment in 10,000 is a fraud. A very good program finds 99% of the frauds, and is wrong on only 1% of the honest payments. In a million payments there are 100 frauds, and it finds 99 of them. It also stops 1% of the 999,900 honest ones, which is about 10,000. So 99 of 100 alarms are false. This is no weakness of the program. It is what “rare” means.

**Where it is used**

- **Payments:** stolen cards, money laundering
- **Machines:** a bearing that will fail next week
- **Computers and networks:** attacks, outages, a program that grows too large
- **Medicine:** an unusual heartbeat, a mixed-up blood sample
- **Science:** a new kind of star among a billion ordinary ones
- **Data itself:** a column that changed from kilometres to miles last night

The rest of the chapter comes back to three questions. Unusual compared to what? How many false alarms can we afford? And who does what with an answer?

## [L2] Formal setup

There are n known rows x\_1, …, x\_n with d columns. Nobody says which of them are strange. A **detector** is a function s(x) that gives every row a score: the higher, the stranger. A **threshold** t turns the score into an alarm.

Behind this stands a simple picture. Normal rows come from a distribution P, strange ones from another distribution Q, and a small share π of all rows is strange:

```math
x \;\sim\; (1-\pi)\,P + \pi\,Q
```

Neither P nor Q nor π is known. If the known rows are certainly normal, the task is called **novelty detection**. If strange rows may be among them, it is **outlier detection**, and that is harder, because the strange rows spoil what the detector learns.

**One column.** The z-score counts standard deviations from the mean. Both are spoiled by the very value they should find. The robust version uses medians:

```math
z = \frac{x-\bar{x}}{s}, \qquad z^{*} = \frac{x-\mathrm{med}}{1.4826\cdot \mathrm{MAD}}, \qquad \mathrm{MAD} = \mathrm{median}_i\,|x_i-\mathrm{med}|
```

For normal data without strange values, both agree. The factor comes from derivation 2.

**Several columns.** The **Mahalanobis distance** measures the way from the mean μ in units of the spread Σ, and knows which columns move together:

```math
D^{2}(x) = (x-\mu)^{\top}\,\Sigma^{-1}\,(x-\mu)
```

For normal data, D² has a chi-squared distribution with d degrees of freedom. With two columns, one row in 1,000 is above 13.8. The robust version takes μ and Σ from the half of the rows with the smallest ellipse around them. This is the **minimum covariance determinant** (Rousseeuw and Van Driessen, 1999).

**Neighbours.** Let d\_k(x) be the distance to the k-th nearest known row. It is a score by itself: strange is what is far from everybody. The **local outlier factor** asks something else: is it emptier around this row than around its neighbours? With N(x) for the k nearest rows (Breunig and others, 2000):

```math
\mathrm{reach}(x, o) = \max\{\, d_k(o),\ |x - o| \,\}
```

```math
\frac{1}{\mathrm{dens}(x)} = \frac{1}{k} \sum_{o \in N(x)} \mathrm{reach}(x, o)
```

```math
\mathrm{LOF}(x) = \frac{1}{k} \sum_{o \in N(x)} \frac{\mathrm{dens}(o)}{\mathrm{dens}(x)}
```

A value near 1 is normal. At 2, the row has half as much company as its neighbours.

**A few random rows.** All neighbours are not needed. Draw m known rows by lot, take the distance to the nearest of them, and average over T draws:

```math
s(x) = \frac{1}{T}\sum_{t=1}^{T}\;\min_{o\in S_t}\,|x-o|
```

Sugiyama and Borgwardt (2013) showed how far one small sample gets. This chapter uses 100 draws of 8 rows.

**Isolation.** Take 256 random rows. Pick a column by lot, and a cut by lot between its smallest and its largest value. Go on with both sides until every row is alone. A row far away is alone after a few cuts h(x). An **isolation forest** averages over 100 such trees and compares with the usual number c(m) for m rows (Liu, Ting and Zhou, 2008):

```math
s(x) = 2^{-\,\mathbb{E}[h(x)]\,/\,c(m)}, \qquad c(m) = 2\,(H_m-1), \qquad H_m = 1+\tfrac12+\dots+\tfrac1m
```

The score is 0.5 for a row with the usual number of cuts, and close to 1 for a row that is alone at once.

**A border.** The **one-class support vector machine** (Schölkopf and others, 2001) draws a border around the data. With a kernel k as in 12.7, it solves

```math
\min_{\alpha}\;\tfrac12\sum_{i,j}\alpha_i\alpha_j\,k(x_i,x_j) \quad\text{with}\quad 0\le\alpha_i\le\frac{1}{\nu n},\;\; \sum_i\alpha_i = 1, \qquad s(x) = \rho-\sum_i\alpha_i\,k(x_i,x)
```

The number ν is a promise: at most this share of the known rows ends up outside (Theory, result 4).

**One column at a time.** What share p\_j of the known values in column j is at least as far out as this one? Add up the surprises:

```math
s(x) = -\sum_{j=1}^{d}\ln p_j(x_j), \qquad p_j(x_j) = \min\{1,\;2\min(F_j(x_j),\,1-F_j(x_j))\}
```

Here F\_j(x\_j) is the share of known values below x\_j. This is the idea of ECOD (Li and others, 2022). This chapter calls it **tails**.

**What is a score worth?** Some labels are needed to answer that. Sort the rows by score. **Precision at k** is the share of strange rows among the first k. **Average precision** is the mean of the precision at the places of the strange rows. **AUC** is the chance that a strange row stands above a normal one (12.4). AUC does not know how rare strange rows are. Somebody who can check 100 alarms a day needs precision at 100.

If a share r of the strange rows is found, at the price of a share f of false alarms among the normal ones, then the share of right alarms is

```math
\text{precision} = \frac{r\,\pi}{r\,\pi + f\,(1-\pi)}
```

**From a score to a promise.** Set some normal rows aside that the detector has not seen, and let c\_1, …, c\_n be their scores. The **conformal p-value** of a new row is the share of them that are at least as high, the new one included:

```math
p(x) = \frac{1+\#\{i : c_i\ge s(x)\}}{n+1}
```

A normal row gets p ≤ α with probability at most α, whatever the detector is (Theory, result 5). For m new rows at once, sort the p-values. Find the largest k for which the k-th smallest is at most αk/m, and raise an alarm for these k rows. Then on average at most a share α of the alarms is false (Benjamini and Hochberg, 1995).

## [L2] Worked example

Six small problems by hand. worked\_example.py checks every number.

### One column: a value that hides itself

A sensor sends 20, 21, 19, 22, 20, 21, 20, 19, 21 and 97. The last value is a fault. The mean is 28.0, the standard deviation is 24.26, and

```math
z = \frac{97-28.0}{24.26} = 2.84
```

The popular rule “more than 3” sees nothing. It would see nothing at 970 or 97,000 either. Among ten values, no z-score can be larger than 9/√10 = 2.846 (derivation 1). The fault pulls the mean and the standard deviation towards itself, and hides behind them.

The median is 20.5. The distances from it are 0.5 (six times), 1.5 (three times) and 76.5, so their median is 0.5:

```math
z^{*} = \frac{76.5}{1.4826\cdot 0.5} = 103.2
```

### Two columns: ordinary values that do not fit together

Two columns are standardized and have correlation ρ = 0.8. Which row is stranger, a = (2, 2) or b = (1.5, −1.5)? For two columns,

```math
D^{2} = \frac{x^{2}-2\rho xy+y^{2}}{1-\rho^{2}}, \qquad D^{2}(a) = \frac{4-6.4+4}{0.36} = 4.44, \qquad D^{2}(b) = \frac{2.25+3.6+2.25}{0.36} = 22.5
```

Each number in b is closer to the mean than those in a. But when one column goes up, the other should follow, and in b it does the opposite. With the limit of 13.8, only b gives an alarm.

### Neighbours: a stranger next to a crowd

Nine points on a line: 0, 1, 2, 3, 6, 30, 40, 50, 60. Take k = 2. The distance to the second neighbour is 4 for the point 6, and between 10 and 20 for the last four. By distance, those four are the strangest.

Now the local outlier factor of the point 6. Its neighbours are 3 and 2. The point 3 has its own second neighbour at distance 2, and the point 2 at distance 1:

- For 6, the reach is max(3, 2) = 3 and max(4, 1) = 4. The mean is 3.5.
- For 3, with neighbours 2 and 1, it is max(1, 1) = 1 and max(2, 1) = 2. The mean is 1.5.
- For 2, with neighbours 1 and 3, it is max(1, 1) = 1 and max(1, 2) = 2. The mean is 1.5.

```math
\mathrm{LOF}(6) = \frac{1/1.5}{1/3.5} = \frac{3.5}{1.5} = 2.33
```

The last four points all get 1.00. They are far apart, but no lonelier than their neighbours. Which answer is right depends on what the points are. The two scores ask different questions.

### Isolation: four points on a line

The points are 0, 1, 2 and 10. The first cut falls anywhere between 0 and 10 with equal chance. With probability 8/10 it hits the gap between 2 and 10, and then the point 10 is alone after one cut. On average, 0, 1, 2 and 10 need 2.30, 2.89, 2.50 and 1.21 cuts (derivation 5). The usual number for four rows is

```math
c(4) = 2\left(\tfrac12+\tfrac13+\tfrac14\right) = 2.17
```

The scores are 2^(−2.30/2.17) = 0.479, then 0.397, 0.449 and 0.679. Only the point 10 is above 0.5.

### What a score is worth

Six rows are sorted by score, and the strange ones stand at places 2 and 3. There are 2 · 4 = 8 pairs of a strange and a normal row. Each strange row beats three of the four normal ones, so the AUC is 6/8 = 0.75. The precision is 1/2 at place 2 and 2/3 at place 3, and the average precision is their mean, 0.583.

Now a detector for real use. One row in 1,000 is strange. It finds 90% of them with 1% false alarms. In 100,000 rows, that makes 90 right and 999 false alarms. Only 8.3% of the alarms are right.

### From scores to a promise

Nineteen normal rows have the scores 1, 2, …, 19. Eight new rows arrive. At most 20% of the alarms may be false.

| Score | 25 | 24 | 23 | 17.5 | 12.5 | 8.5 | 5.5 | 2.5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| p-value | 0.05 | 0.05 | 0.05 | 0.15 | 0.40 | 0.60 | 0.75 | 0.90 |
| Limit 0.2 · k/8 | 0.025 | 0.05 | 0.075 | 0.10 | 0.125 | 0.15 | 0.175 | 0.20 |

The last place where the p-value is not above its limit is the third. So the first three rows give an alarm, although the first one alone would not have been enough.

The p-values of the first three are all 1/20. With 19 normal scores, nothing smaller exists. If at most 10% of the alarms may be false, the first three limits are 0.0125, 0.025 and 0.0375, and there is no alarm at all, even if the score is a million. A strict promise needs many normal rows.

## [L2] Python

Seven short modules hold the detectors, and the listings show them in full. Loading the data and the comparisons are in the [code bundle](code/).

| Script | What it does |
| --- | --- |
| data.py | Downloads the data, checks the files, prepares the tables |
| robust.py | Robust z-scores, Mahalanobis distance, minimum covariance determinant |
| tails.py | One column at a time |
| neighbours.py | Distance to the k-th neighbour, local outlier factor |
| few.py | Distance to the nearest of a few random rows |
| forest.py | Isolation forest |
| oneclass.py | One-class support vector machine |
| thresholds.py | P-values, a limit on false alarms, thresholds beyond the data |
| detectors.py | Eight detectors with one interface, from scikit-learn where it is faster |

**The data**

| Data | Size | Source |
| --- | --- | --- |
| Taxi passengers in New York | 10,320 half hours | Numenta Anomaly Benchmark |
| Brains and bodies of animals | 65 species | R package robustbase |
| Eruptions of the geyser Old Faithful | 272 | R |
| Penguins | 342 with all measurements | R package palmerpenguins |
| 47 tables with labelled anomalies | 80 to 619,326 rows, 3 to 1,555 columns | ADBench (Han and others, 2022) |
| Network connections with attacks | 148,517 | NSL-KDD (Tavallaee and others, 2009) |

### Distances from the middle: robust.py

```python
"""Distances from the middle: one column at a time, all columns together, and a version that
strange rows cannot spoil."""

import numpy as np
from scipy.stats import chi2

type Array = np.ndarray


def robust_z(x: Array) -> Array:
    """Like a z-score, with the median for the mean and the median distance from it for the
    standard deviation. 1.4826 makes the two agree for a normal distribution."""
    away = x - np.median(x, axis=0)
    return away / (1.4826 * np.median(np.abs(away), axis=0))


def mahalanobis(x: Array, mean: Array, cov: Array) -> Array:
    """Squared distances from the mean, in units of the spread in each direction."""
    gap = x - mean
    return np.einsum("ij,ij->i", gap @ np.linalg.pinv(cov, hermitian=True), gap)


def densest_half(x: Array, starts: int = 200, seed: int = 0) -> Array:
    """The half of the rows with the smallest ellipse around them (Rousseeuw's minimum
    covariance determinant). From many small random groups, always on to the closest rows."""
    n, d = x.shape
    rng, half = np.random.default_rng(seed), (n + d + 1) // 2
    best, smallest = np.arange(n), np.inf
    for _ in range(starts):
        chosen = rng.choice(n, d + 1, replace=False)
        for _ in range(20):  # every step makes the ellipse smaller
            distance = mahalanobis(x, x[chosen].mean(0), np.cov(x[chosen].T))
            closest = np.argsort(distance)[:half]
            if set(closest) == set(chosen):
                break
            chosen = closest
        size = float(np.linalg.det(np.cov(x[chosen].T)))
        if size < smallest:
            best, smallest = chosen, size
    return best


def robust_covariance(x: Array) -> tuple[Array, Array]:
    """Mean and covariance of the densest half, and then of all rows that fit to it."""
    d, use = x.shape[1], densest_half(x)
    for _ in range(2):
        mean, cov = x[use].mean(0), np.cov(x[use].T)
        cov = cov * np.median(mahalanobis(x, mean, cov)) / chi2.ppf(0.5, d)
        use = np.flatnonzero(mahalanobis(x, mean, cov) < chi2.ppf(0.975, d))
    return mean, cov
```

To try all halves of 65 rows is impossible. densest\_half starts from 200 small random groups instead. Each time it computes the ellipse of the chosen rows, takes the closest half of all rows, and repeats this until nothing changes. No step can make the ellipse larger. The covariance of a dense half is too small for the whole, so it is scaled until the median distance is what normal data would have.

### Brains and bodies: animals.py

How heavy is the brain of an animal that weighs a ton? animals.py puts 65 species on logarithmic scales and asks which of them do not fit.

![animals.csv from animals.py · 65 species, R package robustbase (Weisberg, 1985; Rousseeuw and Leroy, 1987)](images/3-animals.png)

*animals.csv from animals.py · 65 species, R package robustbase (Weisberg, 1985; Rousseeuw and Leroy, 1987)*

| Species | Body in kg | Brain in g | D², all rows | D², robust |
| --- | --- | --- | --- | --- |
| Brachiosaurus | 87,000 | 154.5 | 18.3 | 59.8 |
| Dipliodocus | 11,700 | 50 | 15.3 | 50.0 |
| Triceratops | 9,400 | 70 | 12.6 | 41.6 |
| Human | 62 | 1,320 | 5.3 | 6.7 |
| African elephant | 6,654 | 5,712 | 5.1 | 4.9 |

Three animals have far too little brain for their body. They are dinosaurs. No single column gives them away: the largest z-score in the table is 2.71. Together they pull the ordinary ellipse towards themselves, and *Triceratops* stays below the limit of 13.8. The robust ellipse does not move, and then all three are far outside. Next in line comes a species with too much brain. It is reading this.

The same table without logarithms gives another answer. Then the strangest are Brachiosaurus, both elephants and the human, which means the heaviest bodies and the largest brains. What is strange depends on the scale on which one looks (Theory, result 2).

### One column at a time: tails.py

```python
"""One column at a time: how rare is each value, counted from the nearer end?"""

import numpy as np

type Array = np.ndarray


def score(known: Array, new: Array) -> Array:
    """For every row the sum over the columns of -log(share of known values at least as far
    out). The idea of ECOD (Li et al., 2022), without its rule for skewed columns."""
    n, total = len(known), np.zeros(len(new))
    for old, column in zip(np.sort(known, axis=0).T, new.T):
        below = np.searchsorted(old, column, "right") / n
        above = 1 - np.searchsorted(old, column, "left") / n
        share = np.minimum(2 * np.minimum(below, above), 1)
        total -= np.log(np.maximum(share, 1 / (n + 1)))
    return total
```

### Neighbours: neighbours.py

```python
"""Strange is what has no close neighbours, or fewer than its neighbours have."""

import numpy as np
from scipy.spatial import KDTree

type Array = np.ndarray


def distance(known: Array, new: Array, k: int) -> Array:
    """The distance to the k-th nearest known row."""
    return KDTree(known).query(new, [k], workers=-1)[0][:, 0]


def local_outlier_factor(x: Array, k: int = 20) -> Array:
    """How much emptier it is around a row than around its neighbours (Breunig et al., 2000)."""
    far, who = KDTree(x).query(x, k + 1, workers=-1)
    far, who = far[:, 1:], who[:, 1:]  # the first neighbour is the row itself
    reach = np.maximum(far, far[who, -1])  # at least as far as the neighbour's own k-th
    density = 1 / np.maximum(reach.mean(1), 1e-10)
    return density[who].mean(1) / density
```

### A few random rows: few.py

```python
"""A stranger knows nobody: how far is it to the nearest of a few random rows?"""

import numpy as np
from scipy.spatial.distance import cdist

type Array = np.ndarray


def score(
    known: Array, new: Array, rows: int = 8, draws: int = 100, seed: int = 0
) -> Array:
    """The mean over many draws of the distance to the nearest of `rows` random known rows."""
    rng, total = np.random.default_rng(seed), np.zeros(len(new))
    for _ in range(draws):
        picked = rng.choice(len(known), rows, replace=False)
        distance = cdist(new, known[picked])
        if new is known:  # no row is its own neighbour
            distance[picked, np.arange(rows)] = np.inf
        total += distance.min(1)
    return total / draws
```

This is the shortest detector of the chapter, and In practice will show that it is hard to beat. The 800 random rows also make it fast: the cost per new row does not depend on how many rows are known.

### Random cuts: forest.py

```python
"""Isolation forest (Liu, Ting and Zhou, 2008): cut at random until every row is alone. What
is strange is alone early."""

import numpy as np

type Array = np.ndarray
# A tree is a leaf with a number of rows, or a cut (column, place) with two sides.
type Tree = int | tuple[int, float, Tree, Tree]


def usual(n: int) -> float:
    """The mean number of cuts that separate one of n rows from the others."""
    return 2 * float(np.sum(1 / np.arange(2, n + 1)))


def grow(x: Array, room: int, rng: np.random.Generator) -> Tree:
    """Cuts a random column at a random place, and then both sides again."""
    low, high = x.min(0), x.max(0)
    columns = np.flatnonzero(high > low)
    if room == 0 or len(columns) == 0:
        return len(x)
    column = int(rng.choice(columns))
    cut = float(rng.uniform(low[column], high[column]))
    side = x[:, column] <= cut
    return column, cut, grow(x[side], room - 1, rng), grow(x[~side], room - 1, rng)


def depth(tree: Tree, x: Array) -> Array:
    """The number of cuts for every row, and what a leaf with several rows would still need."""
    if isinstance(tree, int):
        return np.full(len(x), usual(tree))
    column, cut, left, right = tree
    side, cuts = x[:, column] <= cut, np.ones(len(x))
    cuts[side] += depth(left, x[side])
    cuts[~side] += depth(right, x[~side])
    return cuts


def score(
    known: Array, new: Array, trees: int = 100, rows: int = 256, seed: int = 0
) -> Array:
    """Between 0 and 1. About 0.5 is normal, and the closer to 1 the stranger."""
    rng, rows = np.random.default_rng(seed), min(rows, len(known))
    total, room = np.zeros(len(new)), int(np.ceil(np.log2(rows)))
    for _ in range(trees):
        some = known[rng.choice(len(known), rows, replace=False)]
        total += depth(grow(some, room, rng), new)
    return 2 ** (-total / trees / usual(rows))
```

The trees stop after eight cuts, which is log₂ of 256. Strange rows are alone long before that. For a leaf that still holds several rows, depth adds the number of cuts that so many rows usually need.

### A border: oneclass.py

```python
"""A border around the data: the one-class support vector machine (Schoelkopf et al., 2001),
solved by moving weight between two rows at a time (chapter 12.7)."""

from dataclasses import dataclass

import numpy as np
from scipy.spatial.distance import cdist

type Array = np.ndarray


@dataclass(frozen=True)
class Border:
    rows: Array  # the support vectors
    weights: Array
    level: float  # what the weighted similarity is on the border
    gamma: float

    def score(self, new: Array) -> Array:
        """Negative inside the border, positive outside."""
        similar = np.exp(-self.gamma * cdist(new, self.rows) ** 2)
        return self.level - similar @ self.weights


def fit(x: Array, nu: float, gamma: float, tolerance: float = 1e-4) -> Border:
    """At most a share `nu` of the rows is left outside."""
    n = len(x)
    similar = np.exp(-gamma * cdist(x, x) ** 2)
    most = 1 / (nu * n)  # no row may carry more weight than this
    weights = np.clip(1 - most * np.arange(n), 0, most)  # start with the first rows
    near = similar @ weights
    while True:
        gains = np.where(weights < most - 1e-12, near, np.inf)
        gives = np.where(weights > 1e-12, near, -np.inf)
        i, j = int(gains.argmin()), int(gives.argmax())
        if gives[j] - gains[i] < tolerance * gives[j]:
            break
        step = (near[j] - near[i]) / (2 - 2 * similar[i, j])
        step = min(step, most - weights[i], weights[j])
        weights[i] += step
        weights[j] -= step
        near += step * (similar[i] - similar[j])
    free = (weights > 1e-9) & (weights < most - 1e-9)
    level = near[free].mean() if free.any() else (gains[i] + gives[j]) / 2
    used = weights > 1e-9
    return Border(x[used], weights[used], float(level), gamma)
```

The sum of all weights must stay 1, so a single weight cannot change alone. Each step moves weight from a row deep inside the data to a row far out, until no pair is left where this would help.

### Six views of one geyser: borders.py

Old Faithful erupts for about two minutes or for more than four, and seldom for three. Every detector has learned from 272 eruptions, and its border leaves 5% of them outside.

![borders.csv and eruptions.csv from borders.py · grey: eruptions the detectors have learned from; a to d: four new ones](images/4-borders.png)

*borders.csv and eruptions.csv from borders.py · grey: eruptions the detectors have learned from; a to d: four new ones*

Here is what the six say about four new eruptions. The numbers are the share of the known eruptions with a lower score, in percent. An alarm needs 95.

| Eruption | tails | Mahalanobis | 10th neighbour | 8 random rows | Isolation forest | One-class machine |
| --- | --- | --- | --- | --- | --- | --- |
| a: 3.0 minutes after a wait of 68, between the groups | 21 | 6 | **99** | **99** | 95 | 89 |
| b: 2.0 minutes after 85, short after a long wait | 69 | **100** | **100** | **100** | **100** | **100** |
| c: 4.4 minutes after 55, long after a short wait | 46 | **100** | **100** | **100** | **99** | **100** |
| d: 6.2 minutes after 105, beyond everything | **100** | **99** | **100** | **100** | **100** | **100** |

The border shows how a detector thinks. **Tails** looks at one column at a time and draws a rectangle, so it cannot see a wrong combination. **Mahalanobis** sees the combination, but it believes in a single cloud. Its middle is the gap between the two groups, where hardly anybody ever was. The other four have no opinion about the shape and find both groups. The last two leave a bridge between them, and for the isolation forest, a stands right on its edge.

### From a score to an alarm: thresholds.py

```python
"""From a score to an alarm: p-values, a limit on false alarms, and thresholds beyond the
largest value seen."""

import numpy as np

type Array = np.ndarray


def p_values(calibration: Array, scores: Array) -> Array:
    """The share of normal scores that are at least as high, the new one included."""
    old = np.sort(calibration)
    higher = len(old) - np.searchsorted(old, scores, "left")
    return (1 + higher) / (1 + len(old))


def alarms(p: Array, share: float) -> Array:
    """Which p-values to act on, so that on average at most this share of the alarms is false
    (Benjamini and Hochberg, 1995)."""
    order = np.argsort(p)
    passed = np.flatnonzero(p[order] <= share * np.arange(1, len(p) + 1) / len(p))
    chosen = np.zeros(len(p), bool)
    if len(passed):
        chosen[order[: passed[-1] + 1]] = True
    return chosen


def pareto(excess: Array) -> tuple[float, float]:
    """Shape and scale of a generalized Pareto distribution, from two weighted means (Hosking
    and Wallis, 1987)."""
    e, n = np.sort(excess), len(excess)
    mean = e.mean()
    weighted = float(np.arange(n)[::-1] @ e / (n * (n - 1)))
    shape = 2 - mean / (mean - 2 * weighted)
    return float(shape), float(2 * mean * weighted / (mean - 2 * weighted))


def beyond(scores: Array, rate: float, top: float = 0.05) -> float:
    """The value that is exceeded with probability `rate`, even if no score is that high yet."""
    start = float(np.quantile(scores, 1 - top))
    shape, scale = pareto(scores[scores > start] - start)
    ratio = top / rate
    if abs(shape) < 1e-6:
        return start + scale * float(np.log(ratio))
    return start + scale / shape * (ratio**shape - 1)
```

The last two functions answer a question that sounds impossible: where is the limit that only one value in 100,000 exceeds, if only 10,000 have been seen? Derivation 8 and result 6 of the theory explain them.

### Checks: checks.py

The distance to the fifth neighbour equals that of scikit-learn exactly, and the local outlier factor to ten decimals. The one-class machine differs by about one part in 10,000 of its level. The alarms are those of SciPy. The densest half of the animals has a determinant of 0.02170, and the one that scikit-learn finds 0.02200, so the 200 starts pay off. The shape and the scale of a Pareto distribution come back from 100,000 values as 0.202 and 1.991, where 0.2 and 2 went in.

Random methods cannot agree in every digit. Here is the AUC on three tables with labels:

| Table | forest.py | scikit-learn | tails.py | PyOD, ECOD | few.py |
| --- | --- | --- | --- | --- | --- |
| Heartbeats (cardio) | 0.909 | 0.933 | 0.932 | 0.935 | 0.915 |
| Space shuttle | 0.998 | 0.996 | 0.994 | 0.993 | 0.994 |
| Thyroid | 0.981 | 0.975 | 0.977 | 0.977 | 0.959 |

## [L3] Derivations

Nine short derivations: two for a single column, two for distances, two for random cuts, one for the border, and two for alarms.

### 1. No z-score is larger than (n − 1)/√n

Shift the numbers so that the mean of the other n − 1 values is 0, and let the suspicious value be a. Then the mean of all is a/n, and a is a(n − 1)/n away from it. The squares around the mean are smallest if the other values are all equal:

```math
(n-1)\,s^{2} \;\ge\; \left(a-\frac{a}{n}\right)^{2} + (n-1)\left(\frac{a}{n}\right)^{2} = a^{2}\,\frac{n-1}{n} \quad\Longrightarrow\quad s \ge \frac{a}{\sqrt{n}}, \qquad z = \frac{a\,(n-1)/n}{s} \;\le\; \frac{n-1}{\sqrt{n}}
```

The size of a has cancelled out (Shiffler, 1988). For ten values the limit is 2.846, and the rule “more than 3” needs at least eleven values to ever give an alarm.

### 2. Where 1.4826 comes from

Half of a normal distribution lies within 0.6745 standard deviations of its mean, because Φ(0.6745) = 0.75. So the median distance is 0.6745 σ, and

```math
\sigma = \frac{\mathrm{MAD}}{0.6745} = 1.4826\;\mathrm{MAD}
```

### 3. The distance that knows about correlation

The logarithm of a normal density is a constant minus half of D². So rows of equal D are equally probable, and they lie on an ellipse. There is a second way to see it. Split Σ = LLᵀ and look at u = L⁻¹(x − μ). The new columns have mean 0, standard deviation 1 and no correlation, and

```math
D^{2} = (x-\mu)^{\top}L^{-\top}L^{-1}(x-\mu) = |u|^{2}
```

It is the ordinary distance, after units and correlation have been taken out. For normal data the d entries of u are independent, so D² is a sum of d squares: its mean is d, and its variance is 2d. With two columns, P(D² > t) is exp(−t/2). For one row in 1,000 this gives t = −2 ln 0.001 = 13.8.

### 4. What one column adds

D² is large. Which column is to blame? Compare with the distance without column j. Write g = x − μ and P = Σ⁻¹. Leaving a column out of a normal distribution is the same as letting its value adapt to the others, so the distance without it is the minimum of D² over g\_j. A step t in this column changes D² by 2t(Pg)\_j + t²P\_jj. The best step is −(Pg)\_j/P\_jj, and it saves

```math
D^{2}-D^{2}_{\text{without }j} = \frac{\big((Pg)_j\big)^{2}}{P_{jj}}
```

The best step also has a meaning. It leads to the value that a regression on the other columns would predict (12.1). So the program can say more than “column j is strange”. It can say: “given all the others, this value should have been about 4”.

### 5. How many random cuts?

Take one column with the sorted values x\_1 < … < x\_n. How many cuts are needed on average until x\_i is alone?

Look at one gap to its right, between x\_{j−1} and x\_j. A cut in this gap counts for x\_i only if x\_i is still in the same group. That is the case exactly if no cut has fallen between x\_i and x\_{j−1} before. In other words, the first cut between x\_i and x\_j must hit this last gap. Cuts fall with equal chance everywhere, so the probability is the length of the gap divided by the whole distance. The gaps on the left work the same way. Expected values add up:

```math
\mathbb{E}[h(x_i)] = \sum_{j \gt i}\frac{x_j-x_{j-1}}{x_j-x_i} + \sum_{j \lt i}\frac{x_{j+1}-x_j}{x_i-x_j}
```

For the point 10 among 0, 1, 2 and 10 this is 1/10 + 1/9 + 8/8 = 1.21. In 20,000 random trees, the mean was 1.209. A row is alone early if the gap next to it is large compared with its distance to all others.

### 6. The usual number of cuts

Put n values at equal steps. Then every fraction above is 1/(distance in steps), and the sums are harmonic numbers:

```math
\mathbb{E}[h(x_i)] = H_{n-i}+H_{i-1}, \qquad \frac1n\sum_{i=1}^{n}\mathbb{E}[h(x_i)] = \frac2n\sum_{k=0}^{n-1}H_k = \frac2n\,(nH_n-n) = 2\,(H_n-1) = c(n)
```

So c(n) is exactly right for evenly spread values. For 256 of them it is 10.25. Note what happens at the edge: the smallest value needs only 6.12 cuts, and one in the middle 10.86. The edge of an even cloud looks stranger than its middle, although it is no emptier.

### 7. The border

The one-class machine looks for a direction w in the space of the kernel and a level ρ. Most rows should lie beyond the level, and those that do not pay a price ξ:

```math
\min_{w,\rho,\xi}\;\tfrac12|w|^{2} + \frac{1}{\nu n}\sum_i\xi_i - \rho \quad\text{with}\quad w\cdot\varphi(x_i)\ge\rho-\xi_i,\;\;\xi_i\ge0
```

Setting the derivatives of the Lagrangian to 0 gives w = Σ α\_i φ(x\_i), Σ α\_i = 1 and 0 ≤ α\_i ≤ 1/(νn). Put back, this is the problem of the formal setup. A row that pays, with ξ\_i > 0, must carry the full weight 1/(νn). Result 4 of the theory needs this.

It is solved in pairs. Move a weight t from row j to row i, and write f\_i for Σ α\_j k(x\_i, x\_j). For a Gaussian kernel, k(x, x) = 1, and the goal changes by t(f\_i − f\_j) + t²(1 − k\_ij). The best step is t = (f\_j − f\_i)/(2 − 2k\_ij), as in oneclass.py.

### 8. A limit beyond the data

Few values lie above a high start u. How far they reach follows, for almost all distributions, the same pattern (Theory, result 6): the excess x − u is larger than y with probability (1 + ξy/σ)^(−1/ξ). If a share τ of all values lies above u, then

```math
P(x \gt u+y) = \tau\left(1+\frac{\xi y}{\sigma}\right)^{-1/\xi} = p \quad\Longrightarrow\quad \text{limit} = u+\frac{\sigma}{\xi}\left[\left(\frac{\tau}{p}\right)^{\xi}-1\right]
```

For ξ = 0 the limit is u + σ ln(τ/p). The two unknowns come from two means: the plain mean b₀ = σ/(1 − ξ), and the mean b₁ = σ/(2(2 − ξ)) of the values, each weighted with the share of values above it. Solving for the unknowns gives

```math
\xi = 2-\frac{b_0}{b_0-2b_1}, \qquad \sigma = \frac{2\,b_0\,b_1}{b_0-2b_1}
```

### 9. What an alarm is worth

Before the alarm, the odds that a row is strange are π to 1 − π. By the rule of Bayes, an alarm multiplies them by the ratio of the two rates:

```math
\frac{P(\text{strange}\mid\text{alarm})}{P(\text{normal}\mid\text{alarm})} = \frac{\pi}{1-\pi}\cdot\frac{r}{f}
```

If one row in 1,000 is strange, an alarm must be 999 times more frequent among strange rows before half of the alarms are right. Finding 100% instead of 90% hardly helps with that. Only fewer false alarms do.

## [L3] In practice

Nine cases. The first is about the right comparison, the next three about choosing a detector, two about attackers, and the last three about the people who work with the alarms, stand behind them, or count them.

### 1. Seven calls instead of 483 alarms: stream.py

The first picture looked back at seven finished months. A running system sees only the past. So stream.py compares every half hour with the same half hour of the last eight weeks. It takes the logarithm of the ratio, because half as many and twice as many should count the same.

```python
"""The taxis once more, without looking ahead: every half hour against the same half hour of the
last eight weeks. Then single alarms become incidents."""

import numpy as np
import pandas as pd

import data

type Array = np.ndarray

WEEK, LIMIT = 7 * 48, 4.0


def surprise(x: Array, steps: int) -> Array:
    """The logarithm of value / usual, averaged over the last steps, in units of its own usual
    size over the last four weeks."""
    past = [np.r_[np.full(k * WEEK, np.nan), x[: -k * WEEK]] for k in range(1, 9)]
    ratio = pd.Series(np.log(x / np.median(past, axis=0))).rolling(steps).mean()
    size = 1.4826 * ratio.abs().rolling(4 * WEEK, min_periods=WEEK).median().shift(1)
    return (ratio / size).to_numpy()


def incidents(alarm: Array, gap: int = 48) -> list[Array]:
    """Alarms with less than a day between them belong together."""
    places = np.flatnonzero(alarm)
    return np.split(places, np.flatnonzero(np.diff(places) > gap) + 1)
```

With a mean over four hours and a limit of 4, five months give 483 alarms. Nobody wants 483 calls. But alarms come in crowds. If those with less than a day between them count as one incident, seven are left:

| From | To | Alarms | Passengers | Why |
| --- | --- | --- | --- | --- |
| Sat 1 Nov, 04:00 | Sun 2 Nov, 06:00 | 16 | More | The night after Halloween, and the hour that came twice |
| Tue 25 Nov, 21:30 | Sun 30 Nov, 11:30 | 144 | Fewer | Thanksgiving |
| Thu 18 Dec, 02:30 | Fri 19 Dec, 05:00 | 8 | More | Unknown. Two late nights in the week before Christmas |
| Wed 24 Dec, 08:00 | Fri 2 Jan, 11:30 | 234 | Fewer | Christmas and New Year |
| Sun 4 Jan, 03:30 | Sun 4 Jan, 05:30 | 5 | Fewer | Unknown |
| Mon 19 Jan, 09:00 | Mon 19 Jan, 09:00 | 1 | Fewer | Martin Luther King Day |
| Mon 26 Jan, 16:30 | Wed 28 Jan, 05:30 | 75 | Fewer | The storm |

The call for the storm comes on Monday at half past four in the afternoon, before the night of the storm. The grouping does most of the work: without any mean, 469 single alarms make ten incidents.

Christmas will come again, and somebody will be called again. A higher limit is no answer. At Christmas the score climbs to 22, in the storm to 46, and in the night of the extra hour to 8. A limit that silences Christmas also silences the extra hour, and every storm less than half as strong. Known days belong into the baseline. But they need one of their own, and exercise 9 shows how badly “a holiday is a Sunday” works.

### 2. Which detector is the best? tables.py

ADBench collects 47 tables in which the strange rows are known: illnesses, faults, frauds, odd letters. tables.py runs eight detectors on each, with at most 10,000 rows per table. The labels are only used to judge the result.

| Detector | Mean AUC | Mean average precision | Mean rank | Best on |
| --- | --- | --- | --- | --- |
| 8 random rows | **0.774** | 0.373 | 3.57 | 9 tables |
| Isolation forest | 0.761 | **0.376** | 4.29 | 10 |
| Mahalanobis | 0.758 | 0.327 | 4.74 | 3 |
| 20th neighbour | 0.755 | 0.338 | **3.46** | 7 |
| One-class machine | 0.741 | 0.358 | 4.95 | 3 |
| tails | 0.739 | 0.341 | 4.84 | 7 |
| 5th neighbour | 0.733 | 0.309 | 4.47 | 5 |
| Local outlier factor | 0.655 | 0.230 | 5.68 | 6 |

![tables.csv from tables.py · 47 tables of ADBench, at most 10,000 rows each](images/5-tables.png)

*tables.csv from tables.py · 47 tables of ADBench, at most 10,000 rows each*

**There is no winner.** Every detector is the best one somewhere. The orange dots belong to one table of network attacks: five detectors find nearly all of them there, and the 20th neighbour does far worse than chance, with an AUC of 0.12. Case 6 explains why. The first line cannot be told apart from the isolation forest (p = 0.06) or from the 20th neighbour (p = 0.95). The one-class machine loses to it on 35 of the 47 tables, mostly by a little. Only the local outlier factor falls far behind. It looks for rows that are strange in their neighbourhood, and that is seldom what the labels mean. Goldstein and Uchida (2016) compared 19 methods and give the same advice: without further knowledge, do not start with a local one.

**The table matters more than the detector.** The best detector of each table would reach 0.827 on average, and the worst 0.581. Without labels, nobody knows which is which.

**Sometimes the labels mean something else.** On four tables no detector reaches 0.6. There the rows that were marked as anomalies do not stand out in these columns. No detector can know what was meant.

Two more questions come up every time. **How many random rows?** Hardly any:

| Rows per draw, 100 draws | 2 | 4 | 8 | 16 | 32 | 64 | 128 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Mean AUC | 0.759 | 0.769 | 0.774 | 0.779 | 0.772 | 0.772 | 0.765 |

A single draw of eight rows gives 0.716, three draws 0.761, ten draws 0.772, and 300 draws 0.775. So 80 distances per row are enough, however large the table is.

**Do the columns need scaling?** Less than one would think:

| Columns | 8 random rows | 20th neighbour | Isolation forest | tails |
| --- | --- | --- | --- | --- |
| As they are | 0.759 | 0.743 | 0.761 | 0.739 |
| In standard deviations | 0.774 | 0.755 | 0.761 | 0.739 |
| In median distances | 0.778 | 0.757 | 0.761 | 0.739 |
| Replaced by their ranks | 0.751 | 0.653 | 0.752 | 0.739 |

Random cuts do not care about units. Distances gain a little from equal scales. Ranks take away what matters most, namely how far outside a value lies.

Take a simple detector, and spend the time on the columns, the baseline and the labels.

### 3. What goes wrong decides: columns.py and reasons.py

Averaged over many tables, detectors look alike. For a certain kind of fault, they are worlds apart. **One column among many.** A row is normal in all columns but one, and there it is six standard deviations out. This is the share of such rows that is found with 1% false alarms:

| Columns | Largest value of all columns | Squared distance | 20th neighbour | tails | Isolation forest |
| --- | --- | --- | --- | --- | --- |
| 1 | 100.0% | 100.0% | 99.9% | 99.9% | 99.9% |
| 10 | **99.7%** | 97.8% | 97.5% | 29.2% | 7.5% |
| 100 | **98.3%** | 48.7% | 50.5% | 5.7% | 2.6% |
| 1,000 | **94.4%** | 6.5% | 6.1% | 2.1% | 1.1% |

The popular isolation forest picks its columns by lot, and with ten columns it mostly cuts in the wrong ones. The simplest idea of all, one look at the largest value, wins by far. But if the same distance is spread evenly over 100 columns, the largest value finds 4.9% and the squared distance still 48.7%. So run both. They are blind in different places (Theory, result 7).

**A broken sensor among similar ones.** The table satimage has 36 columns: nine neighbouring pixels in four colours. They rise and fall together. reasons.py makes one value wrong by four standard deviations in 1,000 normal rows, and asks two questions. Is the row found? And which column gets the blame?

| Detector | Row found | Right column named |
| --- | --- | --- |
| Mahalanobis | **100.0%** | **100.0%** |
| 8 random rows | 7.9% | 99.8% |
| Isolation forest | 0.7% | 87.8% |
| tails | 0.6% | 98.7% |

A pixel looks like its neighbours. A detector that knows this sees at once that one of them is out of line. For the others, four standard deviations in one of 36 columns are nothing special.

The blame works for every detector. Replace one value by the median of its column, and see how much the score falls. The largest fall names the column. For Mahalanobis, derivation 4 does it without any trial:

```python
def replace_each(name: str, known: Array, rows: Array) -> Array:
    """How much the score falls when one column gets its median, for every row and column."""
    columns = known.shape[1]
    changed = np.repeat(rows[:, None], columns, axis=1)  # one copy of a row per column
    each = np.arange(columns)
    changed[:, each, each] = np.median(known, axis=0)
    scores = DETECTORS[name](known, np.vstack([rows, changed.reshape(-1, columns)]))
    return scores[: len(rows), None] - scores[len(rows) :].reshape(-1, columns)


def leave_each(known: Array, rows: Array) -> Array:
    """How much of the squared distance a column adds to the distance without it."""
    precision = np.linalg.pinv(np.cov(known.T), hermitian=True)
    return ((rows - known.mean(0)) @ precision) ** 2 / np.diag(precision)
```

The second function is also better in a harder case. If the wrong value is copied from another row, it is ordinary in itself. Only the combination is wrong. Then the median names the right column for 58.5% of the rows, and the comparison with the other columns for 75.6%.

### 4. Ten labels beat eight detectors: labels.py

Say that somebody has confirmed a few alarms. What are they worth? labels.py takes the 21 tables with at least 200 anomalies. Half of the rows are for learning. Some anomalies among them are labelled. All other rows count as normal, and this is wrong for the anomalies that nobody has found yet.

![labels.csv from labels.py · 21 tables of ADBench, three random halves each](images/6-labels.png)

*labels.csv from labels.py · 21 tables of ADBench, three random halves each*

A linear model with a single labelled case is already as good as the detectors. With ten cases it is far ahead, and from thirty on a random forest is better still. This holds not only on average. With ten labels, the linear model beats the isolation forest on 15 of the 21 tables, and with 100 labels on 20.

The authors of ADBench came to the same conclusion. So the first detector has two tasks. It finds something, and it collects the labels that will replace it.

### 5. Old attacks and new ones: attacks.py

If labels are so good, who needs detectors? attacks.py uses connections in a computer network, with four families of attacks. The boosted trees of 12.9 learn from labelled attacks. The detectors see normal connections only. All thresholds allow 1% false alarms.

| Family | Trees that know the family | Trees that know only the other three | Isolation forest | 5th neighbour | 8 random rows |
| --- | --- | --- | --- | --- | --- |
| Flooding a server | **100.0%** | 86.0% | 87.1% | 88.6% | 69.9% |
| Looking for open doors | **99.6%** | 33.1% | 70.2% | 51.6% | 35.6% |
| Getting in from outside | **97.1%** | 28.3% | 2.6% | 8.8% | 2.7% |
| Taking over from inside | **78.7%** | 40.3% | 10.9% | 73.9% | 40.3% |

What the trees have seen before, they find. They also recognize most of a new kind of flood. But of the other three families they miss most as long as these are new, and in two of them a detector finds about twice as many. No detector finds much of the third family, for example somebody who logs in with a guessed password. That looks like a normal connection, because it is one. So use both: a classifier for the known, a detector for the new, and other means for what looks normal.

Two warnings. The forest depends on luck: with six different seeds, it finds between 51% and 70% in the second line. And the data come from a simulated network of 1998. They show a principle, not the attacks of today.

### 6. A flood hides itself: flood.py

Detectors learn from yesterday’s rows, and nobody has cleaned those. flood.py mixes connections of one attack, a flood of half-open connections, into 10,000 known rows. Then it looks for other connections of the same attack.

![flood.csv from flood.py · network connections of NSL-KDD, attack neptune](images/7-flood.png)

*flood.csv from flood.py · network connections of NSL-KDD, attack neptune*

Without any attack among the known rows, all of these detectors find at least 79%. With ten rows of the attack, one in a thousand, the nearest neighbour finds only a third. With thirty, the 20th neighbour finds only a quarter. The strange rows now have company, and company is what these detectors look for.

Small samples hold out much longer. If one row in a hundred belongs to the attack, a sample of eight contains none of them in 92% of the draws, and a sample of 64 in 53%. More rows would make the detector worse (Theory, result 3). At this point the isolation forest and tails still find almost everything, and tails even at 3%.

At 10%, none of them finds more than 35%. What fills a tenth of the table is not rare, and no method of this chapter will call it strange. A flood is a matter of numbers, so count: connections per minute, compared with the same minute of last week, as in case 1.

### 7. A hundred alarms a day: fraud.py

Real card payments from two days of 2013, in order of time: 284,807 in all. The columns were disguised by the bank. The first half is for learning. In the second half, 223 of 142,404 payments are frauds. A team can check the first 100 of the list, or the first 1,000:

| Method | AUC | Average precision | Frauds among the first 100 | Among the first 1,000 |
| --- | --- | --- | --- | --- |
| tails | 0.957 | 0.152 | 38 | 125 |
| 8 random rows | 0.961 | 0.104 | 30 | 95 |
| Isolation forest | 0.959 | 0.112 | 24 | 95 |
| Mahalanobis | 0.957 | 0.075 | 10 | 81 |
| Boosted trees with 269 labelled frauds | 0.974 | 0.772 | **95** | **189** |

By AUC, the four detectors are equal, and 0.96 sounds excellent. For the team, one of them is almost four times as good as another. AUC looks at the whole list, and the team only at its top. Judge a detector by the number of rows that somebody will check.

Labels change the picture again. Ten labelled frauds give between 40 and 84 hits among the first 100, depending on which ten they are. With all 269 it is 95 of 100. And the amount of money alone is useless (AUC 0.444). Thieves take ordinary sums.

### 8. Rare is not wrong: rare\_groups.py

Here are 151 Adélie penguins and a few birds of another species, Gentoo. A detector gets four body measurements and flags the strangest 5% of all birds.

| Gentoo in the group | Flagged Adélie, 8 random rows | Flagged Gentoo, 8 random rows | Flagged Adélie, isolation forest | Flagged Gentoo, isolation forest |
| --- | --- | --- | --- | --- |
| 5 | 2.0% | **100.0%** | 2.0% | **100.0%** |
| 10 | 0.0% | **80.0%** | 0.6% | **71.5%** |
| 20 | 0.0% | **45.0%** | 1.6% | **33.2%** |
| 60 | 2.4% | 12.4% | 3.0% | 10.8% |
| 120 | 5.6% | 4.7% | 4.3% | 6.2% |

Nothing is wrong with these birds. They are only few. Ten Gentoo penguins carry all the suspicion, and among 120 of their kind the same birds would be ordinary.

Now put customers in their place. People from a small village, people with a rare name, people who use the website with a screen reader. Every false alarm costs them a blocked card or an awkward call, again and again. So compare the share of alarms between groups. If it differs without a good reason, do what case 1 did with the hours of the week: compare like with like, and give each group its own baseline.

### 9. How not to count: lucky.py

In a time series, trouble lasts. Many papers therefore count a whole stretch as found as soon as one value in it gives an alarm. This is called point adjustment, and it sounds fair, since one call is enough. But look what happens to random numbers on the taxi data, where five stretches make up 10% of all values:

| Share of values with an alarm | 0.3% | 1% | 3% | 10% | 30% |
| --- | --- | --- | --- | --- | --- |
| F1, value by value | 0.01 | 0.02 | 0.05 | 0.10 | 0.15 |
| F1 with point adjustment | 0.61 | **0.90** | 0.88 | 0.69 | 0.43 |

The random numbers know nothing, and they reach an F1 of 0.90. With 1% random alarms, a stretch of 207 values is hit in seven of eight cases, and then all 207 count as found. Kim and others (2022) showed that random scores can beat published methods this way. Count what matters to the person who is called: which incidents were found, how late, and how many false calls came per week.

### Common mistakes

- **A higher threshold as the cure for too many alarms.** First take out what is usual, then join what belongs together.
- **Mean and standard deviation from data with outliers in them.** Use the median and the MAD.
- **Praise for 99% accuracy.** If one row in 1,000 is strange, “never an alarm” reaches 99.9%.
- **AUC for a team that checks 100 rows a day.** Count the hits among the first 100.
- **The best of eight detectors, chosen with the test labels.** That is the 0.827 of case 2, which nobody gets in use.
- **The local outlier factor on data with duplicates.** If 20 rows are equal, the distance is 0 and the density infinite. scikit-learn warned about this on six of the 47 tables.
- **Alarms without a reason.** Name the column and the expected value, or nobody can act.
- **Answers that nobody records.** Each confirmed or rejected alarm is a label, and ten of them beat the detector.
- **Deleting outliers from the data without looking.** Some are typing errors. Others are the discovery.

## [L3–L4] Rust

Anomaly detection often runs where Python does not: in a payment gateway, on a router, inside a machine. The crate anomaly-rs has no dependencies.

| Module | What it does |
| --- | --- |
| few.rs | Distance to the nearest of eight random rows |
| forest.rs | Isolation forest with flat trees |
| seasonal.rs | A stream with a weekly rhythm, and incidents |
| threshold.rs | P-values, a limit on false alarms, limits beyond the data |
| metrics.rs | AUC, and hits among the first rows |
| rows.rs, random.rs, parallel.rs | A flat table, random numbers, work on all cores |

### Eight rows in one register: few.rs

```rust
//! A stranger knows nobody: how far is it to the nearest of eight random rows?

use crate::{parallel, random::Random, rows::Rows};

/// The rows of one draw. Eight 32-bit numbers fill one 256-bit register.
pub const ROWS: usize = 8;

/// The mean distance to the nearest known row over many draws of eight.
pub fn score(known: &Rows, new: &Rows, draws: usize, seed: u64, threads: usize) -> Vec<f32> {
    let mut random = Random::new(seed);
    // One draw lies on its side: [column][row], so that one column of all eight is together.
    let mut sides: Vec<[f32; ROWS]> = Vec::with_capacity(draws * known.width);
    for _ in 0..draws {
        let picked = random.choose(ROWS, known.len());
        for j in 0..known.width {
            sides.push(std::array::from_fn(|k| known.row(picked[k])[j]));
        }
    }
    parallel::collect(new.len(), threads, |range| {
        range
            .map(|i| {
                let nearest = sides.chunks_exact(new.width).map(|side| nearest(side, new.row(i)));
                nearest.sum::<f32>() / draws as f32
            })
            .collect()
    })
}

/// The distance from a row to the nearest of the eight.
fn nearest(side: &[[f32; ROWS]], row: &[f32]) -> f32 {
    let mut squared = [0.0; ROWS];
    for (column, &x) in side.iter().zip(row) {
        for (sum, &known) in squared.iter_mut().zip(column) {
            let gap = x - known;
            *sum = gap.mul_add(gap, *sum);
        }
    }
    squared.into_iter().fold(f32::INFINITY, f32::min).sqrt()
}
```

The usual way computes one distance after the other. Here all eight grow at the same time, one column per step. The eight random rows lie on their side, so the eight numbers of a column are next to each other in memory. The inner loop has a fixed length of eight, and the compiler turns it into two vector instructions, vsubps and vfmadd231ps, without any special code.

**A trap in one flag.** mul\_add promises to round only once. If the compiler may use the instruction for it, it is the fastest way. If not, it calls a function of the C library for every single number. The file .cargo/config.toml says target-cpu=native. Without this line, the same source needs 52,500 to 52,900 ns per row instead of about 1,850, which is 28 times slower. So use mul\_add only together with the flag, and measure once without it.

### Flat trees: forest.rs

```rust
//! Isolation forest with flat trees: cut at random until every row is alone.

use crate::{parallel, random::Random, rows::Rows};

/// A cut: rows with a value up to `cut` go to `left`, the others to `left + 1`. In a leaf
/// `left` is 0 and `cut` holds the number of cuts to get here.
#[derive(Clone, Copy, Debug)]
struct Node {
    column: u32,
    left: u32,
    cut: f32,
}

impl Node {
    const EMPTY: Self = Self { column: 0, left: 0, cut: 0.0 };
}

pub struct Forest {
    trees: Vec<Vec<Node>>,
    usual: f32,
}

/// The mean number of cuts that separate one of `n` rows from the others.
pub fn usual(n: usize) -> f64 {
    2.0 * (2..=n).map(|k| 1.0 / k as f64).sum::<f64>()
}

impl Forest {
    pub fn fit(known: &Rows, trees: usize, rows: usize, seed: u64, threads: usize) -> Self {
        let rows = rows.min(known.len());
        let depth = rows.next_power_of_two().ilog2();
        let trees = parallel::collect(trees, threads, |range| {
            range
                .map(|tree| {
                    let mut random = Random::new(seed ^ ((tree as u64) << 32));
                    let mut some = random.choose(rows, known.len());
                    let mut tree = Sapling { known, depth, random, nodes: vec![Node::EMPTY] };
                    tree.grow(&mut some, 0, 0);
                    tree.nodes
                })
                .collect()
        });
        Self { trees, usual: usual(rows) as f32 }
    }

    /// Scores between 0 and 1; about 0.5 is normal.
    pub fn score(&self, new: &Rows, threads: usize) -> Vec<f32> {
        parallel::collect(new.len(), threads, |range| {
            let mut cuts = vec![0.0f32; range.len()];
            for tree in &self.trees {
                for (sum, i) in cuts.iter_mut().zip(range.clone()) {
                    *sum += walk(tree, new.row(i));
                }
            }
            let scale = -1.0 / (self.trees.len() as f32 * self.usual);
            cuts.into_iter().map(|sum| (sum * scale).exp2()).collect()
        })
    }
}

fn walk(tree: &[Node], row: &[f32]) -> f32 {
    let mut node = tree[0];
    while node.left != 0 {
        let right = u32::from(row[node.column as usize] > node.cut);
        node = tree[(node.left + right) as usize];
    }
    node.cut
}

/// A tree that is still growing.
struct Sapling<'a> {
    known: &'a Rows,
    depth: u32,
    random: Random,
    nodes: Vec<Node>,
}

impl Sapling<'_> {
    /// Cuts the rows `some` at node `at`, and then both sides.
    fn grow(&mut self, some: &mut [usize], at: usize, level: u32) {
        let known = self.known;
        let range = |j: usize| {
            let (mut low, mut high) = (f32::INFINITY, f32::NEG_INFINITY);
            for &i in some.iter() {
                low = low.min(known.row(i)[j]);
                high = high.max(known.row(i)[j]);
            }
            (low < high).then_some((j, low, high))
        };
        let columns = if level < self.depth { known.width } else { 0 };
        let open: Vec<_> = (0..columns).filter_map(range).collect();
        if open.is_empty() {
            self.nodes[at].cut = level as f32 + usual(some.len()) as f32;
            return;
        }
        let (column, low, high) = open[self.random.below(open.len())];
        let cut = (low + self.random.uniform() * (high - low)).min(high.next_down());
        some.sort_unstable_by_key(|&i| known.row(i)[column] > cut);
        let middle = some.partition_point(|&i| known.row(i)[column] <= cut);
        let left = self.nodes.len();
        self.nodes[at] = Node { column: column as u32, left: left as u32, cut };
        self.nodes.extend([Node::EMPTY; 2]);
        self.grow(&mut some[..middle], left, level + 1);
        self.grow(&mut some[middle..], left + 1, level + 1);
    }
}
```

A tree is one vector of nodes with twelve bytes each, and no pointers. The two sides of a cut are neighbours, so one number says where both are. The comparison itself, 0 or 1, picks the side, and there is no branch for the processor to guess. Every tree has a random generator of its own, started from its number. So the forest is the same with any number of threads. The method next\_down keeps the cut below the largest value, or rounding could leave one side empty.

### A stream: seasonal.rs

```rust
//! A stream with a weekly rhythm: every value against the same time in the last eight weeks.
//! One value goes in, one verdict comes out, and the memory never grows.

use std::collections::VecDeque;

/// Numbers in order, with a fast median.
#[derive(Default)]
struct Sorted(Vec<f64>);

impl Sorted {
    fn insert(&mut self, x: f64) {
        self.0.insert(self.0.partition_point(|&y| y < x), x);
    }

    fn remove(&mut self, x: f64) {
        self.0.remove(self.0.partition_point(|&y| y < x));
    }

    fn median(&self) -> f64 {
        let half = self.0.len() / 2;
        if self.0.len().is_multiple_of(2) {
            (self.0[half - 1] + self.0[half]) / 2.0
        } else {
            self.0[half]
        }
    }
}

pub struct Seasonal {
    season: usize,
    steps: usize,
    past: VecDeque<f64>,   // the values of the last eight seasons
    ratios: VecDeque<f64>, // the last few logarithms of value / usual
    sizes: VecDeque<f64>,  // how large their mean was in the last four seasons
    sorted: Sorted,
}

impl Seasonal {
    const SEASONS: usize = 8;

    /// `season` values in one week; the verdict is about the mean of the last `steps`.
    pub fn new(season: usize, steps: usize) -> Self {
        Self {
            season,
            steps,
            past: VecDeque::with_capacity(Self::SEASONS * season + 1),
            ratios: VecDeque::with_capacity(steps + 1),
            sizes: VecDeque::with_capacity(4 * season + 1),
            sorted: Sorted::default(),
        }
    }

    /// How unusual the last few values are, in units of their usual deviation. `None` until
    /// enough of the past is known.
    pub fn push(&mut self, value: f64) -> Option<f64> {
        let mut verdict = None;
        if self.past.len() == Self::SEASONS * self.season {
            let mut same: [f64; Self::SEASONS] =
                std::array::from_fn(|week| self.past[week * self.season]);
            same.sort_unstable_by(f64::total_cmp);
            let usual = (same[3] + same[4]) / 2.0;
            self.ratios.push_back((value / usual).ln());
            if self.ratios.len() > self.steps {
                self.ratios.pop_front();
            }
            if self.ratios.len() == self.steps {
                let mean = self.ratios.iter().sum::<f64>() / self.steps as f64;
                if self.sizes.len() >= self.season {
                    verdict = Some(mean / (1.4826 * self.sorted.median()));
                }
                self.remember(mean.abs());
            }
            self.past.pop_front();
        }
        self.past.push_back(value);
        verdict
    }

    fn remember(&mut self, size: f64) {
        self.sizes.push_back(size);
        self.sorted.insert(size);
        if self.sizes.len() > 4 * self.season
            && let Some(old) = self.sizes.pop_front()
        {
            self.sorted.remove(old);
        }
    }
}

/// Alarms with at most `gap` steps between them belong together: (first, last, how many).
pub fn incidents(alarms: impl Iterator<Item = usize>, gap: usize) -> Vec<(usize, usize, usize)> {
    let mut found: Vec<(usize, usize, usize)> = Vec::new();
    for place in alarms {
        match found.last_mut() {
            Some((_, last, count)) if place - *last <= gap => {
                *last = place;
                *count += 1;
            }
            _ => found.push((place, place, 1)),
        }
    }
    found
}
```

The Python version rebuilds eight copies of the whole series. This one takes a value, gives a verdict, and forgets what is older than eight weeks. The type Option says honestly that there is no verdict in the first nine weeks. Sorted keeps 1,344 numbers in order. To insert one means to move half of them on average, and that is still faster than sorting again. If a series can contain zeros, add a small number to value and usual before the logarithm.

### From scores to alarms: threshold.rs

```rust
//! From a score to an alarm.

/// Scores of rows that are known to be normal.
pub struct Calibration(Vec<f64>);

impl Calibration {
    pub fn new(mut scores: Vec<f64>) -> Self {
        scores.sort_unstable_by(f64::total_cmp);
        Self(scores)
    }

    /// The share of normal scores that are at least as high, the new one included.
    pub fn p_value(&self, score: f64) -> f64 {
        let higher = self.0.len() - self.0.partition_point(|&s| s < score);
        (1 + higher) as f64 / (1 + self.0.len()) as f64
    }

    /// The value that is exceeded with probability `rate`, from the shape of the top 5%.
    pub fn beyond(&self, rate: f64) -> f64 {
        let place = 0.95 * (self.0.len() - 1) as f64;
        let (low, share) = (place as usize, place.fract());
        let start = self.0[low] + share * (self.0[low + 1] - self.0[low]);
        let excess: Vec<f64> = self.0.iter().filter(|&&s| s > start).map(|s| s - start).collect();
        let (shape, scale) = pareto(&excess);
        let ratio = 0.05 / rate;
        if shape.abs() < 1e-6 {
            start + scale * ratio.ln()
        } else {
            start + scale / shape * (ratio.powf(shape) - 1.0)
        }
    }
}

/// Shape and scale of a generalized Pareto distribution, from sorted values and two means.
pub fn pareto(sorted: &[f64]) -> (f64, f64) {
    let n = sorted.len() as f64;
    let mean = sorted.iter().sum::<f64>() / n;
    let weighted = sorted.iter().rev().zip(0u32..).map(|(e, i)| e * f64::from(i)).sum::<f64>()
        / (n * (n - 1.0));
    let rest = mean - 2.0 * weighted;
    (2.0 - mean / rest, 2.0 * mean * weighted / rest)
}

/// The rows to act on, so that on average at most `share` of the alarms are false
/// (Benjamini and Hochberg). The most surprising row comes first.
pub fn alarms(p: &[f64], share: f64) -> Vec<usize> {
    let mut order: Vec<usize> = (0..p.len()).collect();
    order.sort_unstable_by(|&a, &b| p[a].total_cmp(&p[b]));
    let limit = |rank: usize| share * (rank + 1) as f64 / p.len() as f64;
    let last = order.iter().enumerate().rposition(|(rank, &i)| p[i] <= limit(rank));
    order.truncate(last.map_or(0, |rank| rank + 1));
    order
}
```

A Calibration can only be made by new, and new sorts. So every method may rely on sorted scores, and nobody can forget to sort them.

### Tests

Eleven tests run in cargo test. In 100,000 random trees, the mean number of cuts for 0, 1, 2 and 10 is within 0.01 of derivation 5. Equal rows end in a single leaf with the score 0.5. The scores do not change with the number of threads. A stream with one missing hour gives one alarm, at that hour. The eight p-values of the worked example come out exactly, and exponential values have the shape 0.

### What the Rust runs show

The program first compares itself with Python. The 7,289 verdicts on the taxis differ by at most 2 · 10⁻¹⁴, and they give the same 483 alarms and 7 incidents. The p-values, the alarms and the limits agree to 10⁻¹². The random methods use other random numbers, so only their quality can be compared: the AUC on the three tables is 0.913, 0.994 and 0.958 for eight random rows, against 0.915, 0.994 and 0.959 in Python.

Then the card payments, with 142,403 known rows, 142,404 new ones and 29 columns. All ranges are over four runs:

| Time per new row | Python | Rust, one thread | Rust, two threads |
| --- | --- | --- | --- |
| 8 random rows | 15.6–18.1 µs, few.py | 1.84–1.87 µs | 0.93–0.96 µs |
| Isolation forest with 100 trees | 3.4–6.4 µs, scikit-learn | 2.04–2.10 µs | 1.02–1.07 µs |
| One value of a stream |  | 0.14 µs |  |

On two cores, both detectors look at a million payments in about a second. To learn the forest takes 19 ms, and eight random rows learn nothing at all.

### Published crates: anomaly-ext

The same three tables with published crates, on one core. The times include learning and scoring:

| Crate | cardio | shuttle | thyroid | Time on shuttle (10,000 rows) |
| --- | --- | --- | --- | --- |
| This chapter, 8 random rows | 0.913 | 0.994 | 0.958 | 6–7 ms |
| This chapter, isolation forest | 0.919 | 0.997 | 0.978 | 25–26 ms |
| extended-isolation-forest 0.2.3, plain cuts | 0.911–0.937 | 0.997–0.998 | 0.976–0.985 | 108–114 ms |
| extended-isolation-forest 0.2.3, slanted cuts | 0.910–0.936 | 0.990–0.993 | 0.953–0.967 | 106–109 ms |
| rcf3 0.6.0, online isolation forest | 0.951 | 0.994 | 0.973 | 109–111 ms |
| rcf3 0.6.0, random cut forest, rows in the order of the file | 0.304 | 0.944 | 0.916 | 0.8–1.5 s |
| rcf3 0.6.0, random cut forest, rows shuffled | 0.871 | 0.700 | 0.913 | 0.8–0.9 s |
| petal-neighbors 0.19.0, 20th neighbour | 0.790 | 0.796 | 0.965 | 1.1–1.6 s |
| libsvm-rs 0.9.3, one-class machine | 0.935 | 0.991 | 0.959 | 2.6–3.8 s |

The random cut forest is made for streams. It prefers new rows and forgets old ones, so the order decides. In the file of heartbeats, all strange rows stand at the end. The forest has just learned them when it is asked, and finds them normal: 0.304 is far worse than chance. Use it for streams, and never for a sorted table.

On the taxis it shows what a general method misses. It sees windows of one day and knows nothing of weeks. Its 483 highest scores belong to 37 incidents, and only four of our seven are among them. The plain comparison with past weeks does better, because it knows what a week is.

## [L4] Theory and proofs

Seven results. The first three say what a detector can see at all, the next three what it can promise, and the last one what too many columns do.

### 1. Strange rows hide each other

A single value can move the mean and the standard deviation as far as it likes. Both break with one bad row in n. The median and the MAD hold until half of the rows are bad. Nothing can do better in general: if more than half of the rows are replaced, no rule can tell which part is the real one.

The same is true for the ellipse. In animals.py, three dinosaurs among 65 species are enough to hide one of them. This is called **masking**. The densest half has a determinant that three rows, or thirty, cannot disturb.

**Why every step of densest\_half makes the ellipse smaller** (Rousseeuw and Van Driessen, 1999). Let h rows have the mean m and the covariance S, both computed with 1/h. Their average D² is always d. The h closest rows have an average of λd with λ ≤ 1, because no other h rows are closer. Measured with λS instead of S, their average is d again. Now, among all pairs of a middle and a matrix for which the average D² of given rows is d, their own mean and covariance have the smallest determinant. So

```math
\det S_{\text{new}} \;\le\; \det(\lambda S) = \lambda^{d}\det S \;\le\; \det S
```

There are finitely many halves, so the steps come to an end.

### 2. When is “rare” the same as “strange”?

Let p be the density of normal rows and q that of strange ones. For every rate of false alarms, the best test puts its threshold on the ratio q(x)/p(x). This is the lemma of Neyman and Pearson. A detector that flags low density looks at p alone. **It is the best test exactly if q is constant, which means that strange rows are spread evenly over the whole space.** Every detector without labels makes such an assumption, although it seems to make none.

And “evenly” depends on the units. If y = T(x) is a new scale, the density of y is p(x)/|T′(x)|. Take the cumulative distribution F itself as the new scale. Then y is uniform between 0 and 1, all values are equally dense, and nothing is rare any more. With other scales, any order of the rows can be produced (Le Lan and Dinh, 2021). This is no theory for theorists: with and without logarithms, animals.py names different animals. The choice of columns and units decides what counts as strange, so it needs knowledge of the subject.

**The most probable row can be the strangest.** Take 100 independent standard normal columns. The row with 0 everywhere has the highest density of all. But of 100,000 random rows, none is closer to it than 7.3, and none is farther away than 12.9. A row of zeros, from a sensor that died, is unlike anything seen before, and no threshold for low density will ever find it. Look at both ends of a score: too far, and suspiciously close.

### 3. Why small samples see more

Let a share π of the known rows belong to a crowd: many strange rows that resemble each other, far from the rest. How does a new member of the crowd look?

The **k-th neighbour** among n rows is a member of the crowd as soon as the crowd has k rows. So this detector goes blind at π = k/n. With 10,000 rows and k = 20, that is 0.2%.

A **sample of m rows** contains no member of the crowd with probability (1 − π)^m. In these draws, the new row is as far from everybody as it should be. So its mean distance is about (1 − π)^m times what it would be without the crowd. That stays high as long as π is well below 1/m. For m = 8 this means some percent, whatever n is.

More data make the nearest neighbour worse, not better, if the crowd grows with them. The price of small samples is a blurred picture. Eight rows cannot see a narrow gap between two groups. The best m lies in between, and In practice, case 2, shows that it hardly matters between 4 and 64.

### 4. The promise of ν

**At most a share ν of the known rows is outside the border, and at least a share ν are support vectors** (Schölkopf and others, 2001).

The proof takes three lines. By derivation 7, a row outside carries the full weight 1/(νn). All weights add up to 1, so there are at most νn such rows. No weight is larger than 1/(νn), so at least νn rows must carry some weight to reach the sum of 1. ∎

The promise is about the rows that the machine has seen. nu.py fits 200 eruptions with ν = 0.1 and looks at 72 new ones:

| Kernel width γ | Outside, known | Support vectors | Outside, new |
| --- | --- | --- | --- |
| 0.1 | [9.0%](../../part-00-orientation/01-how-to-use-this-series.md) | 10.5% | 9.7% |
| 2 | 6.5% | 13.5% | 9.7% |
| 50 | 0.0% | 71.5% | 72.2% |

In the last line the kernel is so narrow that the border is drawn around every single eruption. The promise is kept, and the model is worthless.

### 5. A promise about new rows

**If the new row is normal, its conformal p-value is at most α with probability at most α.** This holds for every detector and every distribution.

Proof. The n set-aside rows and the new one come from the same distribution, and the detector has seen none of them. So all orders of the n + 1 scores are equally probable. The p-value is at most α only if the new score is among the ⌊α(n + 1)⌋ highest. The probability is ⌊α(n + 1)⌋/(n + 1) ≤ α. Ties only make p larger. ∎

For many new rows, the p-values share the same set-aside rows, so they are not independent. Bates and others (2023) proved that they depend on each other in a harmless direction, and that the rule of Benjamini and Hochberg keeps its promise. promised.py puts it to work on network connections, with batches of 1,000 and at most 10% false alarms:

| Attacks in the batch | Normal rows set aside | Alarms that were false | Attacks found |
| --- | --- | --- | --- |
| 50 | 100 | 0.1% | 0.1% |
| 50 | 300 | 6.3% | 39.9% |
| 50 | 1,000 | 8.3% | 62.8% |
| 50 | 10,000 | 9.6% | 72.2% |
| 5 | 1,000 | 0.7% | 0.9% |
| 5 | 10,000 | 10.2% | 6.7% |

The 10.2% in the last line are within the noise of 1,000 random batches. A fixed threshold at 1% false alarms finds 76% of the attacks in both cases. But with 50 attacks 22% of its alarms are false, and with 5 attacks 75%. The promise has its price, too: with only five attacks among a thousand rows, it can hardly be kept in any other way than by staying silent.

**How many rows to set aside?** The smallest possible p-value is 1/(n + 1). For k alarms among m rows it must be at most αk/m, so n must be at least m/(αk) − 1. To find five attacks in 1,000 rows with α = 10%, that is 1,999 rows, and then the attacks must beat every single one of them.

### 6. Beyond the largest value

A machine sends a value every second. One false alarm a week would be fine, which is one in 604,800. Nobody has that many clean values. Where is the limit?

The central limit theorem describes means. There is a counterpart for the largest values (Balkema and de Haan, 1974; Pickands, 1975): **for almost every common distribution, the excess above a high start u approaches a generalized Pareto distribution, as u grows.** Its shape ξ tells the kind of tail. For ξ < 0 there is a largest possible value. For ξ = 0 the tail falls like exp(−y/σ), as for normal and exponential data. For ξ > 0 it falls like a power, and extreme values keep coming. So the top 5% of the values are enough to look beyond the last one (derivation 8).

beyond.py sees 10,000 values and wants one false alarm in 100,000. The table shows how many times too many there really are, in the median of 1,000 runs:

| Distribution | Mean + 4.26 standard deviations | Largest value seen | Top 5%, extended |
| --- | --- | --- | --- |
| Normal | **1.0** | 6.8 | 3.1 |
| Exponential | 515.5 | 6.8 | **1.0** |
| Student t with 4 degrees of freedom | 192.0 | 7.3 | **1.7** |
| Lognormal | 871.0 | 7.0 | **0.6** |

The formula with the standard deviation is perfect for normal data, and off by a factor of hundreds for everything else. Scores of detectors are never normal. On the scores of real connections, with 1,000 values and one wanted alarm in 10,000, the extended tail gave 1.6 to 7 times too many, the largest value about 10 times, and the formula 7 to 110 times. So the method is worth having, and still not exact. It is the basis of SPOT, which watches streams with a moving limit (Siffer and others, 2017).

### 7. Useless columns drown an anomaly

A strange row has the value δ = 6 in one of d standard normal columns. Which statistic sees it?

The **squared distance** of a normal row has mean d and standard deviation √(2d). The strange row adds δ² = 36. At 100 columns, the noise is 14, and 36 still stands out. At 1,000 columns it is 45, and the signal is gone. A distance needs δ² well above √(2d).

The **largest value** of a normal row grows only like √(2 ln d). For 1% false alarms, the limit is 2.6 with one column and 4.4 with 1,000. A six is visible with any number of columns.

It is the other way round if every column moves by a little. A distance adds up the small steps, and the largest value sees none of them. The **isolation forest** is the weakest here. A path has eight cuts, and each picks a column by lot. With 10 columns, the right one is among them with probability 1 − 0.9⁸ = 57%, and with 100 columns in 8% of the cases. Case 3 of the practice section shows the numbers.

## [L4] At scale and in production

### What each detector costs

timings.py scores the card payments: 29 columns, two cores, ranges over four runs.

| Detector | Known rows | Learning | Time per new row | Grows with the known rows |
| --- | --- | --- | --- | --- |
| Mahalanobis | 142,403 | none to speak of | 0.2 µs | No |
| Isolation forest, scikit-learn | 142,403 | 0.15–0.17 s | 3.4–6.4 µs | No |
| tails | 142,403 | none to speak of | 6.4–6.7 µs | Hardly |
| 8 random rows, 100 draws | 142,403 | none | 15.6–18.1 µs | No |
| Local outlier factor | 10,000 | 0.13–0.14 s | 13.0–14.9 µs | Yes |
| 20th neighbour | 142,403 | 0.01 s | 161–285 µs | Yes |
| One-class machine | 10,000 | 2.0–2.7 s | 220–312 µs | Yes, and learning grows faster still |

For a single payment, all of them are fast enough. With millions of rows, the difference counts. The neighbours look at every known row for every new one. With a million known rows, each answer would take more than a millisecond. The one-class machine keeps half of its rows as support vectors with these settings, and it was given only 10,000 rows for a reason.

A sample costs nothing in quality. On the 47 tables, eight random rows were at least as good as the neighbours among all rows. So keep a random sample of some thousand known rows, renew it every day, and forget the rest.

### A new threshold is cheaper than a new model

The world moves, and the scores move with it. drift.py learns from normal connections of one file, and sets the threshold for 1% false alarms on others of the same file. Then come the normal connections of a second file:

| Detector | False alarms, first file | False alarms, second file | After a new threshold | Attacks found, before and after |
| --- | --- | --- | --- | --- |
| 5th neighbour | 1.0% | 3.0% | 1.0% | 63.0%, 53.0% |
| Isolation forest | 1.2% | 1.8% | 1.3% | 56.0%, 53.3% |
| 8 random rows | 1.2% | 0.5% | 1.3% | 27.6%, 50.8% |

One detector now calls three times too often. Another has become silent, which is worse, because nobody complains about it. The new threshold comes from 1,000 normal rows of the second file, and it repairs all three. The models themselves are unchanged. So renew the threshold often. Renew the model if the attacks found, and not the false alarms, go down.

### One value at a time

A stream does not fit into a table. The detector of case 1 needs only the past at the same hour of the week. In Rust, it keeps 5,376 numbers per series, which is 43 kB, and takes 0.14 µs per value. A million series with one value per half hour are 556 values a second. The processor is idle, and the memory is the limit: 43 GB. With numbers of 32 bits, it is half of that.

Three rules for streams:

- **The verdict before the update.** Judge a value first, and let it into the memory afterwards. Otherwise it helps to judge itself.
- **Medians in the memory.** After a storm, a mean over the last eight weeks stays wrong for eight weeks. The median hardly notices.
- **Late and missing values are normal.** A gap is no zero. Decide before the first day what the detector does with it, and give “no data” an alarm of its own.

### An alarm needs a home

Store every alarm with its score, the version of the model and of the threshold, the reason, and the answer of the person. Without the version, nobody can say later why it rang. Without the answer, there will never be a classifier.

Join alarms first by time, and then by what they share: the same machine, the same shop, the same release. If a hundred machines call in the same minute, there is one problem, and it is not in the machines.

## [L5] Architecture and trade-offs

The detector is the smallest part of the system. Most of the work lies before the score and after it.

### Four questions before any detector

1. **What does an alarm cost, and what does a missed case cost?** If a check costs 10 euros and an unnoticed fraud 200, an alarm is worth it from a probability of 5%. This sets the threshold, not a statistical custom.
2. **Unusual compared to what?** The same hour of last week, the same type of machine, the same customer. Without an answer, the calendar will be the best anomaly.
3. **Who looks, and what can this person do?** An alarm that nobody can act on should not be sent.
4. **Where will labels come from?** Every alarm that somebody confirms or rejects is one. Plan the button for it on the first day.

### From a value to a person and back

| Stage | What it does | In this chapter |
| --- | --- | --- |
| Baseline | Takes out what is usual for this hour, machine or customer | stream.py |
| Score | Two simple detectors with different blind spots | few.py and the largest value per column |
| Threshold | From normal rows set aside, renewed regularly | thresholds.py, drift.py |
| Grouping | Alarms close in time, or with the same cause, become one incident | stream.py: 483 alarms, 7 incidents |
| Reason | Names the column, and the value that was expected | reasons.py |
| Person | Confirms, rejects, acts |  |
| Label | Goes back into a classifier, which soon does most of the work | labels.py, fraud.py |

### A real system to read

At Microsoft, more than 200 product teams sent over four million time series a day to one service (Ren and others, 2019). The values arrive through Kafka, 10,000 to 100,000 in a second. Flink keeps a window of every series in memory and scores each new value. Then a second program looks at the alarms themselves. It joins those of related series into one incident report, and only that reaches a person.

The team had almost no labels. So it put artificial anomalies into real series and trained a small network on them. A new detector is first tried on old data, and then on some of the live series. Whether it stays depends on how often people click on its alarms, and how many were false.

### Which detector?

| Situation | Start with |
| --- | --- |
| One number over time | The same hour in past weeks, with median and MAD, and alarms joined into incidents |
| A table without labels | A few random rows or an isolation forest, and beside it the largest robust z-score of all columns |
| Many sensors that measure nearly the same | Mahalanobis with a robust covariance, and derivation 4 for the reason |
| Dense and sparse groups side by side | Local outlier factor, after removing duplicates |
| Certainly normal rows, and not more than about 10,000 | One-class machine |
| Ten or more labelled cases | A classifier, and a detector beside it for new kinds |
| Pictures, text, sound | Vectors from a pretrained network, then the nearest neighbours |
| “At most one alarm in ten may be false” | Any of these, with conformal p-values |

### Which library?

| Library | Good for | Remarks |
| --- | --- | --- |
| scikit-learn 1.10 | Isolation forest, local outlier factor, one-class machine, robust covariance | First choice for tables |
| PyOD 3.6 | About 60 detectors with one interface, ECOD among them | Useful for comparisons |
| River 0.27 | Detectors that learn from a stream, row by row | Not used in this chapter |
| STUMPY 1.14 | Finds the part of a long series that resembles no other part | Not used in this chapter |
| rcf3 0.6 | Random cut forest for streams, in Rust with Python bindings | See the Rust section |

### Decisions around the detector

| Decision | Advice |
| --- | --- |
| One model for all, or one per group? | One per group if the groups differ by nature and each has some hundred rows. Compare the share of alarms between groups in any case (practice, case 8). |
| Clean the known rows first? | Yes, if it is cheap. Small samples forgive a crowd of one percent, neighbours do not (case 6). |
| A fixed threshold, or a fixed number of alarms per day? | A fixed number fits the team. But on a quiet day it sends nonsense, and on a bad day it hides the size of the problem. Rank the alarms, and report how many are above the threshold. |
| Block, or ask? | Block only what can be undone within minutes. |
| How often to renew? | The threshold often, the model rarely. |

### The law in the European Union

This is an overview and no legal advice.

**Payments.** Whoever pays by card on the internet normally has to prove twice who they are, for example with a code on the phone. A bank may skip this for payments that its analysis finds harmless, if little enough goes wrong. For payments up to 100 euros, frauds may make up at most 0.13% of the value of all its remote card payments. For payments up to 250 euros it is 0.06%, and up to 500 euros 0.01% (Delegated Regulation (EU) 2018/389, Article 18 and annex). A better detector means fewer codes.

**The AI Act.** Systems that judge the creditworthiness of people count as high-risk. Systems that detect financial fraud are expressly excepted. After the changes of 2026, the duties for high-risk systems of this kind apply from 2 December 2027.

**Data protection.** People have the right not to be subject to a decision with serious effects that is made by a machine alone (GDPR, Article 22). A blocked account can be one. There must be a person who looks at it, and a reason that this person can read.

### Running it

Watch these numbers every week:

- **Alarms per day,** in all and per group, and the share that somebody confirmed.
- **Time** from the first strange value to the alarm, and from the alarm to an answer.
- **Cases that others found first:** customers, auditors, the newspaper. Nothing else shows what the detector misses.
- **False alarms on known normal rows** that are sent through the system on purpose. If this number moves, the world has changed, or the data have.
- **The input itself:** empty columns, columns that no longer change, and two nights a year with a strange hour.

## [L6] Frontier

As of December 2026. Most of the papers below are preprints, and their results are the authors’ own.

### Detectors that are trained once

Chapter [12.9](../09-ensembles/README.md) met models that learn from millions of artificial tables, and then predict a new table without any training. The same idea has reached this chapter. **OUTFORMER** (Ding and others, 2026) has seen only artificial tables with artificial anomalies. It reads the rows of a new table and scores them in one pass, without labels, without training and without a choice between detectors. The authors report the best results so far on ADBench and on two new collections, more than 1,500 tables in all.

Others warn. Models that were made for classification and turned around to find anomalies become unstable if the known rows contain some anomalies themselves (Marszałek and others, 2026). And result 2 of the theory applies here as well. A detector must assume what strange rows look like. This one has learned the assumption from whoever wrote the program that makes the artificial tables.

### Choosing without labels

On the 47 tables of this chapter, the best detector for each table would reach a mean AUC of 0.827, and the best single one reaches 0.774. Can a program find out which detector fits, without labels? Ma and others (2023) tested the known ways on 39 tasks, with 297 models to choose from. None was of practical use. Some were no better than a random choice, and the others did not beat an isolation forest with default settings, though they cost much more.

### Time series: the simple ones keep winning

TSB-AD collects 1,070 series from 40 sources and compares 40 methods on them. Simple statistical methods were often better than neural networks (Liu and Paparrizos, 2024). A later study of automatic choices found that foundation models “have yet to deliver”, while averaging a few detectors is accurate and cheap (Liu, Lee and Paparrizos, 2025).

In October 2026, a language model was put to work on the same collection, not as a detector but as its author (Berghaus, 2026). In a loop, it changes one short NumPy program and keeps what scores better. What came out compares the rhythm of a short window with the usual one, by a distance that knows about correlation. The author reports that it beats classical methods, neural networks and foundation models. Ninety years after Mahalanobis, a machine has arrived at his idea.

### Why so many good results did not last

Wu and Keogh (2021) looked at the popular test series and found four faults. Many tasks can be solved with one line of code. In some series, a large part of the values is marked as strange. Labels are wrong, as in the taxi data. And the anomaly often comes at the very end, so that “the last value” is a good answer. Add a rule for counting that rewards random numbers (practice, case 9), and years of progress become hard to see. New collections are better. The habit to keep is older: always run the simplest method first, and random numbers too.

### Pictures

Factories look for scratches and missing screws. The common recipe is a chapter-12.6 idea in new clothes. Cut each picture into patches, describe every patch with a pretrained network, and measure the distance to the nearest patch of a good part. With a single good picture as an example, this reached an AUC of 96.6% on the usual benchmark (Damm and others, 2024). With more pictures, Dinomaly2 (2025) reports 99.9%.

Then came a harder test. MVTec AD 2 has transparent parts, changing light and tiny defects. The best methods of the day stay below 60% there, measured by how well they outline the defects (Heckler-Kram and others, 2026). A problem can look solved because its test has become too easy.

### Open questions

- How can a detector say what it assumes about strange rows, so that people can check it?
- Can detectors, thresholds and grouping be judged together, by what they save and what they cost?
- What promise about false alarms survives if the data change slowly all the time?
- How should a detector treat small groups of people fairly, if being few is what makes them stand out?
- If a language model writes the detector, how do we know that it has not simply learned the benchmark?

## Summary

### Key results

- Unusual compared to what? The storm of January 2015 is invisible in the plain numbers, and the strangest day of all once every half hour is compared with its own past.
- Rare things make most alarms false. With one case in 1,000, a detector that finds 90% with 1% false alarms is right 8% of the time.
- Mean and standard deviation are spoiled by the outlier they should find. Median and MAD are not.
- No detector wins. On 47 tables, the distance to eight random rows is as good as anything else, and the table matters more than the detector.
- Averages hide the differences. For one faulty column among many, the largest value beats everything. For one faulty sensor among similar ones, only the Mahalanobis distance sees it.
- Ten labelled cases are worth more than a better detector.
- A crowd of strange rows looks normal. Small samples see it longer than large ones.
- Few is not wrong. Small groups get most of the alarms, unless somebody looks.
- A promise about false alarms can be kept with any detector, if enough normal rows are set aside.
- Beyond the largest value seen, the shape of the tail says more than a standard deviation.
- Alarms belong together. 483 of them were seven incidents.
- With a common way of counting in time series, random numbers look excellent.

### Numbers from this chapter

| Result | Value | Source |
| --- | --- | --- |
| Taxi passengers more than 3 standard deviations from the mean | 1 of 10,320 half hours, and it is a clock change | first\_picture.py |
| Strangest days of seven months | A storm, six holidays, and the six days next to them | first\_picture.py |
| Alarms without looking ahead | 483 alarms, 7 incidents | stream.py |
| Triceratops, squared distance, limit 13.8 | 12.6 with all rows, 41.6 with the densest half | animals.py |
| Mean AUC on 47 tables | 0.774 for 8 random rows, 0.761 isolation forest, 0.655 local outlier factor | tables.py |
| Best and worst detector of each table | 0.827 and 0.581 | tables.py |
| Six standard deviations in one of 10 columns, found | 99.7% by the largest value, 7.5% by an isolation forest | columns.py |
| One wrong value among 36 similar columns, found | 100% by Mahalanobis, at most 7.9% by the others | reasons.py |
| Average precision with 0, 1, 10, 100 labels | 0.384, 0.386, 0.536, 0.757 | labels.py |
| New kind of attack, found by trees that never saw it | 28% to 86%; known kinds 79% to 100% | attacks.py |
| Attack that fills 1% of the known rows, found | 86% with samples of 8, 35% with 64, 6% with the 20th neighbour | flood.py |
| Frauds among the first 100 payments | 10 to 38 with detectors, 95 with 269 labels | fraud.py |
| Ten penguins of another species among 151, flagged | 80%, and none of the 151 | rare\_groups.py |
| F1 of random numbers with point adjustment | 0.90 | lucky.py |
| Limit for 1 in 100,000 from 10,000 values | With the normal formula, hundreds of times too many unless the data are normal; with the top 5%, 0.6 to 3.1 times | beyond.py |
| False alarms on a second file | 0.5% to 3.0% instead of 1%, repaired by 1,000 rows | drift.py |
| Time per payment on one core | 1.84–1.87 µs for 8 random rows, 2.04–2.10 µs for an isolation forest | anomaly-rs |

### Formula sheet

| Concept | Formula |
| --- | --- |
| Robust z-score | (x − median)/(1.4826 · MAD) |
| Largest possible z-score | (n − 1)/√n |
| Mahalanobis distance | D² = (x − μ)ᵀΣ⁻¹(x − μ), for normal data chi-squared with d degrees of freedom |
| What column j adds to it | ((Pg)\_j)²/P\_jj, with P = Σ⁻¹ and g = x − μ |
| Local outlier factor | Mean density around the neighbours, divided by the density around the row |
| Random rows | Mean over the draws of the distance to the nearest of m rows |
| Isolation forest | 2^(−E\[h\]/c(m)), with c(m) = 2(1/2 + 1/3 + … + 1/m) |
| Expected cuts in one column | Σ (nearest gap on the way to x\_j)/(distance to x\_j), over all other values |
| One-class machine | ρ − Σ α\_i k(x\_i, x), with 0 ≤ α\_i ≤ 1/(νn) and Σ α\_i = 1 |
| Share of right alarms | rπ/(rπ + f(1 − π)) |
| Conformal p-value | (1 + number of set-aside scores at least as high)/(n + 1) |
| At most a share α of false alarms | Largest k with p\_(k) ≤ αk/m |
| Rows to set aside for k alarms among m | n ≥ m/(αk) − 1 |
| Limit beyond the data | u + (σ/ξ)((τ/p)^ξ − 1), and u + σ ln(τ/p) for ξ = 0 |
| Useless columns | Seen by a distance while δ² is well above √(2d), by the largest value while δ is above about √(2 ln d) |
| A sample without the crowd | (1 − π)^m |

### Glossary

| Term | Meaning |
| --- | --- |
| Anomaly, outlier | A row or value that does not fit to the others |
| Point, contextual, collective anomaly | Strange in itself, in its place, or together with others |
| Outlier detection, novelty detection | With strange rows among the known ones, or without |
| Contamination | The share of strange rows among the known ones |
| Masking | Strange rows that hide each other |
| Breakdown point | The share of bad rows from which on an estimate can be anything |
| MAD | The median distance from the median |
| Minimum covariance determinant | Mean and covariance of the half with the smallest ellipse |
| Isolation | Being alone after few random cuts |
| Support vector | A row on the border or outside of it |
| Precision at k | The share of right alarms among the first k |
| Base rate | How frequent the strange rows are |
| Conformal p-value | The rank of a new score among scores of normal rows |
| False discovery rate | The expected share of false alarms among all alarms |
| Generalized Pareto distribution | The common shape of far tails |
| Incident | Alarms that belong together |
| Drift | A slow change of what is normal |
| Point adjustment | Counting a whole stretch as found after a single hit |

### Cheat sheet

| Situation | What to do |
| --- | --- |
| Before anything else | Ask: unusual compared to what? Build that baseline |
| One column | Median and MAD, never mean and standard deviation |
| A table without labels | A few random rows or an isolation forest, and the largest robust z-score per column |
| Columns that move together | Mahalanobis with a robust covariance |
| Too many alarms | Baseline, then grouping, and the threshold last |
| Somebody has confirmed ten cases | Train a classifier, and keep the detector for new kinds |
| A crowd of equal rows | Small samples, and count rows per minute |
| “At most 10% false” | Set normal rows aside, p-values, Benjamini and Hochberg |
| A limit for very rare events | The top 5% and a Pareto tail, then check it |
| “Why me?” | Replace one column at a time, and name the expected value |
| Before the launch | Compare the share of alarms between groups |
| A paper promises an F1 of 0.95 | How was it counted, and what do random numbers get? |

## Exercises

Eighteen exercises, three per level. The numbers in the answer sketches are printed by exercises\_check.py in the [code bundle](code/).

**L1: concepts**

1. A camera in a shop recognizes 99% of all thieves, and wrongly stops 1% of the honest customers. One customer in 1,000 steals. Of 100 people who are stopped, how many are thieves?
2. Strange in itself, strange in its place, or strange together? (a) The heating runs in July. (b) A pulse of 320. (c) One card pays for petrol in ten towns on the same day.
3. Every Christmas, the program of a taxi company gives an alarm. A colleague wants to raise the limit. What do you say?

**L2: computing**

4. Find the z-score and the robust z-score of the last value: 4, 5, 5, 6, 6, 7, 7, 40. What is the largest z-score that eight values allow?
5. Two standardized columns have correlation 0.6. Find the squared Mahalanobis distances of (2, 2) and (2, −2).
6. Random cuts separate the values 0, 1 and 10. How many cuts does each of them need on average, and which scores follow?

**L3: deriving and building**

7. Let the cuts of the isolation forest run in random directions instead of along one column. Does it help on the 47 tables?
8. Rank the rows by three detectors (isolation forest, 8 random rows, Mahalanobis) and average the ranks. Is the average better than the best of the three?
9. Try the limits 3 and 6 in stream.py. Then compare every public holiday with the last Sundays instead of its own weekday. What happens to the incidents?

**L4: proving and estimating**

10. In a batch of m rows, k rows score higher than all n rows that were set aside. Show that they give an alarm only if n + 1 ≥ m/(αk). How many rows must be set aside to find a single strange row among 1,000 with α = 10%?
11. A crowd makes up 3% of the known rows. With which probability does a random sample of 8, 20, 64 or 256 rows contain none of it?
12. A strange row is six standard deviations out in one of d columns. From the mean and the standard deviation of D², estimate at which d half of these rows are found with 1% false alarms.

**L5: designing**

13. A factory has 1,000 machines with 50 sensors each, and one value per minute and sensor. The team accepts ten false calls a day. Which rate of false alarms per value is that? What is wrong with this way of thinking?
14. To check a payment costs 10 euros, an unnoticed fraud costs 200, and one payment in 1,000 is a fraud. How much more frequent must a score be among frauds than among honest payments before an alarm is worth it?
15. A bank finds that customers from one small region get four times as many alarms as others. What do you examine, what do you change, and what do you tell them?

**L6: researching**

16. A foundation model for anomaly detection has learned from artificial tables. Design a test that could show that it is worse than eight random rows on your data.
17. A language model changes a detector in a loop and keeps what scores better on a benchmark. How do you find out whether it has learned the task or the benchmark?
18. Take 100 independent standard normal columns. How probable is a row that is closer to the middle than 7? What does this say about a sensor that sends zeros?

### Answer sketches

**1.** Nine. Of 100,000 customers, 100 steal and 99 of them are stopped, together with 999 honest ones. 99/1,098 is 9.0%.

**2.** (a) In its place, or rather in its time. (b) In itself. (c) Together: each payment alone is ordinary.

**3.** A limit that is high enough for Christmas also silences smaller trouble, for example a storm less than half as strong as the one of 2015. Christmas is known in advance, so it belongs into the baseline, compared with last Christmas. Or the alarm is marked as a known day and calls nobody.

**4.** The mean is 10 and the standard deviation 12.17, so z = 2.466, just below the limit of 7/√8 = 2.475. The median is 6 and the MAD is 1, so the robust z-score is 34/1.4826 = 22.9.

**5.** 8/1.6 = 5 and 8/0.4 = 20. Only the second one is above 13.8.

**6.** 1.9, 2.0 and 1.1 cuts. The usual number for three rows is 5/3, and the scores are 0.454, 0.435 and 0.633.

**7.** Hardly. The mean AUC is 0.765 instead of 0.757, and the slanted cuts are better on 23 of the 47 tables. In a larger study with 33 methods on 52 tables, this extended isolation forest had the best mean (Bouman and others, 2024).

**8.** No. The average reaches 0.771, and eight random rows alone 0.774. It beats all three on only two tables. An average protects against a bad choice. It does not see more.

**9.** The limit 3 gives 677 alarms in 12 incidents, and the limit 6 gives 344 in 5. With Sundays as the measure for holidays, there are nine incidents instead of seven. Columbus Day and Veterans Day are now among them, because for taxis they are ordinary working days. Thanksgiving and Christmas still are, because they are no Sundays either. Each of these days needs its own past.

**10.** The k rows have the smallest possible p-value, 1/(n + 1). The rule asks for at most αk/m, and solving for n + 1 gives the claim. For one row among 1,000 this means 9,999 rows, and the strange one must beat them all.

**11.** (1 − 0.03)^m gives 78%, 54%, 14% and 0.04%.

**12.** 36 must be above 2.33 · √(2d), so d is about 120. The exact answer is 96. The distribution of D² is skewed, and its 1% limit lies higher than this formula says.

**13.** There are 72,000,000 values a day, so one in 7,200,000. Nobody can set such a threshold, and the values are not independent: a broken machine gives thousands of alarms, not one. Give every sensor a baseline, make one score per machine and hour, and join alarms into incidents. Then ten calls a day are one in 2,400, and that can be measured.

**14.** An alarm is worth it from a probability of 5%. The odds must rise from 1 : 999 to 5 : 95, which is 52.6 times.

**16.** Take tables of your own that were never public, with cases that somebody has confirmed. Give both detectors the same rows and count the hits among the first 100, over many weeks, in pairs. Let random numbers and the largest value per column run along. Then change the units, copy some rows, and add useless columns. A model that learned from artificial tables may depend on how those looked.

**17.** Keep series back that the loop has never seen, from other sources, and best recorded after it ended. Count how often it asked for a score, because every answer gives something away. Let a random search make the same number of changes. And change the scale and the noise of the series: a detector that knows the task does not care.

**18.** 4.1 in a million, and the median distance is 9.97. A row of zeros is the most probable point and still like no row that was ever seen. Watch for scores that are too low as well.

### Unsolved exercises

Exercise 15 has no sketch; practice 8 and the part on the law have what you need. Three more to try: give stream.py a list of holidays with the values of the year before, once you have two years of data; let an attacker who knows eight random rows change one column at a time until the score is low, and see how many changes it takes; and take a week of your own bank statement, decide which payment is the strangest, and write down which columns told you.

## Interview questions

Typical questions by level, with the points a strong answer makes.

### L2: junior

**How would you find outliers in one column?** Not with the mean and the standard deviation, because the outlier moves both. Among ten values, no z-score can even reach 3. I use the median and the median distance from it. And I ask first what the value should be compared with. A number of taxi passengers can be ordinary for the day and alarming for the hour.

**How does an isolation forest work?** It cuts a random column at a random place until every row is alone. A row far from the others is alone after a few cuts. The score compares the mean number of cuts with the usual one. It needs only 256 rows per tree, no distances and no scaling. It is weak if the fault sits in a single column, because among many columns it seldom cuts in the right one.

**Your detector has 99% accuracy. Is it good?** I cannot tell. If one row in 1,000 is strange, a program that never gives an alarm has 99.9%. I want to know how many alarms are right and how many cases are found. If it finds 90% with 1% false alarms, then only 8% of its alarms are right.

### L3: mid-level

**You have a table without labels. Which detector do you take?** A simple one: the distance to a few random rows, or an isolation forest. On 47 tables with known answers, they were as good as anything else, and which one wins depends on the table. Beside it I run the largest robust z-score over all columns, because distances overlook a fault in a single column. If the columns measure nearly the same, I take the Mahalanobis distance. Then I spend my time on the baseline and on getting labels.

**The team gets 500 alarms a day and ignores them. What do you do?** I do not start with the threshold. First I take out what is usual for the hour, the machine or the customer. Then I join alarms that belong together. In our example, 483 alarms became seven incidents. I add the reason to each, and a button for “right” and “wrong”. After a few weeks there are enough answers for a classifier.

**How much are ten labelled cases worth?** A lot. On 21 tables, a plain linear model with ten labelled anomalies had an average precision of 0.54, and the best detector 0.38. It was better on 15 of the 21 tables. All other rows simply count as normal. But the classifier finds only what resembles the known cases, so the detector stays.

**The detector says “strange”. The customer asks why.** I replace one value after the other by its usual value and see how far the score falls. The largest fall names the column. With a Mahalanobis distance I can say more: given the other columns, this value should have been about so much. If nobody can explain an alarm, nobody can act on it.

### L4: senior

**Your detector learned from last month. Yesterday an attack with thousands of equal connections went unnoticed. Why?** Because the attack was already in last month’s data. Then its rows have near neighbours and look normal. A nearest neighbour is blind as soon as k such rows are known. Small random samples hold out longer, up to about one row in m. At 10%, the best detector of our test found a third of the attack, and most found 3%. So I use small samples, and I count connections per minute against last week.

**You must promise that at most 10% of the alarms are false. How?** I set normal rows aside that the detector has not seen. The rank of a new score among theirs is a p-value, and that is valid for every detector. With the rule of Benjamini and Hochberg, the share of false alarms stays below 10% on average. It needs enough rows: at least m/(αk) for k alarms in a batch of m. If strange rows are very rare, the promise is kept by staying silent, and I say so in advance.

**Where do you put a threshold for one false alarm in 100,000 if you have 10,000 values?** Not at the mean plus some standard deviations. For anything but normal data, that gave hundreds of times too many alarms. The largest value seen gave about seven times too many. I fit a generalized Pareto distribution to the top 5% and compute the limit from it. It is a guess beyond the data, so I check it as soon as there are more values.

**Is a low density the same as strange?** Only if strange rows are spread evenly over the space, and that depends on the units. With another scale for one column, other rows become rare. In many columns, even the most probable row can be strange: a row of zeros is unlike anything that occurs. So the choice of the columns is the model.

### L5: staff and principal

**Design fraud detection for a bank.** I start with the costs of a check and of a missed fraud, because they set the threshold. Known patterns go to a classifier that is trained on confirmed cases, in order of time. New patterns go to one or two simple detectors with a small budget of their own. Both rank the payments, and the team gets as many as it can check, with a reason for each. Its answers become labels the next day. I watch the frauds that customers report first, and the share of alarms per group of customers. In the European Union, a low rate of fraud also allows the bank to ask for fewer codes, so I put a price on that. A blocked account always gets a person who can look at it.

**A vendor shows that its deep model beats all others on five public series. What do you ask?** How was it counted? With point adjustment, random numbers reach an F1 of 0.90 on a well-known series. Are the labels right? On that series they miss three public holidays and explain a clock change with a marathon. What do the median of last week and random numbers reach on the same data? Then I ask for a trial on our own series, on days that lie after the training, and count incidents found and false calls per week.

**One customer group gets far more alarms than others. The model never saw the group. What now?** That can happen without anybody’s intention. A detector flags what is rare, and a small group is rare. In our example, ten birds of another species carried all alarms among 161. I check whether the alarms of this group are confirmed as often as those of others. If not, the group gets its own baseline or its own threshold, and I report the shares every month. If the cause is a column that only stands for the group, it goes.

## Further reading

One recommendation per need, then everything else this chapter cites. Entries with a linked DOI were checked in PubMed.

| Source | Why read it | Level |
| --- | --- | --- |
| Chandola, Banerjee and Kumar, “Anomaly detection: a survey”, ACM Computing Surveys 41(3), article 15, 2009 | The classic overview: kinds of anomalies, fields, methods | L1 |
| Rousseeuw and Hubert, “Anomaly detection by robust statistics”, WIREs Data Mining and Knowledge Discovery 8(2):e1236, 2018 (arXiv:1707.09752) | Medians, robust ellipses and more, by their inventors | L2 |
| Aggarwal, *Outlier Analysis*, second edition, Springer, 2017 | All classical methods in one place | L2 |
| Liu, Ting and Zhou, “Isolation forest”, ICDM, 2008 | The idea of random cuts, short and clear | L2 |
| Han, Hu, Huang, Jiang and Zhao, “ADBench: anomaly detection benchmark”, NeurIPS, 2022 (arXiv:2206.09426) | What 30 methods can and cannot do on real tables | L3 |
| Wu and Keogh, “Current time series anomaly detection benchmarks are flawed and are creating the illusion of progress”, IEEE Transactions on Knowledge and Data Engineering, 2021 (arXiv:2009.13807) | How to look at a benchmark, with the story of the taxis | L3 |
| Bates, Candès, Lei, Romano and Sesia, “Testing for outliers with conformal p-values”, Annals of Statistics 51(1):149–178, 2023 (arXiv:2104.08279) | Promises about false alarms, with proofs | L4 |
| Le Lan and Dinh, “Perfect density models cannot guarantee anomaly detection”, Entropy 23(12):1690, 2021, [DOI](https://doi.org/10.3390/e23121690) | Why “rare” is not a property of the world | L4 |
| Schölkopf, Platt, Shawe-Taylor, Smola and Williamson, “Estimating the support of a high-dimensional distribution”, Neural Computation 13(7):1443–1471, 2001, [DOI](https://doi.org/10.1162/089976601750264965) | The one-class machine and the promise of ν | L4 |
| Ren et al., “Time-series anomaly detection service at Microsoft”, KDD, 2019 (arXiv:1906.03821) | A complete system, from the first value to the incident report | L5 |
| Liu and Paparrizos, “The elephant in the room: towards a reliable time-series anomaly detection benchmark”, NeurIPS, 2024 | A better collection, and how the methods do on it | L6 |
| Ding, Wen, Klüttermann and Akoglu, “From zero to hero: advancing zero-shot foundation models for tabular outlier detection”, arXiv:2602.03018, 2026 | A detector that is trained once for all tables | L6 |

Also cited:

- **Robust statistics.** Shiffler, “Maximum Z scores and outliers”, The American Statistician 42(1):79–80, 1988; Rousseeuw and Van Driessen, “A fast algorithm for the minimum covariance determinant estimator”, Technometrics 41(3):212–223, 1999.
- **Detectors.** Breunig, Kriegel, Ng and Sander, “LOF: identifying density-based local outliers”, SIGMOD, 2000; Sugiyama and Borgwardt, “Rapid distance-based outlier detection via sampling”, NIPS, 2013; Li, Zhao, Hu, Botta, Ionescu and Chen, “ECOD: unsupervised outlier detection using empirical cumulative distribution functions”, IEEE Transactions on Knowledge and Data Engineering, 2022 (arXiv:2201.00382).
- **Alarms and limits.** Balkema and de Haan, “Residual life time at great age”, Annals of Probability 2(5):792–804, 1974; Pickands, “Statistical inference using extreme order statistics”, Annals of Statistics 3(1):119–131, 1975; Hosking and Wallis, “Parameter and quantile estimation for the generalized Pareto distribution”, Technometrics 29(3):339–349, 1987; Benjamini and Hochberg, “Controlling the false discovery rate: a practical and powerful approach to multiple testing”, Journal of the Royal Statistical Society B 57(1):289–300, 1995; Siffer, Fouque, Termier and Largouët, “Anomaly detection in streams with extreme value theory”, KDD, 2017.
- **Comparisons.** Goldstein and Uchida, “A comparative evaluation of unsupervised anomaly detection algorithms for multivariate data”, PLoS ONE 11(4):e0152173, 2016, [DOI](https://doi.org/10.1371/journal.pone.0152173); Kim, Choi, Choi, Lee and Yoon, “Towards a rigorous evaluation of time-series anomaly detection”, AAAI, 2022 (arXiv:2109.05257); Ma, Zhao, Zhang and Akoglu, “The need for unsupervised outlier model selection”, SIGKDD Explorations 25(1), 2023; Bouman, Bukhsh and Heskes, “Unsupervised anomaly detection algorithms on real-world data: how many do we need?”, Journal of Machine Learning Research 25(105):1–34, 2024.
- **Frontier.** Damm, Laszkiewicz, Lederer and Fischer, “AnomalyDINO: boosting patch-based few-shot anomaly detection with DINOv2”, arXiv:2405.14529, 2024; Liu, Lee and Paparrizos on TSB-AutoAD, PVLDB 18(11):4364–4379, 2025; “One Dinomaly2 detect them all”, arXiv:2510.17611, 2025; Heckler-Kram et al. on MVTec AD 2, International Journal of Computer Vision, 2026; Marszałek, Kuśmierczyk and Śmieja on TACTIC, arXiv:2603.14171, 2026; Berghaus, “Have an LLM write your anomaly detector”, arXiv:2610.01223, 2026.
- **Law.** Delegated Regulation (EU) 2018/389, Articles 18 and 19 and annex; Regulation (EU) 2024/1689 (AI Act), annex III, point 5; Regulation (EU) 2016/679 (GDPR), Article 22.
- **Data and programs.** Numenta Anomaly Benchmark (github.com/numenta/NAB, MIT); ADBench (github.com/Minqi824/ADBench, BSD-2); Tavallaee, Bagheri, Lu and Ghorbani, “A detailed analysis of the KDD CUP 99 data set”, IEEE CISDA, 2009, for NSL-KDD; Weisberg, *Applied Linear Regression*, second edition, Wiley, 1985, and Rousseeuw and Leroy, *Robust Regression and Outlier Detection*, Wiley, 1987, for the animals; Horst, Hill and Gorman, palmerpenguins, 2020; scikit-learn 1.10.0, PyOD 3.6.10, XGBoost 3.5.0, NumPy 2.5.5 and SciPy 1.18.1.

---

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.14 Recommender systems](../14-recommender-systems/README.md) · [12.16 Causal inference →](../16-causal-inference/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
