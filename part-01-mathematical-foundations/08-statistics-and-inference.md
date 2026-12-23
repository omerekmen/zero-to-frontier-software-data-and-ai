# 1.8 Statistics and inference

[Contents](../README.md) · [Part I](README.md) · [← 1.7 Probability](07-probability.md) · [1.9 Optimization →](09-optimization.md) · [Code](code/)

Probability, in chapter [1.7](07-probability.md), reasons forwards: given a distribution, what data should we expect? Statistics reasons backwards: given the data, what can we say about the distribution that produced it? Every trained model is a statistical estimate, and every reported accuracy is a measurement with an error bar, whether or not anyone computed it. This chapter covers estimation, maximum likelihood, confidence intervals, hypothesis tests, resampling and Bayesian inference. Each one is checked by simulation, and each is connected to the decisions ML engineers make: which loss to use, whether model B really beats model A, and how many users an experiment needs.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | Big idea | Tell a sample from a population, summarize data robustly, and recognize when a sample cannot answer the question |
| L2 | + Estimators, intervals and tests | Judge estimators by bias, variance and mean squared error; derive maximum-likelihood estimates and the losses they imply; compute and correctly interpret confidence intervals and p-values |
| L3 | + Resampling, Bayesian inference, Python | Use the bootstrap and permutation tests, control false discoveries across many tests, compare models properly, and carry out a Bayesian analysis with conjugate priors |
| L4 | + Theory, Rust | Use Fisher information, the Cramér–Rao bound and the asymptotic normality of the MLE; work with exponential families; see MLE as KL minimization; sample posteriors with MCMC |
| L5 | + Architecture | Design and analyse A/B tests at scale (power, peeking, variance reduction) and evaluate models without fooling yourself |

Prerequisites: chapter [1.7](07-probability.md) through L2 for this chapter's L1 and L2 layers; the rest of chapter [1.7](07-probability.md) for L3 and beyond; chapter [1.5](05-matrix-calculus.md) for the Fisher information in L4.

## [L1] The big idea: from a sample to a population

The *population* is everything we care about: all users of a product, all emails that will ever arrive, all images a model will see in deployment. We almost never observe it. We observe a *sample*, and compute *statistics* from it, such as an average or a fraction, as *estimates* of the population's unknown *parameters*. Two questions follow for every estimate. How far from the truth is it likely to be? And was the sample collected in a way that lets it speak for the population at all?

The second question comes first, because no formula repairs a bad sample. A model trained on photos from one hospital's scanner, a survey answered only by people who like surveys, an evaluation set drawn from data that leaked into training: each sample is biased in a way that more data of the same kind will never fix. In ML the rule is that the test set must be drawn the way deployment data will arrive.

### Describing a sample

The *mean* is the balance point of the data and the *median* the middle value. The *standard deviation* measures typical spread, and *quantiles* say where given fractions of the data fall. For symmetric data the mean and median agree. For skewed data they do not, and the median is far more *robust*. In the Python layer, 10,000 simulated incomes from a lognormal distribution have mean 49,351 and median 36,160. Multiply a single value by 100 and the mean jumps to 57,193, while the median does not move.

This is why latency is reported as percentiles (p50, p95, p99) rather than as a mean. A few slow requests dominate the mean, and it is precisely the slow requests that users notice. It is also why robust losses exist: the absolute error, unlike the squared error, does not let a handful of outliers dictate the fit.

## [L2] Estimators and maximum likelihood

### Bias, variance and mean squared error

An *estimator* is a rule that turns data into a guess θ̂ of a parameter θ. Because the data are random, so is θ̂, and it is judged by its distribution over repeated samples:

```math
\mathop{\mathrm{bias}}(\hat\theta) = \mathbb{E}[\hat\theta] - \theta, \qquad \mathop{\mathrm{MSE}}(\hat\theta) = \mathbb{E}\big[(\hat\theta - \theta)^2\big] = \mathop{\mathrm{bias}}^2 + \mathop{\mathrm{Var}}(\hat\theta)
```

The standard deviation of θ̂ is its *standard error*. An estimator is *consistent* if it converges to θ as the sample grows.

The classic example is the variance. Dividing the sum of squared deviations by n gives a biased estimator, because deviations are measured from the sample mean, which is always closer to the data than the true mean. Dividing by n − 1 (Bessel's correction) removes the bias. The Python layer repeats the estimate 200,000 times on samples of n = 5 standard normal values. Dividing by n averages 0.7994 (exact 0.8) and dividing by n − 1 averages 0.9993. But the *biased* estimator has the smaller mean squared error, 0.3605 against 0.5005 (exactly 9/25 and 1/2). Accepting a little bias for a large reduction in variance is often the better deal. That trade is exactly what regularization makes in ML: ridge regression shrinks coefficients towards zero, biasing them, because the reduction in variance more than pays for it.

### Maximum likelihood

For data x₁, …, xₙ assumed independent with density p(x; θ), the *likelihood* L(θ) = ∏ p(xᵢ; θ) measures how well each θ explains the data. The *maximum-likelihood estimate* (MLE) maximizes it, in practice through the log-likelihood ℓ(θ) = Σ log p(xᵢ; θ), which turns the product into a sum (chapter [1.7](07-probability.md), L5).

- **Coin flips.** With 7 heads in 10 flips, ℓ(p) = 7 log p + 3 log(1 − p), maximized at p̂ = 0.7. The likelihood also measures uncertainty. The values of p whose log-likelihood is within 1.92 of the maximum form a 95% likelihood-ratio interval (L4): \[0.40, 0.91\]. Ten flips say very little.
- **Gaussian.** The MLEs are the sample mean and the variance with divisor n. A numerical optimizer applied to 500 draws returns 3.0666 and 1.9461, matching the closed forms to every printed digit.
- **Laplace.** For the density ∝ e^(−|x − m|), the MLE of m minimizes the sum of absolute deviations: it is the sample median, 1.0495 on 501 draws.

### Losses are likelihoods

Maximizing a likelihood is minimizing a negative log-likelihood, and that is where the standard ML losses come from. Choosing a loss is choosing a noise model, whether or not one says so.

| Assumed distribution of the target | Negative log-likelihood | Loss in ML | Prediction it targets |
| --- | --- | --- | --- |
| Gaussian with fixed variance | (y − ŷ)²/(2σ²) + const | Mean squared error | Conditional mean |
| Laplace | \|y − ŷ\|/b + const | Mean absolute error | Conditional median |
| Bernoulli(p) | −y log p − (1 − y) log(1 − p) | Binary cross-entropy | P(y = 1 \| x) |
| Categorical(**p**) | −log p\_y | Cross-entropy | P(y \| x) |
| Poisson(λ) | λ − y log λ + const | Poisson loss | Conditional mean count |

The consequences are concrete. A model trained with squared error is pulled by outliers, because the Gaussian assumes they essentially never happen. A model of counts or prices that are always positive and right-skewed is often better fitted on a log scale or with a Poisson or Gamma likelihood. And reporting a regression model's squared error while users care about typical error, which is closer to the median, measures the wrong thing.

## [L2] Confidence intervals and hypothesis tests

### Confidence intervals

A 95% *confidence interval* is a procedure, a recipe that turns a sample into an interval, with one guarantee: over repeated samples, the intervals it produces contain the true parameter 95% of the time. For a mean, the standard recipe is the *t-interval*

```math
\bar x \pm t_{0.975,\,n-1}\,\frac{s}{\sqrt n}
```

where s is the sample standard deviation and the t quantile (2.09 for n = 20) is slightly larger than 1.96 to account for estimating s. For a proportion, p̂ ± 1.96√(p̂(1 − p̂)/n) works when np̂ and n(1 − p̂) are both comfortably above 10; otherwise the Wilson interval is better. The guarantee is easiest to see by repeating an experiment:

![95 of 100 confidence intervals contain the true mean. ch1_8_statistics.py, section 4 · ch1_8_intervals.csv](images/08-1-95-of-100-confidence-intervals-contain.png)

*ch1\_8\_statistics.py, section 4 · ch1\_8\_intervals.csv*

The guarantee is about the procedure, not about any single interval. Once computed, a particular interval either contains the true value or does not. The statement “there is a 95% probability that the parameter lies in \[4.1, 5.9\]” is a Bayesian statement, and it needs a prior (L3). The coverage also depends on the assumptions. Over 20,000 repetitions, the 95% t-interval covers 94.9% of the time for normal data with n = 20. For strongly skewed exponential data it covers only 91.9% with n = 20, and 94.7% with n = 200, as the central limit theorem kicks in.

### Hypothesis tests

A test asks whether the data are compatible with a *null hypothesis* H₀, typically “no effect”. It computes a test statistic and its *p-value*: the probability, if H₀ were true, of a statistic at least as extreme as the one observed. H₀ is rejected at level α, conventionally 0.05, when p < α. Two errors are possible:

|  | H₀ true | H₀ false |
| --- | --- | --- |
| Reject H₀ | Type I error (false positive), probability α | Correct; probability 1 − β is the *power* |
| Do not reject | Correct | Type II error (false negative), probability β |

Tests and intervals are two views of the same thing: a two-sided test at level 5% rejects “the effect is 0” exactly when the 95% interval for the effect excludes 0.

**An A/B test.** A new checkout page is shown to 5,000 users and the old one to another 5,000. The simulation sets the true conversion rates at 10% and 11%, and the observed rates come out at 9.62% and 11.06%. The two-proportion z-test gives z = 2.37 and p = 0.018, so H₀ is rejected. Three caveats show how much a p-value leaves out.

- **Power.** With 5,000 users per arm, this experiment had only a 37% chance of detecting the real one-point lift (formula 0.371, simulation 0.367). It came out significant, but most identical experiments would not have. Reaching 80% power takes 14,751 users per arm (L5).
- **Exaggeration.** Conditional on significance, an underpowered experiment overestimates the effect. Here the observed lift is 1.44 points against a true 1.0, because only the lucky draws clear the bar. This *winner's curse* is why surprising results from small studies so often shrink when repeated.
- **What a p-value is not.** It is not the probability that H₀ is true, and it is not the size of the effect. With millions of users, a 0.01-point lift is “highly significant” and commercially irrelevant. Always report the estimated effect with its interval.

## [L3] Resampling, many tests and comparing models

### The bootstrap

The sampling distribution of a statistic, which describes how it would vary over repeated samples, is what every interval and test needs. But formulas exist only for simple statistics. The *bootstrap* (Efron, 1979) approximates it by treating the sample as a stand-in for the population. Draw B resamples of the same size *with replacement*, recompute the statistic on each, and use the spread of the B values. The simplest interval takes their 2.5% and 97.5% quantiles (the *percentile interval*).

For the median of 200 lognormal values, the Python layer gets an estimate of 38,137 with a 95% bootstrap interval \[33,267, 47,785\]; the true median is 36,316. Repeating the whole procedure on 500 fresh samples, the interval contained the true median 95.6% of the time. The bootstrap gives intervals for any metric with no formula: F1, AUC, BLEU, a calibration error, a difference between two models. It has limits. Resampling individual points assumes they are independent, so time series and grouped data (several images per patient) need block or cluster bootstraps. It is unreliable for extreme quantiles and for very small samples.

### Permutation tests

If the null hypothesis says two groups come from the same distribution, then the group labels are arbitrary. Shuffle them many times, recompute the difference each time, and the p-value is the fraction of shuffles at least as extreme as the real data. This needs no normality assumption. With two groups of 12 skewed values and a true shift of 0.8, the observed difference was 0.445, and 20,000 shuffles gave p = 0.265, close to Welch's t-test (p = 0.259). Both tests agree, and both miss a real effect: 12 observations per group give little power, whichever test is used.

### Many tests at once

Run enough tests and some will be “significant” by chance. The Python layer simulates 900 hypotheses with no effect and 100 with a real effect, all tested at 0.05:

| Procedure | Discoveries | False discoveries | False discovery proportion | Real effects found |
| --- | --- | --- | --- | --- |
| No correction | 126 | 43 | 0.341 | 83 of 100 |
| Bonferroni (p < 0.05/1000) | 18 | 0 | 0 | 18 of 100 |
| Benjamini–Hochberg (FDR 5%) | 57 | 2 | 0.035 | 55 of 100 |

Bonferroni controls the probability of *any* false positive (the family-wise error rate), which is very conservative when there are many tests. Benjamini–Hochberg controls the expected *fraction* of false discoveries among the discoveries. Sort the p-values, find the largest k with p₍ₖ₎ ≤ 0.05 k/m, and reject the k smallest. It found three times as many real effects while keeping false discoveries at 3.5%.

ML research and practice run many implicit tests: dozens of hyperparameter settings, several metrics, many random seeds, repeated looks at a public benchmark. Choosing the best of these on the same data that reports the result is the same problem. That is why a test set must be touched once, why results should be confirmed on fresh data, and why benchmarks used by a whole community overfit over time.

### Comparing two models on one test set

Two models evaluated on the same examples should be compared with a *paired* test, because per-example difficulty cancels. *McNemar's test* looks only at the discordant examples, b where A is right and B wrong and c the reverse, with statistic (|b − c| − 1)²/(b + c), approximately χ² with one degree of freedom. A *paired bootstrap* resamples examples and recomputes the accuracy difference. Both are far more sensitive than comparing two accuracies as if they came from different test sets. Training randomness is a second source of variation. Initialization, data order and dropout can move accuracy by several tenths of a point, so claims need several seeds per model, ideally paired by seed.

## [L3] Bayesian inference

The Bayesian approach treats the unknown parameter itself as a random variable. Before seeing data, a *prior* p(θ) expresses what is plausible. After seeing data D, Bayes' rule (chapter [1.7](07-probability.md)) gives the *posterior*:

```math
p(\theta \mid D) = \frac{p(D \mid \theta)\, p(\theta)}{p(D)} \;\propto\; \text{likelihood} \times \text{prior}
```

The normalizing constant p(D) = ∫ p(D | θ) p(θ) dθ is the *evidence*, also called the marginal likelihood. The posterior answers the questions people actually ask: how probable is it that θ > 0.5, what is a range that contains θ with 95% probability (a *credible interval*), and what should we predict next.

### A conjugate example

For a probability θ with a Beta(a, b) prior and k successes in n trials, the posterior is again a Beta distribution, Beta(a + k, b + n − k). A prior with this property is called *conjugate*. The prior acts like pseudo-data, roughly a − 1 earlier successes and b − 1 earlier failures. Starting from a mild Beta(2, 2) and observing 7 heads in 10 flips:

![Ten flips move a mild prior to a posterior centred near 0.64. ch1_8_statistics.py, section 9 · ch1_8_bayes.csv, every second grid point](images/08-2-ten-flips-move-a-mild-prior.png)

*ch1\_8\_statistics.py, section 9 · ch1\_8\_bayes.csv, every second grid point*

The posterior Beta(9, 5) has mean 0.643, mode 0.667 and a 95% credible interval \[0.386, 0.861\]. Compare the MLE of 0.7 and the likelihood-ratio interval \[0.40, 0.91\]. The prior pulls the estimate towards 0.5, a little, which is *shrinkage*: with only ten flips, the data alone overstate how lopsided the coin is likely to be. The probability that the next flip lands heads, the *posterior predictive*, is the posterior mean, 0.643. With Beta(1, 1), a uniform prior, the posterior mean becomes (k + 1)/(n + 2). That is Laplace's rule of succession, and its multi-class version is the add-one smoothing used in naive Bayes and n-gram language models so that an unseen word never gets probability zero.

### Priors are regularizers

The *maximum a posteriori* (MAP) estimate maximizes the posterior, that is, the log-likelihood plus the log-prior. With Gaussian noise of variance σ² and a Gaussian prior N(0, τ²I) on the weights of a linear model, the negative log-posterior is

```math
\frac{1}{2\sigma^2}\|\mathbf{y} - X\mathbf{w}\|^2 + \frac{1}{2\tau^2}\|\mathbf{w}\|^2 \quad\Longrightarrow\quad \hat{\mathbf{w}}_{\text{MAP}} = \big(X^\top X + \tfrac{\sigma^2}{\tau^2} I\big)^{-1} X^\top \mathbf{y}
```

This is ridge regression with λ = σ²/τ². A numerical maximization of the posterior in the Python layer matches the ridge formula to 1.4 × 10⁻⁷. A Laplace prior gives the lasso, and weight decay in neural networks is a Gaussian prior on the weights. A strong prior (small τ) means strong regularization.

### A Bayesian A/B test

For the A/B data of the L2 layer, uniform priors on both conversion rates give Beta posteriors. Sampling 200,000 pairs from them gives P(rate B > rate A | data) = 0.991 and an expected lift of 1.44 points. This answers the business question directly, which a p-value does not. It is not a free lunch, though. The answer depends on the prior when data are scarce, and stopping the experiment as soon as the probability looks good still inflates errors (L5).

For models beyond the conjugate cases, the posterior has no closed form and is approximated: by Markov chain Monte Carlo (L4), by variational inference, which turns inference into optimization, or by Laplace approximations around the MAP.

## [L3] Python: every result, checked

The script covers the whole chapter in thirteen numbered sections, from describing a sample to Markov chain Monte Carlo. It uses NumPy for simulation and SciPy for distributions and optimization. The seed is fixed, so the output below is exactly what you will see. It runs in about four seconds and writes the data for the three charts.

```python
"""Chapter 1.8 Statistics and inference: estimators, intervals, tests, bootstrap and Bayes, all checked.

Run:  python3 ch1_8_statistics.py
Tested with Python 3.15.2, NumPy 2.5.5 and SciPy 1.18.1.
"""
import math

import numpy as np
from scipy import optimize, stats

rng = np.random.default_rng(8)

# --- 1. Describing a sample: mean vs median under skew ----------------------------------
incomes = rng.lognormal(mean=10.5, sigma=0.8, size=10_000)
q = np.quantile(incomes, [0.1, 0.25, 0.5, 0.75, 0.9])
print("1. 10,000 lognormal 'incomes'")
print(f"   mean {incomes.mean():,.0f}, median {np.median(incomes):,.0f}, standard deviation {incomes.std(ddof=1):,.0f}")
print(f"   deciles 10/25/50/75/90%: {', '.join(f'{v:,.0f}' for v in q)}")
top = incomes.copy()
top[np.argmax(top)] *= 100                              # one extreme value
print(f"   one value multiplied by 100: mean {top.mean():,.0f}, median {np.median(top):,.0f}")

# --- 2. Bias, variance and MSE of two variance estimators ------------------------------
n, reps = 5, 200_000
samples = rng.normal(0.0, 1.0, size=(reps, n))
v_mle = samples.var(axis=1, ddof=0)                     # divide by n
v_unb = samples.var(axis=1, ddof=1)                     # divide by n - 1
print(f"\n2. Estimating sigma^2 = 1 from n = {n} normal draws, {reps:,} repetitions")
for name, v, b_exact, mse_exact in [("divide by n", v_mle, -1 / n, (2 * n - 1) / n**2),
                                    ("divide by n - 1", v_unb, 0.0, 2 / (n - 1))]:
    print(f"   {name:<16} mean {v.mean():.4f} (bias {v.mean() - 1:+.4f}, exact {b_exact:+.4f}), "
          f"MSE {np.mean((v - 1) ** 2):.4f} (exact {mse_exact:.4f})")

# --- 3. Maximum likelihood ----------------------------------------------------------------
heads, flips = 7, 10
grid = np.linspace(0.01, 0.99, 99)
loglik = heads * np.log(grid) + (flips - heads) * np.log(1 - grid)
print(f"\n3. Maximum likelihood, {heads} heads in {flips} flips: argmax over a grid {grid[np.argmax(loglik)]:.2f} "
      f"(closed form {heads / flips:.2f})")
cutoff = loglik.max() - stats.chi2.ppf(0.95, 1) / 2     # likelihood-ratio interval
inside = grid[loglik >= cutoff]
print(f"   95% likelihood-ratio interval [{inside.min():.2f}, {inside.max():.2f}]")
x = rng.normal(3.0, 2.0, size=500)
nll = lambda th: -np.sum(stats.norm.logpdf(x, th[0], math.exp(th[1])))  # noqa: E731
res = optimize.minimize(nll, x0=[0.0, 0.0])
print(f"   Gaussian, 500 draws: numerical MLE mu {res.x[0]:.4f}, sigma {math.exp(res.x[1]):.4f}; "
      f"closed form mean {x.mean():.4f}, sqrt(mean squared deviation) {x.std(ddof=0):.4f}")
lap = rng.laplace(1.0, 1.0, size=501)
res_l = optimize.minimize_scalar(lambda m: np.sum(np.abs(lap - m)), bounds=(-5, 5), method="bounded")
print(f"   Laplace, 501 draws: MLE of the location {res_l.x:.4f} = sample median {np.median(lap):.4f}")

# --- 4. Confidence intervals: what 95% coverage means ------------------------------------
def t_interval(s):
    m, se = s.mean(axis=-1), s.std(axis=-1, ddof=1) / math.sqrt(s.shape[-1])
    h = stats.t.ppf(0.975, s.shape[-1] - 1) * se
    return m - h, m + h


print("\n4. Coverage of the 95% t-interval for the mean, 20,000 repetitions")
for label, draw, mu in [("normal data, n = 20", lambda r: rng.normal(5, 2, (r, 20)), 5.0),
                        ("exponential data, n = 20", lambda r: rng.exponential(1, (r, 20)), 1.0),
                        ("exponential data, n = 200", lambda r: rng.exponential(1, (r, 200)), 1.0)]:
    lo, hi = t_interval(draw(20_000))
    print(f"   {label:<26} coverage {np.mean((lo <= mu) & (mu <= hi)):.4f}")
lo, hi = t_interval(rng.normal(5, 2, (100, 20)))
covers = (lo <= 5) & (5 <= hi)
print(f"   100 intervals for the chart: {covers.sum()} cover the true mean 5; misses at "
      f"{', '.join(str(i) for i in np.flatnonzero(~covers))}")
with open("ch1_8_intervals.csv", "w") as fh:
    fh.write("i,lo,hi,covers\n")
    fh.writelines(f"{i},{a:.3f},{b:.3f},{int(c)}\n" for i, (a, b, c) in enumerate(zip(lo, hi, covers)))

# --- 5. An A/B test: z-test, power and sample size --------------------------------------
pA, pB, nA = 0.10, 0.11, 5_000
convA, convB = rng.binomial(nA, pA), rng.binomial(nA, pB)


def two_prop_z(xa, xb, na, nb):
    pa, pb, pool = xa / na, xb / nb, (xa + xb) / (na + nb)
    z = (pb - pa) / math.sqrt(pool * (1 - pool) * (1 / na + 1 / nb))
    return z, 2 * stats.norm.sf(abs(z))


z, pval = two_prop_z(convA, convB, nA, nA)
print(f"\n5. A/B test, true rates 10% vs 11%, {nA:,} users per arm: observed {convA / nA:.4f} vs {convB / nA:.4f}, "
      f"z = {z:.3f}, p = {pval:.4f}")


def power_formula(n_arm, p1=pA, p2=pB, alpha=0.05):
    pbar = (p1 + p2) / 2
    za = stats.norm.ppf(1 - alpha / 2)
    se0 = math.sqrt(2 * pbar * (1 - pbar) / n_arm)
    se1 = math.sqrt((p1 * (1 - p1) + p2 * (1 - p2)) / n_arm)
    return stats.norm.sf((za * se0 - (p2 - p1)) / se1)


def n_for_power(power=0.8, p1=pA, p2=pB, alpha=0.05):
    pbar = (p1 + p2) / 2
    za, zb = stats.norm.ppf(1 - alpha / 2), stats.norm.ppf(power)
    return math.ceil((za * math.sqrt(2 * pbar * (1 - pbar)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
                     / (p2 - p1) ** 2)


print("   users per arm   power (formula)   power (5,000 simulated experiments)")
for n_arm in [2_000, 5_000, 10_000, 15_000, 20_000, 30_000, 40_000]:
    xa, xb = rng.binomial(n_arm, pA, 5_000), rng.binomial(n_arm, pB, 5_000)
    pa, pb, pool = xa / n_arm, xb / n_arm, (xa + xb) / (2 * n_arm)
    zs = (pb - pa) / np.sqrt(pool * (1 - pool) * 2 / n_arm)
    sim = np.mean(2 * stats.norm.sf(np.abs(zs)) < 0.05)
    print(f"   {n_arm:13,d}   {power_formula(n_arm):15.3f}   {sim:.3f}")
print(f"   users per arm for 80% power: {n_for_power():,}")
with open("ch1_8_power.csv", "w") as fh:                  # the formula curve for the chapter's chart
    fh.write("n,power\n")
    fh.writelines(f"{n_arm},{power_formula(n_arm):.4f}\n" for n_arm in range(1_000, 40_001, 1_000))

# --- 6. Multiple comparisons: Bonferroni and Benjamini-Hochberg --------------------------
m_null, m_alt = 900, 100
z_null = rng.normal(0, 1, m_null)
z_alt = rng.normal(3, 1, m_alt)                         # real effects
pv = 2 * stats.norm.sf(np.abs(np.concatenate([z_null, z_alt])))
is_alt = np.r_[np.zeros(m_null, bool), np.ones(m_alt, bool)]
order = np.argsort(pv)
m = len(pv)
passed = pv[order] <= 0.05 * np.arange(1, m + 1) / m
k = np.max(np.flatnonzero(passed)) + 1 if passed.any() else 0
bh = np.zeros(m, bool)
bh[order[:k]] = True
print(f"\n6. {m_null} true nulls and {m_alt} real effects, level 0.05")
for name, rej in [("no correction", pv < 0.05), ("Bonferroni", pv < 0.05 / m), ("Benjamini-Hochberg", bh)]:
    fd = np.sum(rej & ~is_alt)
    print(f"   {name:<19} {rej.sum():4d} discoveries, {fd:3d} false, "
          f"false discovery proportion {fd / max(rej.sum(), 1):.3f}, real effects found {np.sum(rej & is_alt)}")

# --- 7. Permutation test vs t-test on small samples ---------------------------------------
a = rng.exponential(1.0, 12)
b = rng.exponential(1.0, 12) + 0.8
obs = b.mean() - a.mean()
pooled = np.concatenate([a, b])
perm = np.array([np.diff([p[:12].mean(), p[12:].mean()])[0]
                 for p in (rng.permutation(pooled) for _ in range(20_000))])
p_perm = np.mean(np.abs(perm) >= abs(obs))
print(f"\n7. Two groups of 12 skewed values, true shift 0.8: observed difference {obs:.3f}")
print(f"   permutation test p = {p_perm:.4f}; Welch t-test p = {stats.ttest_ind(b, a, equal_var=False).pvalue:.4f}")

# --- 8. The bootstrap: an interval for a median ------------------------------------------
sample = rng.lognormal(10.5, 0.8, 200)
boot = np.median(rng.choice(sample, size=(10_000, sample.size), replace=True), axis=1)
lo_b, hi_b = np.quantile(boot, [0.025, 0.975])
true_median = math.exp(10.5)
print(f"\n8. Bootstrap, median of 200 lognormal values: estimate {np.median(sample):,.0f}, "
      f"95% percentile interval [{lo_b:,.0f}, {hi_b:,.0f}], true median {true_median:,.0f}")
hits = 0
for _ in range(500):
    s = rng.lognormal(10.5, 0.8, 200)
    bm = np.median(rng.choice(s, size=(1_000, 200), replace=True), axis=1)
    lo_r, hi_r = np.quantile(bm, [0.025, 0.975])
    hits += lo_r <= true_median <= hi_r
print(f"   coverage of the bootstrap interval over 500 repetitions: {hits / 500:.3f}")

# --- 9. Bayesian inference: Beta prior, binomial data -------------------------------------
a0, b0 = 2, 2
post = stats.beta(a0 + heads, b0 + flips - heads)
print(f"\n9. Bayes: prior Beta({a0}, {b0}), data {heads}/{flips} -> posterior Beta({a0 + heads}, {b0 + flips - heads})")
print(f"   posterior mean {post.mean():.4f}, mode {(a0 + heads - 1) / (a0 + b0 + flips - 2):.4f}, "
      f"95% credible interval [{post.ppf(0.025):.4f}, {post.ppf(0.975):.4f}]")
print(f"   posterior predictive P(next flip is heads) = {post.mean():.4f}")
with open("ch1_8_bayes.csv", "w") as fh:
    fh.write("theta,prior,likelihood,posterior\n")
    th = np.linspace(0, 1, 101)
    like = stats.beta(heads + 1, flips - heads + 1).pdf(th)        # likelihood scaled to integrate to 1
    fh.writelines(f"{t:.2f},{p:.4f},{lk:.4f},{q:.4f}\n"
                  for t, p, lk, q in zip(th, stats.beta(a0, b0).pdf(th), like, post.pdf(th)))

# --- 10. Bayesian A/B test: probability that B beats A -----------------------------------
draws_A = rng.beta(1 + convA, 1 + nA - convA, 200_000)
draws_B = rng.beta(1 + convB, 1 + nA - convB, 200_000)
print(f"\n10. Same A/B data, uniform priors: P(rate B > rate A | data) = {np.mean(draws_B > draws_A):.4f}; "
      f"expected lift {np.mean(draws_B - draws_A):.4f}")

# --- 11. Fisher information and the Cramer-Rao bound -------------------------------------
p_true, n_obs = 0.3, 50
mles = rng.binomial(n_obs, p_true, 200_000) / n_obs
print(f"\n11. Bernoulli({p_true}), n = {n_obs}: variance of the MLE {mles.var():.6f}, "
      f"Cramer-Rao bound p(1 - p)/n = {p_true * (1 - p_true) / n_obs:.6f}")
lam, n_obs = 2.0, 100
rate_mles = 1 / rng.exponential(1 / lam, (100_000, n_obs)).mean(axis=1)
zs = (rate_mles - lam) / (lam / math.sqrt(n_obs))
print(f"    Exponential rate {lam}, n = {n_obs}: MLE mean {rate_mles.mean():.4f}, "
      f"sd {rate_mles.std():.4f} vs asymptotic lambda/sqrt(n) = {lam / math.sqrt(n_obs):.4f}, "
      f"skewness of the standardized MLE {stats.skew(zs):.3f}")

# --- 12. MAP with a Gaussian prior is ridge regression -----------------------------------
Xd = rng.normal(size=(40, 5))
w_true = np.array([1.0, -2.0, 0.5, 0.0, 3.0])
y = Xd @ w_true + rng.normal(0, 1.0, 40)
sigma2, tau2 = 1.0, 0.5
lam_ridge = sigma2 / tau2
w_ridge = np.linalg.solve(Xd.T @ Xd + lam_ridge * np.eye(5), Xd.T @ y)
neg_log_post = lambda w: np.sum((y - Xd @ w) ** 2) / (2 * sigma2) + np.sum(w**2) / (2 * tau2)  # noqa: E731
w_map = optimize.minimize(neg_log_post, np.zeros(5)).x
print(f"\n12. MAP with prior N(0, {tau2} I) and noise variance {sigma2} vs ridge with lambda = {lam_ridge}: "
      f"max difference {np.abs(w_map - w_ridge).max():.1e}")

# --- 13. Markov chain Monte Carlo: Metropolis-Hastings on an unnormalized posterior ------
def log_unnorm(t):
    return (a0 + heads - 1) * math.log(t) + (b0 + flips - heads - 1) * math.log(1 - t) if 0 < t < 1 else -math.inf


chain, t, accepted = [], 0.5, 0
for _ in range(60_000):
    prop = t + rng.normal(0, 0.15)
    if math.log(rng.random()) < log_unnorm(prop) - log_unnorm(t):
        t, accepted = prop, accepted + 1
    chain.append(t)
chain = np.array(chain[10_000:])                        # drop burn-in
print(f"\n13. Metropolis-Hastings on Beta(9, 5) known only up to a constant: acceptance {accepted / 60_000:.3f}")
print(f"    chain mean {chain.mean():.4f}, sd {chain.std():.4f}; exact {post.mean():.4f}, {post.std():.4f}")
```

Output:

```text
1. 10,000 lognormal 'incomes'
   mean 49,351, median 36,160, standard deviation 46,399
   deciles 10/25/50/75/90%: 13,226, 21,100, 36,160, 61,239, 99,534
   one value multiplied by 100: mean 57,193, median 36,160

2. Estimating sigma^2 = 1 from n = 5 normal draws, 200,000 repetitions
   divide by n      mean 0.7994 (bias -0.2006, exact -0.2000), MSE 0.3605 (exact 0.3600)
   divide by n - 1  mean 0.9993 (bias -0.0007, exact +0.0000), MSE 0.5005 (exact 0.5000)

3. Maximum likelihood, 7 heads in 10 flips: argmax over a grid 0.70 (closed form 0.70)
   95% likelihood-ratio interval [0.40, 0.91]
   Gaussian, 500 draws: numerical MLE mu 3.0666, sigma 1.9461; closed form mean 3.0666, sqrt(mean squared deviation) 1.9461
   Laplace, 501 draws: MLE of the location 1.0495 = sample median 1.0495

4. Coverage of the 95% t-interval for the mean, 20,000 repetitions
   normal data, n = 20        coverage 0.9487
   exponential data, n = 20   coverage 0.9194
   exponential data, n = 200  coverage 0.9466
   100 intervals for the chart: 95 cover the true mean 5; misses at 0, 22, 24, 27, 61

5. A/B test, true rates 10% vs 11%, 5,000 users per arm: observed 0.0962 vs 0.1106, z = 2.365, p = 0.0180
   users per arm   power (formula)   power (5,000 simulated experiments)
           2,000             0.177   0.178
           5,000             0.371   0.367
          10,000             0.636   0.647
          15,000             0.807   0.805
          20,000             0.904   0.897
          30,000             0.979   0.979
          40,000             0.996   0.998
   users per arm for 80% power: 14,751

6. 900 true nulls and 100 real effects, level 0.05
   no correction        126 discoveries,  43 false, false discovery proportion 0.341, real effects found 83
   Bonferroni            18 discoveries,   0 false, false discovery proportion 0.000, real effects found 18
   Benjamini-Hochberg    57 discoveries,   2 false, false discovery proportion 0.035, real effects found 55

7. Two groups of 12 skewed values, true shift 0.8: observed difference 0.445
   permutation test p = 0.2650; Welch t-test p = 0.2587

8. Bootstrap, median of 200 lognormal values: estimate 38,137, 95% percentile interval [33,267, 47,785], true median 36,316
   coverage of the bootstrap interval over 500 repetitions: 0.956

9. Bayes: prior Beta(2, 2), data 7/10 -> posterior Beta(9, 5)
   posterior mean 0.6429, mode 0.6667, 95% credible interval [0.3857, 0.8614]
   posterior predictive P(next flip is heads) = 0.6429

10. Same A/B data, uniform priors: P(rate B > rate A | data) = 0.9909; expected lift 0.0144

11. Bernoulli(0.3), n = 50: variance of the MLE 0.004216, Cramer-Rao bound p(1 - p)/n = 0.004200
    Exponential rate 2.0, n = 100: MLE mean 2.0201, sd 0.2029 vs asymptotic lambda/sqrt(n) = 0.2000, skewness of the standardized MLE 0.393

12. MAP with prior N(0, 0.5 I) and noise variance 1.0 vs ridge with lambda = 2.0: max difference 1.4e-07

13. Metropolis-Hastings on Beta(9, 5) known only up to a constant: acceptance 0.666
    chain mean 0.6411, sd 0.1236; exact 0.6429, 0.1237
```

**Reading it.** The simulations reproduce every exact value to within sampling error: the bias of −0.2 and the MSEs of 0.36 and 0.5 in section 2, the power curve in section 5 (formula and 5,000 simulated experiments agree to within 0.011), and the Cramér–Rao bound in section 11. The sections that are not about agreement are about judgement. In section 4, the t-interval's coverage drops to 91.9% on skewed data with n = 20. In section 6, no correction makes a third of all discoveries false. In section 7, a real effect goes undetected with 12 observations per group. Section 13 previews the L4 layer: a Markov chain that knows the posterior only up to a constant reproduces its mean and standard deviation to within 0.002.

## [L4] Theory: information, asymptotics, exponential families and MCMC

### Fisher information and the Cramér–Rao bound

The *score* is the gradient of the log-likelihood of one observation, s(θ) = ∇θ log p(x; θ). Under mild regularity conditions it has mean zero, and its covariance is the *Fisher information*:

```math
I(\theta) = \mathbb{E}\big[s(\theta)\,s(\theta)^\top\big] = -\,\mathbb{E}\Big[\frac{\partial^2 \log p(x;\theta)}{\partial\theta\,\partial\theta^\top}\Big]
```

It measures how sharply the likelihood peaks, and n independent observations carry n I(θ). The *Cramér–Rao bound* says that every unbiased estimator has covariance at least (n I(θ))⁻¹, in the positive-semidefinite order. For a Bernoulli parameter, I(p) = 1/(p(1 − p)), so no unbiased estimator can beat variance p(1 − p)/n. The sample proportion attains it: at p = 0.3 and n = 50 the simulated variance is 0.004216 against the bound 0.004200.

The Fisher information matrix reappears throughout ML. It is the expected Hessian of the negative log-likelihood, and for many models it equals the Gauss–Newton matrix of chapter [1.5](05-matrix-calculus.md). *Natural gradient* methods precondition gradient descent with its inverse, and K-FAC approximates it layer by layer (chapter [1.9](09-optimization.md)). It also measures how much each parameter matters, which methods for continual learning and pruning exploit.

### Asymptotics of the maximum-likelihood estimator

In regular models, with the true parameter in the interior, an identifiable model and a fixed number of parameters, the MLE is consistent and asymptotically normal and efficient:

```math
\sqrt{n}\,\big(\hat\theta_n - \theta\big) \;\xrightarrow{\;d\;}\; N\big(0,\; I(\theta)^{-1}\big)
```

In practice, standard errors come from the *observed information*, the Hessian of the negative log-likelihood at θ̂. That is what statistical software reports beside each coefficient. “Asymptotically” is doing real work, though. The MLE of an exponential rate λ = 2 from n = 100 observations averages 2.0201, a bias of λ/(n − 1). Its standard deviation is 0.2029 against the asymptotic 0.2, and its distribution still has skewness 0.39.

The theory also says where it breaks: a parameter on the boundary of its range, a number of parameters that grows with the data, or a model that is not identifiable. Neural networks are not identifiable, because permuting hidden units gives the same function. Their likelihood surfaces have the degenerate geometry that singular learning theory studies, so classical standard errors for network weights are meaningless.

### Likelihood-ratio tests

For nested models, *Wilks' theorem* says that under the null hypothesis 2(ℓ(θ̂) − ℓ(θ₀)) is asymptotically χ² with as many degrees of freedom as constraints. Inverting the test gives the likelihood-ratio interval of the L2 layer: all θ with ℓ(θ) within χ²₁(0.95)/2 = 1.92 of the maximum. Unlike the symmetric estimate ± 1.96 standard errors, it adapts to a skewed likelihood, which is why it was asymmetric around 0.7.

### Exponential families

Most distributions in this part of the series belong to one family:

```math
p(x \mid \boldsymbol{\eta}) = h(x)\,\exp\!\big(\boldsymbol{\eta}^\top T(x) - A(\boldsymbol{\eta})\big), \qquad \nabla A(\boldsymbol{\eta}) = \mathbb{E}[T(x)], \quad \nabla^2 A(\boldsymbol{\eta}) = \mathop{\mathrm{Cov}}[T(x)]
```

The family includes the Bernoulli, categorical, Poisson, Gaussian, exponential, Gamma and Beta distributions. The *log-partition function* A is convex, because its Hessian is a covariance, so the negative log-likelihood is convex in the *natural parameters* η. The MLE solves ∇A(η̂) = (1/n) Σ T(xᵢ): match the expected sufficient statistics to the observed ones. Conjugate priors exist for every member. Generalized linear models set η = **w**ᵀ**x**. Logistic regression and softmax classifiers are exactly this, with logits as the natural parameters of the Bernoulli and categorical distributions, which is why their losses are convex in the weights.

### Maximum likelihood minimizes KL divergence

By the law of large numbers, the average log-likelihood converges to E over p\_data of log pθ(x) = −H(p\_data) − KL(p\_data ‖ pθ). The entropy term does not depend on θ, so maximizing likelihood is minimizing the KL divergence from the data distribution to the model (chapter [1.10](10-information-theory.md)). This direction of KL punishes a model that assigns low probability where data occur, so maximum-likelihood models tend to cover all the data, spreading probability thinly if they must. Variational inference minimizes the reverse direction, which tends to lock onto one mode instead.

### Markov chain Monte Carlo

When the posterior π(θ) ∝ p(D | θ) p(θ) has no closed form, *Metropolis–Hastings* builds a Markov chain whose long-run distribution is π. From the current θ, propose θ′ \~ q(· | θ) and accept it with probability

```math
\alpha = \min\Big(1,\; \frac{\pi(\theta')\,q(\theta \mid \theta')}{\pi(\theta)\,q(\theta' \mid \theta)}\Big)
```

and otherwise stay put. Only ratios of π appear, so the intractable normalizing constant p(D) cancels. This acceptance rule makes the chain satisfy *detailed balance* with respect to π, so π is stationary, and averages along an ergodic chain converge to posterior expectations. The script runs a random-walk chain on the Beta(9, 5) posterior, known only up to its constant. Acceptance is 67%, and after discarding 10,000 burn-in steps it gives a mean of 0.6411 and a standard deviation of 0.1236, against exact values of 0.6429 and 0.1237.

In practice the samples are autocorrelated, so the *effective sample size* is much smaller than the chain length. The proposal scale is tuned: random-walk theory suggests acceptance rates near 0.44 in one dimension and 0.234 in high dimensions. Gradient-based samplers scale far better. Hamiltonian Monte Carlo and its adaptive version NUTS, used by Stan and PyMC, move along the posterior using gradients computed by automatic differentiation (chapter [1.6](06-automatic-differentiation.md)). Finally, the *Bernstein–von Mises theorem* ties the two schools together. In regular models with plenty of data, the posterior is approximately N(θ̂, (n I(θ̂))⁻¹), so Bayesian credible intervals and frequentist confidence intervals nearly coincide. They differ when data are scarce, the model is singular, or the prior is strong, which is when the choice matters.

## [L4] Rust: one A/B test, four analyses

The crate `inference` builds on the random-number generator of chapter [1.7](07-probability.md)'s `prob` crate (a path dependency) and adds the tools of this chapter. It has type-7 quantiles, the normal tail probability through a complementary error function accurate to 1.2 × 10⁻⁷, and the two-proportion z-test. On top of those sit the percentile bootstrap for any statistic, a permutation test, Beta posteriors sampled through Marsaglia and Tsang's Gamma sampler, and random-walk Metropolis–Hastings. Errors such as empty data or a level outside (0, 1) are returned as values. Rust 1.100.1, edition 2024.

```rust
//! Chapter 1.8: statistical inference from scratch, on top of the `prob` crate's generator.
//!
//! Quantiles, the normal tail probability, a two-proportion z-test, the percentile
//! bootstrap, a permutation test, Beta posteriors (with a Gamma sampler) and a
//! random-walk Metropolis-Hastings sampler.

use std::fmt;

use prob::Rng;

#[derive(Debug, Clone, PartialEq)]
pub enum InferenceError {
    Empty,
    InvalidLevel(f64),
    InvalidParameter(&'static str),
}

impl fmt::Display for InferenceError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            InferenceError::Empty => write!(f, "no data"),
            InferenceError::InvalidLevel(l) => write!(f, "level {l} is not in (0, 1)"),
            InferenceError::InvalidParameter(what) => write!(f, "invalid parameter: {what}"),
        }
    }
}

impl std::error::Error for InferenceError {}

pub fn mean(xs: &[f64]) -> Result<f64, InferenceError> {
    if xs.is_empty() {
        return Err(InferenceError::Empty);
    }
    Ok(xs.iter().sum::<f64>() / xs.len() as f64)
}

/// Quantile by linear interpolation between order statistics (the common "type 7" definition).
pub fn quantile(xs: &[f64], q: f64) -> Result<f64, InferenceError> {
    if xs.is_empty() {
        return Err(InferenceError::Empty);
    }
    if !(0.0..=1.0).contains(&q) {
        return Err(InferenceError::InvalidLevel(q));
    }
    let mut sorted = xs.to_vec();
    sorted.sort_by(f64::total_cmp);
    let pos = q * (sorted.len() - 1) as f64;
    let (lo, frac) = (pos.floor() as usize, pos.fract());
    let hi = (lo + 1).min(sorted.len() - 1);
    Ok(sorted[lo] + frac * (sorted[hi] - sorted[lo]))
}

pub fn median(xs: &[f64]) -> Result<f64, InferenceError> {
    quantile(xs, 0.5)
}

/// Complementary error function (Numerical Recipes' erfcc; relative error below 1.2e-7).
fn erfc(x: f64) -> f64 {
    let z = x.abs();
    let t = 1.0 / (1.0 + 0.5 * z);
    let poly = -z * z - 1.265_512_23
        + t * (1.000_023_68
            + t * (0.374_091_96
                + t * (0.096_784_18
                    + t * (-0.186_288_06
                        + t * (0.278_868_07
                            + t * (-1.135_203_98
                                + t * (1.488_515_87 + t * (-0.822_152_23 + t * 0.170_872_77))))))));
    let r = t * poly.exp();
    if x >= 0.0 { r } else { 2.0 - r }
}

/// Upper tail of the standard normal, P(Z > z).
pub fn normal_sf(z: f64) -> f64 {
    0.5 * erfc(z / std::f64::consts::SQRT_2)
}

/// Two-sided two-proportion z-test with pooled variance: returns (z, p-value).
pub fn two_proportion_z(xa: u64, na: u64, xb: u64, nb: u64) -> Result<(f64, f64), InferenceError> {
    if na == 0 || nb == 0 || xa > na || xb > nb {
        return Err(InferenceError::InvalidParameter("counts"));
    }
    let (pa, pb) = (xa as f64 / na as f64, xb as f64 / nb as f64);
    let pool = (xa + xb) as f64 / (na + nb) as f64;
    let se = (pool * (1.0 - pool) * (1.0 / na as f64 + 1.0 / nb as f64)).sqrt();
    let z = (pb - pa) / se;
    Ok((z, 2.0 * normal_sf(z.abs())))
}

/// One resample with replacement, the same size as the data.
pub fn resample(xs: &[f64], rng: &mut Rng) -> Vec<f64> {
    let n = xs.len();
    (0..n)
        .map(|_| xs[((rng.uniform() * n as f64) as usize).min(n - 1)])
        .collect()
}

/// Percentile bootstrap interval for any statistic.
pub fn bootstrap_ci<F>(
    xs: &[f64],
    stat: F,
    reps: usize,
    level: f64,
    rng: &mut Rng,
) -> Result<(f64, f64), InferenceError>
where
    F: Fn(&[f64]) -> f64,
{
    if xs.is_empty() {
        return Err(InferenceError::Empty);
    }
    if !(level > 0.0 && level < 1.0) {
        return Err(InferenceError::InvalidLevel(level));
    }
    let stats: Vec<f64> = (0..reps).map(|_| stat(&resample(xs, rng))).collect();
    let tail = (1.0 - level) / 2.0;
    Ok((quantile(&stats, tail)?, quantile(&stats, 1.0 - tail)?))
}

/// Two-sided permutation test for a difference in means; the p-value includes the observed split.
pub fn permutation_test(
    a: &[f64],
    b: &[f64],
    perms: usize,
    rng: &mut Rng,
) -> Result<f64, InferenceError> {
    if a.is_empty() || b.is_empty() {
        return Err(InferenceError::Empty);
    }
    let observed = (mean(b)? - mean(a)?).abs();
    let mut pooled: Vec<f64> = a.iter().chain(b).copied().collect();
    let total: f64 = pooled.iter().sum();
    let mut extreme = 0usize;
    for _ in 0..perms {
        // Fisher-Yates: shuffle only the first |a| slots, which is all the split needs.
        for i in 0..a.len() {
            let j = i
                + ((rng.uniform() * (pooled.len() - i) as f64) as usize).min(pooled.len() - i - 1);
            pooled.swap(i, j);
        }
        let sum_a: f64 = pooled[..a.len()].iter().sum();
        let diff = (total - sum_a) / b.len() as f64 - sum_a / a.len() as f64;
        if diff.abs() >= observed - 1e-12 {
            extreme += 1;
        }
    }
    Ok((extreme + 1) as f64 / (perms + 1) as f64)
}

/// Gamma(shape, 1) by Marsaglia and Tsang's method, with the usual boost for shape < 1.
pub fn gamma(rng: &mut Rng, shape: f64) -> f64 {
    if shape < 1.0 {
        let u = 1.0 - rng.uniform();
        return gamma(rng, shape + 1.0) * u.powf(1.0 / shape);
    }
    let d = shape - 1.0 / 3.0;
    let c = 1.0 / (9.0 * d).sqrt();
    loop {
        let x = rng.normal();
        let v = (1.0 + c * x).powi(3);
        if v <= 0.0 {
            continue;
        }
        let u = 1.0 - rng.uniform();
        if u.ln() < 0.5 * x * x + d - d * v + d * v.ln() {
            return d * v;
        }
    }
}

/// A Beta(a, b) belief about a probability, updated by counts.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct BetaPosterior {
    pub a: f64,
    pub b: f64,
}

impl BetaPosterior {
    pub fn new(a: f64, b: f64) -> Result<Self, InferenceError> {
        if a > 0.0 && b > 0.0 {
            Ok(BetaPosterior { a, b })
        } else {
            Err(InferenceError::InvalidParameter("a, b > 0"))
        }
    }

    /// Conjugate update: successes add to a, failures to b.
    pub fn update(self, successes: u64, failures: u64) -> Self {
        BetaPosterior {
            a: self.a + successes as f64,
            b: self.b + failures as f64,
        }
    }

    pub fn mean(&self) -> f64 {
        self.a / (self.a + self.b)
    }

    pub fn sample(&self, rng: &mut Rng) -> f64 {
        let x = gamma(rng, self.a);
        let y = gamma(rng, self.b);
        x / (x + y)
    }
}

/// Monte Carlo estimate of P(theta_B > theta_A) for independent posteriors.
pub fn prob_greater(a: &BetaPosterior, b: &BetaPosterior, draws: usize, rng: &mut Rng) -> f64 {
    (0..draws).filter(|_| b.sample(rng) > a.sample(rng)).count() as f64 / draws as f64
}

/// Random-walk Metropolis-Hastings for a one-dimensional target known up to a constant.
/// Returns the chain (after discarding `burn_in` steps) and the acceptance rate.
pub fn metropolis<F>(
    log_target: F,
    start: f64,
    step: f64,
    steps: usize,
    burn_in: usize,
    rng: &mut Rng,
) -> (Vec<f64>, f64)
where
    F: Fn(f64) -> f64,
{
    let (mut x, mut lx) = (start, log_target(start));
    let mut chain = Vec::with_capacity(steps.saturating_sub(burn_in));
    let mut accepted = 0usize;
    for i in 0..steps {
        let proposal = x + step * rng.normal();
        let lp = log_target(proposal);
        if (1.0 - rng.uniform()).ln() < lp - lx {
            x = proposal;
            lx = lp;
            accepted += 1;
        }
        if i >= burn_in {
            chain.push(x);
        }
    }
    (chain, accepted as f64 / steps as f64)
}
```

The seven tests (in the [code bundle](code/)) cover the following. Quantiles and the median must match hand calculations, and invalid inputs must return errors. The normal tail must match tables to 10⁻⁷. A bootstrap interval for a mean of 400 values must have the width 2 × 1.96σ/√n to within 15%. The permutation test must not reject for two samples from the same distribution and must reject a one-standard-deviation shift at p < 0.001. Gamma and Beta draws must have the right moments, Metropolis–Hastings must recover a Beta posterior's mean, and the z-test must match a hand calculation. All pass, and `cargo clippy` is clean. The example program simulates one A/B test and analyses it four ways:

```rust
//! One simulated A/B test analysed four ways: z-test, bootstrap, permutation test and Bayes.
//! Run with: cargo run --release

use std::time::Instant;

use inference::{
    BetaPosterior, mean, metropolis, permutation_test, prob_greater, quantile, resample,
    two_proportion_z,
};
use prob::Rng;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut rng = Rng::seed(2026);
    let n = 5_000;
    let arm = |p: f64, rng: &mut Rng| -> Vec<f64> {
        (0..n)
            .map(|_| if rng.uniform() < p { 1.0 } else { 0.0 })
            .collect()
    };
    let a = arm(0.10, &mut rng);
    let b = arm(0.11, &mut rng);
    let (xa, xb) = (a.iter().sum::<f64>() as u64, b.iter().sum::<f64>() as u64);
    println!(
        "A/B test, true rates 10% vs 11%, {n} users per arm: observed {xa} vs {xb} conversions"
    );

    // 1. Classical z-test.
    let (z, p) = two_proportion_z(xa, n as u64, xb, n as u64)?;
    println!("  z-test:            z = {z:.3}, p = {p:.4}");

    // 2. Bootstrap interval for the difference in conversion rates.
    let t0 = Instant::now();
    let diffs: Vec<f64> = (0..10_000)
        .map(|_| mean(&resample(&b, &mut rng)).unwrap() - mean(&resample(&a, &mut rng)).unwrap())
        .collect();
    let (lo, hi) = (quantile(&diffs, 0.025)?, quantile(&diffs, 0.975)?);
    println!(
        "  bootstrap:         difference {:.4}, 95% interval [{lo:.4}, {hi:.4}] ({:.2} s for 10,000 resamples)",
        mean(&b)? - mean(&a)?,
        t0.elapsed().as_secs_f64()
    );

    // 3. Permutation test.
    let t0 = Instant::now();
    let p_perm = permutation_test(&a, &b, 10_000, &mut rng)?;
    println!(
        "  permutation test:  p = {p_perm:.4} ({:.2} s for 10,000 permutations)",
        t0.elapsed().as_secs_f64()
    );

    // 4. Bayesian analysis with uniform priors.
    let prior = BetaPosterior::new(1.0, 1.0)?;
    let post_a = prior.update(xa, n as u64 - xa);
    let post_b = prior.update(xb, n as u64 - xb);
    let p_better = prob_greater(&post_a, &post_b, 200_000, &mut rng);
    println!(
        "  Bayes:             posterior means {:.4} and {:.4}, P(B > A | data) = {p_better:.4}",
        post_a.mean(),
        post_b.mean()
    );

    // 5. The same posterior for B, sampled by Metropolis-Hastings from its unnormalized density.
    let (alpha, beta) = (post_b.a, post_b.b);
    let log_target = |t: f64| {
        if t > 0.0 && t < 1.0 {
            (alpha - 1.0) * t.ln() + (beta - 1.0) * (1.0 - t).ln()
        } else {
            f64::NEG_INFINITY
        }
    };
    let (chain, acc) = metropolis(log_target, 0.5, 0.01, 200_000, 20_000, &mut rng);
    println!(
        "  Metropolis-Hastings for B: acceptance {acc:.3}, chain mean {:.4} (exact {:.4})",
        mean(&chain)?,
        post_b.mean()
    );
    Ok(())
}
```

Output:

```text
A/B test, true rates 10% vs 11%, 5000 users per arm: observed 484 vs 550 conversions
  z-test:            z = 2.168, p = 0.0302
  bootstrap:         difference 0.0132, 95% interval [0.0012, 0.0252] (0.29 s for 10,000 resamples)
  permutation test:  p = 0.0314 (0.16 s for 10,000 permutations)
  Bayes:             posterior means 0.0970 and 0.1102, P(B > A | data) = 0.9850
  Metropolis-Hastings for B: acceptance 0.461, chain mean 0.1102 (exact 0.1102)
```

The four analyses tell one consistent story about this experiment, as they should with 5,000 users per arm. The z-test and the permutation test give p-values of 0.030 and 0.031. The bootstrap interval for the lift, \[0.12, 2.52\] percentage points, excludes zero, which is the same decision seen as an interval. The Bayesian posterior puts 98.5% probability on B being better. Each frames the evidence differently, and that is a reason to choose the framing that matches the decision being made, not a reason to shop among them for the most favourable one. The permutation test, the costliest analysis, shuffles 10,000 users 10,000 times in 0.15 to 0.28 seconds. Resampling methods that look expensive on paper are cheap in a compiled language.

## [L5] Architecture and trade-offs

### Designing experiments that can answer the question

An online experiment platform makes A/B tests cheap to launch and easy to misread. The design decisions come before any data.

- **Power and the minimum detectable effect.** Decide the smallest effect worth detecting, then compute how many users that takes. Do not run with whatever traffic arrives and hope.

![Detecting a 10% → 11% lift with 80% power takes 14,751 users per arm. ch1_8_statistics.py, section 5 · ch1_8_power.csv and the simulated table](images/08-3-detecting-a-10-11-lift-with.png)

*ch1\_8\_statistics.py, section 5 · ch1\_8\_power.csv and the simulated table*

The sample size grows with the inverse square of the effect: detecting half the lift, 10% to 10.5%, takes about four times as many users. With 5,000 users per arm, the experiment of the L2 layer had a 37% chance of detecting a real one-point lift. Teams that run many underpowered tests mostly learn noise, and the winners they do find are exaggerated (the L2 layer's winner's curse).

- **Randomization and sample-ratio checks.** Assign by a hash of a stable unit, usually the user, so a person sees one variant consistently. Then check that the arms received the intended proportions with a chi-square test. A *sample ratio mismatch*, say 50.6% against 49.4% on a million users, signals a bug in assignment or logging that invalidates the comparison, however good the metrics look.
- **Peeking.** Checking the p-value every day and stopping at the first p < 0.05 is the most common way to ruin an experiment. A simulation of 20,000 A/A tests, where there is no difference at all, shows the damage:

```python
"""Chapter 1.8, L5: two pitfalls of online experiments, simulated. Peeking, and variance reduction (CUPED).

Run:  python3 ch1_8_experiments.py      (NumPy 2.5.5, SciPy 1.18.1)
"""
import numpy as np
from scipy import stats

rng = np.random.default_rng(18)

# A/A tests (no real difference): 20 daily looks, 1,000 new users per arm per day, 10% conversion.
sims, days, daily = 20_000, 20, 1_000
ca = rng.binomial(daily, 0.10, (sims, days)).cumsum(axis=1)
cb = rng.binomial(daily, 0.10, (sims, days)).cumsum(axis=1)
n = daily * np.arange(1, days + 1)
pool = (ca + cb) / (2 * n)
z = (cb - ca) / n / np.sqrt(pool * (1 - pool) * 2 / n)
significant = 2 * stats.norm.sf(np.abs(z)) < 0.05
print(f"A/A tests, {sims:,} simulations, nominal level 0.05")
print(f"  analysed once, at the end:           false positive rate {significant[:, -1].mean():.3f}")
for looks in (5, 10, 20):
    idx = np.linspace(days // looks - 1, days - 1, looks).astype(int)
    print(f"  stopped at the first of {looks:2d} looks:     false positive rate {significant[:, idx].any(axis=1).mean():.3f}")

# CUPED: adjust each user's metric with a pre-experiment covariate correlated at rho = 0.7.
users, rho = 20_000, 0.7
pre = rng.normal(0, 1, users)
post = rho * pre + np.sqrt(1 - rho**2) * rng.normal(0, 1, users)
theta = np.cov(post, pre)[0, 1] / pre.var(ddof=1)
adjusted = post - theta * (pre - pre.mean())
print(f"\nCUPED with a covariate correlated {rho} with the metric: variance {post.var():.3f} -> {adjusted.var():.3f} "
      f"(predicted factor 1 - rho^2 = {1 - rho**2:.2f})")
```

```text
A/A tests, 20,000 simulations, nominal level 0.05
  analysed once, at the end:           false positive rate 0.051
  stopped at the first of  5 looks:     false positive rate 0.142
  stopped at the first of 10 looks:     false positive rate 0.196
  stopped at the first of 20 looks:     false positive rate 0.252

CUPED with a covariate correlated 0.7 with the metric: variance 0.992 -> 0.503 (predicted factor 1 - rho^2 = 0.51)
```

Twenty looks turn a 5% false-positive rate into 25%. The figures match those Armitage, McPherson and Rowe published for repeated significance tests in 1969. The remedies are a fixed horizon decided in advance, or methods designed for continuous monitoring: group-sequential designs with alpha spending, which make the threshold at early looks much stricter, and *always-valid* p-values and confidence sequences, which stay correct however often they are checked.

- **Variance reduction.** Most of the variance in a metric comes from differences between users that existed before the experiment. *CUPED* (Deng and colleagues, 2013) subtracts the part of each user's metric predicted by a pre-experiment covariate, typically the same metric in the weeks before. This leaves the treatment effect unbiased and cuts the variance by a factor of 1 − ρ². With ρ = 0.7 the variance halves, 0.992 to 0.503, which is the same as doubling the traffic.
- **Interference and time effects.** The standard analysis assumes one user's treatment does not affect another's. Marketplaces, social networks and shared caches violate that, and need cluster-randomized or switchback designs. Novelty effects fade over weeks, so long-term holdouts measure what persists. Guardrail metrics, such as latency, crash rate and revenue, catch an improvement in the target metric that comes at a hidden cost.

### Evaluating models without fooling yourself

Offline evaluation of models is an experiment too, with the same failure modes.

| Failure | What happens | Defence |
| --- | --- | --- |
| Test-set reuse | Choosing among many models or settings by test score fits the test set | Tune on validation data; touch the test set once; keep a final holdout |
| Leakage | Duplicates, the same patient or user in train and test, or features computed with future information | Deduplicate; split by group (GroupKFold) or by time; audit features for what was known when |
| No error bars | A 0.4-point gain on 2,000 examples is inside the noise (standard error about 0.8 points) | Bootstrap intervals; paired comparisons such as McNemar's test; several seeds |
| Distribution shift | The test set no longer resembles production | Monitor input and prediction distributions; re-evaluate on fresh labelled samples |
| Metric mismatch | Offline accuracy rises while the product metric does not | Validate offline metrics against online experiments before trusting them |

Monitoring is itself a multiple-testing problem. Running a drift test on each of 500 features every day produces about 25 false alarms a day at level 0.05. So production monitors use corrected thresholds, effect-size cutoffs, or both, which is the Benjamini–Hochberg lesson of the L3 layer applied to operations.

## Summary

- Statistics infers population parameters from samples. No method repairs a biased sample, so the test set must be drawn the way deployment data arrive. For skewed data, medians and percentiles describe the typical case better than means.
- Estimators are judged by bias, variance and their sum, the mean squared error. A biased estimator can be better: the divide-by-n variance had MSE 0.36 against 0.50 for the unbiased one, the same trade that regularization makes.
- Maximum likelihood fits parameters by making the data most probable. Its negative log-likelihoods are the standard losses: squared error for Gaussian noise, absolute error for Laplace, cross-entropy for Bernoulli and categorical targets.
- A 95% confidence interval is a procedure that covers the truth in 95% of repetitions (94.9% simulated for normal data, 91.9% for skewed data with n = 20). A p-value is P(data this extreme | H₀). It is neither the probability that H₀ is true nor an effect size.
- Power matters as much as significance. A real 10% → 11% lift had a 37% chance of detection with 5,000 users per arm and needs 14,751 for 80%, and significant results from underpowered tests exaggerate effects.
- The bootstrap gives intervals for any statistic (95.6% coverage for a median), and permutation tests give assumption-light p-values. Benjamini–Hochberg controls false discoveries across many tests (3.5% against 34% uncorrected). Compare models with paired tests and several seeds.
- Bayesian inference updates a prior to a posterior. Conjugate Beta–Binomial updates are additions of counts, MAP with a Gaussian prior is ridge regression, and posteriors answer questions like P(B > A) directly.
- Fisher information sets the Cramér–Rao bound and the asymptotic variance of the MLE. Exponential families make likelihoods convex. MLE minimizes KL(data ‖ model). Metropolis–Hastings samples posteriors known only up to a constant.
- In practice: fix sample sizes in advance or use sequential methods (twenty peeks give a 25% false-positive rate), check sample ratios, reduce variance with CUPED (variance halved at ρ = 0.7), and guard offline evaluation against test-set reuse, leakage and missing error bars.

## Cheat sheet

| Topic | Formula or rule |
| --- | --- |
| Mean squared error | MSE = bias² + variance |
| Unbiased variance | s² = Σ(xᵢ − x̄)²/(n − 1) |
| Standard errors | Mean s/√n; proportion √(p̂(1 − p̂)/n); difference of independent estimates √(SE₁² + SE₂²) |
| Confidence interval for a mean | x̄ ± t₀.₉₇₅,ₙ₋₁ s/√n (t ≈ 1.96 for large n) |
| Two-proportion z-test | z = (p̂\_B − p̂\_A)/√(p̄(1 − p̄)(1/n\_A + 1/n\_B)) with pooled p̄ |
| Sample size per arm (two proportions) | n = (z₁₋α/₂√(2p̄q̄) + z₁₋β√(p₁q₁ + p₂q₂))²/(p₂ − p₁)²; z = 1.96 and 0.84 for 5% and 80% |
| MLE | θ̂ = argmax Σ log p(xᵢ; θ); losses are negative log-likelihoods |
| Likelihood-ratio interval | {θ : ℓ(θ) ≥ ℓ(θ̂) − 1.92} for 95%, one parameter |
| Fisher information, Cramér–Rao | I(θ) = −E\[∂² log p/∂θ²\]; Var(θ̂) ≥ 1/(n I(θ)) for unbiased θ̂ |
| Beta–Binomial | Beta(a, b) + k of n → Beta(a + k, b + n − k); mean (a + k)/(a + b + n) |
| MAP and ridge | Gaussian prior N(0, τ²I), noise σ² → ridge with λ = σ²/τ² |
| Benjamini–Hochberg | Sort p-values; reject the k smallest, k = max{i : p₍ᵢ₎ ≤ qi/m} |
| McNemar | (\|b − c\| − 1)²/(b + c) \~ χ²₁ on discordant pairs |
| Metropolis–Hastings | Accept with min(1, π(θ′)q(θ \| θ′)/(π(θ)q(θ′ \| θ))) |
| CUPED | Y − θ(X − X̄), θ = Cov(Y, X)/Var(X); variance × (1 − ρ²) |

## Exercises

1. **L1.** Ten response times in milliseconds are 12, 15, 11, 14, 13, 250, 12, 16, 14 and 13. Compute the mean and the median. Which would you report as the typical latency, and what else would you report?
2. **L1.** An in-app survey finds that 90% of respondents are satisfied with the product. Give two reasons this may overstate satisfaction among all customers.
3. **L2.** Derive the maximum-likelihood estimate of a Poisson rate from counts x₁, …, xₙ, and its approximate standard error.
4. **L2.** 120 of 1,000 users clicked. Give a 95% confidence interval for the click rate.
5. **L2.** Suppose 10% of the ideas a team tests really work and its experiments have 50% power at level 0.05. What fraction of its significant results are real? What does this say about reading p = 0.03 as “a 3% chance the idea doesn't work”?
6. **L3.** On a shared test set, model A is right and B wrong on 40 examples, and the reverse on 20. Apply McNemar's test.
7. **L3.** With a uniform prior, a new feature has caused 0 failures in 20 trials. Find the posterior mean and the 95% upper credible bound for the failure rate, and compare with the “rule of three” 3/n.
8. **L4.** Compute the Fisher information about μ in N(μ, σ²) with σ known, and show that the sample mean attains the Cramér–Rao bound.
9. **L4.** Write N(μ, σ²) with σ known as an exponential family, identify the natural parameter and sufficient statistic, and derive the MLE by moment matching.
10. **L4.** Extend the Rust `metropolis` function to report an effective sample size from the chain's autocorrelations, and compare proposal steps of 0.001, 0.01 and 0.1 for posterior B of the example program.
11. **L5.** An experiment needs 14,751 users per arm. The page gets 2,000 eligible users a day, split evenly. How long will it take, and what are three ways to shorten it?
12. **L5.** A colleague checked an A/B test every day for 20 days and stopped the first time p < 0.05. What is the real false-positive rate of that procedure, and what should have been done?

**Answer sketches.** (1) The mean is 37.0 ms, pulled up by the single 250, and the median is 13.5 ms. Report the median as typical, with a high percentile such as p95 or p99 and the maximum, because the slow requests matter to users. (2) Selection: unhappy customers may have stopped using the app and are not there to be surveyed. Non-response: people with strong positive feelings are more likely to answer. (3) ℓ(λ) = Σ xᵢ log λ − nλ + const gives λ̂ = x̄. I(λ) = 1/λ, so SE ≈ √(λ̂/n). (4) p̂ = 0.12, SE = √(0.12 × 0.88/1,000) = 0.0103, interval \[0.100, 0.140\]. (5) True positives make up 0.1 × 0.5 = 0.05 of all tests and false positives 0.9 × 0.05 = 0.045, so only 53% of significant results are real. A p-value is computed assuming H₀; the probability that H₀ is true also depends on the base rate of good ideas, as in chapter [1.7](07-probability.md)'s medical test. (6) χ² = (|40 − 20| − 1)²/60 = 6.02, p ≈ 0.014, so the models differ. (7) The posterior is Beta(1, 21), with mean 1/22 = 0.045. The 95% upper bound solves 1 − (1 − θ)²¹ = 0.95, giving θ = 1 − 0.05^(1/21) = 0.133, close to the rule of three's 0.15. (8) log p = −(x − μ)²/(2σ²) + const, so I(μ) = 1/σ². The bound is σ²/n, which is exactly Var(x̄). (9) p(x) ∝ exp((μ/σ²)x − μ²/(2σ²)) h(x), so η = μ/σ² and T(x) = x, with A(η) = σ²η²/2. Then ∇A = σ²η = μ, and moment matching gives μ̂ = x̄. (10) ESS = N/(1 + 2Σₖ ρₖ), summing the autocorrelations until they turn negative. Too small a step accepts almost everything but crawls; too large a step is rarely accepted; both give a small ESS. The middle step, near 40–50% acceptance, does best. (11) 14,751/1,000 ≈ 15 days. Options: CUPED with a good pre-period covariate (ρ = 0.6 cuts the time by 36%), a larger minimum detectable effect, a more sensitive metric closer to the change, or more traffic by widening eligibility. (12) About 25%, by the simulation in the L5 layer. Fix the sample size in advance and analyse once, or use a sequential design with alpha spending or always-valid inference.

## Interview questions

**L1. Mean or median for latency or income, and why?** The median, plus high percentiles. Both quantities are right-skewed, so a few huge values dominate the mean. The median describes the typical case and percentiles describe the tail, which for latency is what users notice.

**L2. What is a p-value, and what is it not?** The probability, computed assuming the null hypothesis is true, of a test statistic at least as extreme as the one observed. It is not the probability that the null is true, not the probability that the result is a fluke, and not a measure of effect size. Small effects become significant with enough data, and real effects are missed without enough of it.

**L2. What exactly does a 95% confidence interval mean?** It comes from a procedure that, over repeated samples, produces intervals containing the true parameter 95% of the time. A particular computed interval either contains it or not. The statement “95% probability that the parameter is in this interval” belongs to a Bayesian credible interval, which needs a prior.

**L2. How do mean squared error and cross-entropy relate to maximum likelihood?** Minimizing squared error is maximizing a Gaussian likelihood with fixed variance, and minimizing cross-entropy is maximizing a Bernoulli or categorical likelihood. Each loss is a negative log-likelihood, so choosing a loss means choosing a noise model. That also decides what is predicted: the conditional mean for squared error, the median for absolute error, probabilities for cross-entropy.

**L3. How do you compare two classifiers evaluated on the same test set?** Pair the comparison. Use McNemar's test on the examples where they disagree, or a paired bootstrap of the per-example difference, and report the difference with an interval. Then check that it survives retraining with several random seeds and, ideally, confirm it on fresh data.

**L3. Bonferroni or Benjamini–Hochberg?** Bonferroni controls the chance of even one false positive, which suits a few critical claims but loses most real effects when there are many tests. Benjamini–Hochberg controls the expected proportion of false discoveries, which suits screening many hypotheses, such as features, genes or metrics. In the simulation it found 55 of 100 real effects against Bonferroni's 18, with 3.5% false discoveries.

**L3. How does MAP differ from MLE, and what does it have to do with regularization?** MAP maximizes the likelihood times the prior, so it adds the log-prior to the log-likelihood. A Gaussian prior on the weights adds an L2 penalty (ridge regression, weight decay), and a Laplace prior adds an L1 penalty (lasso). The prior's width sets the penalty strength, λ = σ²/τ².

**L4. What is the Fisher information, and where does it appear in deep learning?** It is the covariance of the score, equivalently the expected Hessian of the negative log-likelihood. It bounds the variance of unbiased estimators, and its inverse is the asymptotic variance of the MLE. In deep learning it is the preconditioner of natural-gradient methods and K-FAC, it coincides with the Gauss–Newton matrix for common losses, and it scores parameter importance in continual learning and pruning.

**L5. How do you choose the sample size for an A/B test, and what can go wrong while it runs?** Choose the minimum effect worth detecting, the significance level and the power, then use the power formula. A 10% → 11% conversion lift at 5% and 80% needs about 14,751 users per arm. While it runs, peeking inflates false positives, a sample ratio mismatch signals broken assignment, novelty effects fade, and interference between users breaks independence. CUPED or a more sensitive metric can shorten the run without cutting corners.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1–L3 | Larry Wasserman, *All of Statistics* (Springer, 2004) | A compact tour of probability and statistics for people coming from computer science and ML |
| L2–L4 | Bradley Efron and Trevor Hastie, [Computer Age Statistical Inference](https://web.stanford.edu/~hastie/CASI_files/PDF/casi_corrected_11102017.pdf) (Cambridge, 2016), free PDF | Classical, Bayesian and computer-age inference side by side, including the bootstrap from its inventor and false discovery rates |
| L3–L4 | Andrew Gelman and colleagues, [Bayesian Data Analysis](https://sites.stat.columbia.edu/gelman/book/), 3rd edition (CRC, 2013), free PDF | The standard reference for applied Bayesian modelling, hierarchical models and MCMC diagnostics |
| L4 | George Casella and Roger Berger, *Statistical Inference*, 2nd edition (Duxbury, 2002) | The rigorous course: sufficiency, Fisher information, Cramér–Rao, likelihood-ratio tests, asymptotics |
| L5 | Ron Kohavi, Diane Tang and Ya Xu, [Trustworthy Online Controlled Experiments](https://www.cambridge.org/core/books/trustworthy-online-controlled-experiments/D97B26382EB0EB2DC2019A7A7B518F59) (Cambridge, 2020) | A/B testing at Microsoft, Google and LinkedIn scale: metrics, sample-ratio checks, variance reduction and pitfalls |
| L5 | Yoav Benjamini and Yosef Hochberg, “Controlling the False Discovery Rate”, *Journal of the Royal Statistical Society B* 57(1), 1995 | The paper that introduced FDR control |

---

[Contents](../README.md) · [Part I](README.md) · [← 1.7 Probability](07-probability.md) · [1.9 Optimization →](09-optimization.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
