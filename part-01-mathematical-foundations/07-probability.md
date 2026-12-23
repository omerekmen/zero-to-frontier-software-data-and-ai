# 1.7 Probability

[Contents](../README.md) · [Part I](README.md) · [← 1.6 Automatic differentiation](06-automatic-differentiation.md) · [1.8 Statistics and inference →](08-statistics-and-inference.md) · [Code](code/)

Every prediction a model makes is a probability. Sometimes it says so outright, as with a classifier's softmax or a language model's distribution over the next token. Sometimes it is implicit, as with the error bars around a regression. Training objectives are probabilistic too: the cross-entropy loss of chapters [1.1](01-math-warm-up.md) and [1.5](05-matrix-calculus.md) is a negative log-likelihood. This chapter builds probability from counting outcomes up to measure theory and concentration inequalities. Every formula is checked by simulation or exact computation, in Python and in Rust.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | Big idea, the rules | Reason with probabilities, conditional probabilities and Bayes' rule, and avoid the base-rate fallacy |
| L2 | + Random variables and distributions | Compute expectations, variances and covariances, and recognize the distributions ML uses and what each one models |
| L3 | + Several variables, limit theorems, Python | Work with joint and conditional distributions and the multivariate Gaussian, sample from any distribution, and size a Monte Carlo experiment with the 1/√n rule |
| L4 | + Theory, Rust | Use the measure-theoretic definitions, conditional expectation and modes of convergence; prove the law of large numbers and the central limit theorem; choose between gradient estimators; implement fast samplers |
| L5 | + Architecture | Make randomness reproducible across devices, sample efficiently in production, keep probabilities in log space, and check whether predicted probabilities can be trusted |
| L6 | + Research frontier | Use concentration inequalities (Chebyshev, Hoeffding, Bernstein, sub-Gaussian tails) and know where they lead: generalization bounds and high-dimensional probability |

Prerequisites: chapter [1.1](01-math-warm-up.md) (sets, sums, logarithms) for L1 and L2; chapters [1.3](03-linear-algebra-in-depth.md) and [1.4](04-calculus.md) (covariance matrices, integrals) for L3; chapter [1.6](06-automatic-differentiation.md) for the gradients of expectations in L4.

## [L1] The big idea

A probability is a number between 0 and 1 that measures how likely something is: 0 means it cannot happen, 1 means it is certain. There are two ways to read the number, and both are useful.

- **As a long-run frequency.** A fair die shows a six with probability 1/6 because, over many rolls, about one roll in six is a six. This reading fits things that can be repeated: rolls, coin flips, randomly drawn training examples.
- **As a degree of belief.** “There is a 70% chance of rain tomorrow” is about a single day that will happen once. The number expresses how confident we are, given what we know. This reading fits one-off questions: is this email spam, is this tumour malignant, which word comes next.

The same rules govern both readings, so the mathematics does not depend on which one you prefer. Machine learning uses both at once. A spam filter that outputs 0.93 is stating a belief about one email. The filter is trustworthy (*calibrated*, L5) if, among all the emails it scores at about 0.93, about 93% really are spam, which is a frequency.

The vocabulary is small. An *experiment* (rolling a die) has *outcomes* (1 to 6). The set of all outcomes is the *sample space*. An *event* is a set of outcomes we care about, such as “an even number” = {2, 4, 6}. A probability assigns each event a number so that three rules hold. Every probability is between 0 and 1. The whole sample space has probability 1. And probabilities of events that cannot happen together add up: P(1 or 2) = 1/6 + 1/6.

The frequency reading is not just a metaphor. It is a theorem, the *law of large numbers* (L3), and a simulation shows it at work. The average of n fair die rolls approaches the expected value 3.5. In the Python layer, 10 rolls gave an average of 3.0, 100 rolls 3.35, 1,000 rolls 3.496 and a million rolls 3.4987. The typical error shrinks like 1/√n: to get one more correct digit you need a hundred times more data. That single fact explains much of the cost of machine learning.

## [L1] The rules

A handful of rules cover almost every calculation. Here A and B are events, and the examples use one roll of a fair die.

| Rule | Formula | Example |
| --- | --- | --- |
| Complement (not) | P(not A) = 1 − P(A) | P(not a six) = 1 − 1/6 = 5/6 |
| Union (or) | P(A or B) = P(A) + P(B) − P(A and B) | P(even or at least 5) = 3/6 + 2/6 − 1/6 = 4/6 |
| Conditional (given) | P(A \| B) = P(A and B) / P(B) | P(six \| even) = (1/6) / (3/6) = 1/3 |
| Product (and) | P(A and B) = P(A \| B) P(B) | P(even and six) = 1/3 × 1/2 = 1/6 |
| Independence | A and B are independent when P(A and B) = P(A) P(B), equivalently P(A \| B) = P(A) | Two dice: P(both sixes) = 1/6 × 1/6 = 1/36 |
| Total probability | P(B) = P(B \| A) P(A) + P(B \| not A) P(not A) | Used in the example below |
| Bayes' rule | P(A \| B) = P(B \| A) P(A) / P(B) | Used in the example below |

The union rule subtracts P(A and B) because outcomes in both events would otherwise be counted twice. The conditional rule shrinks the sample space to B: knowing the roll is even leaves three outcomes, one of which is a six.

### Bayes' rule and the base-rate fallacy

Bayes' rule turns a probability around: from P(evidence | cause), which is easy to measure, to P(cause | evidence), which is what we want. Its most famous use shows how easily intuition fails. A condition affects 1% of people. A test detects it 90% of the time (its *sensitivity*) but also flags 9% of healthy people (its *false-positive rate*). You test positive. How likely is it that you have the condition?

Most people answer about 90%. The right answer is about 9%. The clearest way to see why is to count people rather than multiply probabilities:

![Only 90 of 981 positive tests come from sick people: 9.2%. Bayes' rule as natural frequencies · numbers from the chapter's worked example](images/07-1-only-90-of-981-positive-tests.png)

*Bayes' rule as natural frequencies · numbers from the chapter's worked example*

In formulas, with D for the condition and + for a positive test:

```math
P(D \mid +) = \frac{P(+ \mid D)\,P(D)}{P(+ \mid D)\,P(D) + P(+ \mid \text{not } D)\,P(\text{not } D)} = \frac{0.9 \times 0.01}{0.9 \times 0.01 + 0.09 \times 0.99} = 0.0917
```

A simulation of a million people in the Python layer agrees: 97,882 tested positive, 8,978 of them sick, a fraction of 0.0917. The test is not bad; the condition is rare. Healthy people outnumber sick ones 99 to 1, so even a small false-positive rate produces many more false alarms than true detections. Ignoring the prior P(D) is the *base-rate fallacy*.

The same arithmetic governs every classifier trained for a rare class: fraud, defects, disease, intrusions. A fraud model can be 99% accurate by never flagging anything, and the fraction of its alerts that are real (its *precision*) depends on how rare fraud is as much as on the model. The series returns to this when it covers model evaluation. Bayes' rule is also the foundation of a whole branch of ML. In Bayesian inference (chapter [1.8](08-statistics-and-inference.md)), the prior P(D) becomes a distribution over model parameters, the test result becomes the data, and the posterior is what the data teach us.

## [L2] Random variables and distributions

A *random variable* is a number determined by the outcome of an experiment: the sum of two dice, 1 if an email is spam and 0 if not, the height of a randomly chosen person. Its *distribution* says how likely each value is.

- A **discrete** variable takes separate values. Its *probability mass function* (PMF) p(x) = P(X = x) gives the probability of each value, and these add up to 1.
- A **continuous** variable takes values in an interval. Any single value has probability 0, so it is described by a *probability density function* (PDF) f(x), and probabilities are areas under it: P(a ≤ X ≤ b) = ∫ₐᵇ f(x) dx. A density can exceed 1. It is probability per unit length, not a probability.
- Both kinds have a *cumulative distribution function* (CDF) F(x) = P(X ≤ x), which rises from 0 to 1.

### Expectation and variance

The *expectation* or mean is the probability-weighted average of the values, and the *variance* measures the spread around it:

```math
\mathbb{E}[X] = \sum_x x\,p(x) \;\text{ or }\; \int x\,f(x)\,dx, \qquad \mathop{\mathrm{Var}}(X) = \mathbb{E}\big[(X - \mathbb{E}X)^2\big] = \mathbb{E}[X^2] - (\mathbb{E}X)^2
```

The standard deviation σ = √Var(X) is in the same units as X. Four properties do most of the work:

- **Linearity of expectation**: E\[aX + bY\] = aE\[X\] + bE\[Y\], always, even when X and Y are dependent. The expected number of correct predictions on a test set is just the sum of the per-example probabilities of being correct.
- **Scaling**: Var(aX + b) = a² Var(X). Shifting changes nothing; scaling by a scales the spread by |a|.
- **Sums**: Var(X + Y) = Var(X) + Var(Y) + 2 Cov(X, Y). For independent variables the covariance is 0 and variances add, so the average of n independent copies has variance σ²/n. That is the 1/√n of the L1 layer.
- **Functions**: in general E\[g(X)\] ≠ g(E\[X\]). For convex g, Jensen's inequality (L4) says E\[g(X)\] ≥ g(E\[X\]).

### Covariance and correlation

The *covariance* Cov(X, Y) = E\[(X − EX)(Y − EY)\] is positive when X and Y tend to be above their means together. Dividing by both standard deviations gives the *correlation* ρ = Cov(X, Y)/(σₓσᵧ), which always lies between −1 and 1. That is the Cauchy–Schwarz inequality of chapter [1.2](02-vectors-and-matrices.md), because covariance is an inner product on centred variables. For y = 2x + noise, with x and the noise standard normal, the simulation gives a covariance of 1.9995 (exact 2) and a correlation of 0.8944 (exact 2/√5).

Correlation only measures *linear* association. For z = x² the simulated correlation is −0.0016, essentially zero, yet z is completely determined by x: among draws with |x| > 2 the average of z is 5.74, against 1.00 overall. Independence implies zero correlation, but zero correlation does not imply independence.

### The distributions machine learning uses

| Distribution | Values | PMF or PDF | Mean | Variance | Where it appears in ML |
| --- | --- | --- | --- | --- | --- |
| Bernoulli(p) | 0 or 1 | pˣ(1 − p)¹⁻ˣ | p | p(1 − p) | Binary labels; the output of logistic regression; dropout masks |
| Categorical(p₁, …, pₖ) | 1, …, k | pₓ | — | — | Class labels; the output of a softmax; sampling the next token |
| Binomial(n, p) | 0, …, n | C(n, x) pˣ(1 − p)ⁿ⁻ˣ | np | np(1 − p) | Number of correct answers among n test items, hence the uncertainty of an accuracy estimate |
| Poisson(λ) | 0, 1, 2, … | λˣe⁻λ / x! | λ | λ | Counts: clicks, arrivals, word occurrences |
| Uniform(a, b) | \[a, b\] | 1/(b − a) | (a + b)/2 | (b − a)²/12 | Initialization; the raw material every sampler starts from |
| Normal(μ, σ²) | ℝ | e^(−(x − μ)²/(2σ²)) / (σ√(2π)) | μ | σ² | Noise models (squared error is a Gaussian likelihood); weight initialization; latent variables |
| Exponential(λ) | \[0, ∞) | λe⁻λˣ | 1/λ | 1/λ² | Waiting times; request latencies; survival times |

The Python layer draws a million samples from six of these and compares sample moments with the formulas. All agree to about three decimals: for example 2.0987 against 2.1 for the variance of Binomial(10, 0.3), and 0.2508 against 0.25 for that of Exponential(2). The normal distribution is in the table for a reason that goes beyond convenience. The central limit theorem (L3) makes it the distribution of sums and averages of almost anything.

## [L3] Several variables at once

### Joint, marginal and conditional distributions

Two random variables X and Y have a *joint* distribution p(x, y). Summing (or integrating) out one variable gives the *marginal* of the other, and dividing the joint by a marginal gives a *conditional*:

```math
p(x) = \sum_y p(x, y), \qquad p(y \mid x) = \frac{p(x, y)}{p(x)}, \qquad p(x_1, \dots, x_n) = \prod_{i=1}^{n} p(x_i \mid x_1, \dots, x_{i-1})
```

The third identity, the *chain rule of probability*, holds for any distribution. It is exactly how an autoregressive language model works. The model learns p(next token | previous tokens), and the probability of a whole text is the product of those conditionals, so its log-probability is a sum. X and Y are independent when p(x, y) = p(x) p(y). They are *conditionally independent* given Z when p(x, y | z) = p(x | z) p(y | z). Assuming conditional independence of the features given the class is what makes naive Bayes classifiers tractable, and graphical models are built from such assumptions.

### The multivariate Gaussian

A random vector **x** ∈ ℝᵈ is Gaussian with mean **μ** and covariance matrix Σ when

```math
p(\mathbf{x}) = \frac{1}{\sqrt{(2\pi)^d \det \Sigma}} \exp\!\Big(-\tfrac12 (\mathbf{x} - \boldsymbol{\mu})^\top \Sigma^{-1} (\mathbf{x} - \boldsymbol{\mu})\Big)
```

The covariance matrix is symmetric and positive semidefinite (chapter [1.3](03-linear-algebra-in-depth.md)). The density's contours are ellipses whose axes point along the eigenvectors of Σ, with half-lengths proportional to the square roots of the eigenvalues. The family is closed under the operations ML performs constantly:

- **Affine maps**: if **x** \~ N(**μ**, Σ) then A**x** + **b** \~ N(A**μ** + **b**, AΣAᵀ). So to *sample*, factor Σ = LLᵀ (Cholesky), draw **z** with independent standard normal entries and set **x** = **μ** + L**z**.
- **Marginals**: any subset of the coordinates is Gaussian, with the corresponding entries of **μ** and block of Σ.
- **Conditionals**: splitting **x** into blocks 1 and 2, the distribution of **x**₁ given **x**₂ is Gaussian with

```math
\boldsymbol{\mu}_{1\mid 2} = \boldsymbol{\mu}_1 + \Sigma_{12}\Sigma_{22}^{-1}(\mathbf{x}_2 - \boldsymbol{\mu}_2), \qquad \Sigma_{1\mid 2} = \Sigma_{11} - \Sigma_{12}\Sigma_{22}^{-1}\Sigma_{21}
```

The conditional covariance is a Schur complement. It does not depend on the observed value, and it is never larger than the unconditional one: observing something never increases uncertainty about a Gaussian. These two formulas are the whole engine of Gaussian processes and Kalman filters.

The Python layer checks all of this for **μ** = (1, −1) and Σ = \[\[2, 1.2\], \[1.2, 1\]\]. The Cholesky factor is L = \[\[1.4142, 0\], \[0.8485, 0.5292\]\], and four million samples x = μ + Lz have sample covariance \[\[2.0011, 1.2001\], \[1.2001, 0.9996\]\]. Given X₂ = 0, the formulas predict mean 1 + 1.2 × 1 = 2.2 and variance 2 − 1.44 = 0.56 for X₁. The 38,479 samples with |X₂| < 0.02 have mean 2.2023 and variance 0.5610.

### Change of variables

If Y = g(X) for an invertible, differentiable g, densities transform with the Jacobian determinant of chapter [1.5](05-matrix-calculus.md):

```math
p_Y(\mathbf{y}) = p_X\big(g^{-1}(\mathbf{y})\big)\,\big|\det J_{g^{-1}}(\mathbf{y})\big| \qquad\Longleftrightarrow\qquad \log p_Y(\mathbf{y}) = \log p_X(\mathbf{x}) - \log\big|\det J_g(\mathbf{x})\big|
```

The determinant accounts for how g stretches or squeezes volume: where g spreads values out, the density must fall. *Normalizing flows* are generative models built entirely on the right-hand identity. They chain invertible layers whose Jacobian determinants are cheap to compute, so the exact log-likelihood of any data point is available.

### Sampling from any distribution

Every sampler starts from uniform random numbers. The *inverse-CDF method* says that if U is uniform on (0, 1) and F is a CDF, then F⁻¹(U) has distribution F, because P(F⁻¹(U) ≤ x) = P(U ≤ F(x)) = F(x). For the exponential distribution, F⁻¹(u) = −ln(1 − u)/λ. The normal CDF has no closed-form inverse, so the *Box–Muller transform* uses two uniforms instead: √(−2 ln U₁) cos(2πU₂) is standard normal. The Python layer builds both from uniforms and compares a million draws with the exact CDFs. The Kolmogorov–Smirnov statistics are 0.00097 and 0.00125, with p-values 0.31 and 0.09: no detectable difference. A categorical distribution over k classes is sampled by finding where U falls in the cumulative sums, which takes O(log k) with binary search. The alias method of the Rust layer does it in O(1) after an O(k) setup, which matters when sampling millions of tokens from a 100,000-word vocabulary.

## [L3] Limit theorems

Two theorems explain why averages are so reliable and why the normal distribution appears everywhere. Let X₁, X₂, … be independent draws from the same distribution, with mean μ and variance σ², and let X̄ₙ be the average of the first n.

**The law of large numbers.** X̄ₙ converges to μ as n grows. Chebyshev's inequality gives a quantitative version: since Var(X̄ₙ) = σ²/n,

```math
P\big(|\bar X_n - \mu| \ge \varepsilon\big) \le \frac{\sigma^2}{n\,\varepsilon^2}
```

so the chance of an error larger than any fixed ε vanishes. The die experiment of the L1 layer is this theorem at work.

**The central limit theorem.** The law of large numbers says the error goes to zero; the CLT says what shape it has on the way. For *any* distribution with finite variance,

```math
\frac{\sqrt{n}\,(\bar X_n - \mu)}{\sigma} \;\xrightarrow{\;d\;}\; N(0, 1)
```

The exponential distribution is strongly skewed, yet averages of a few dozen draws already look normal:

![Averages of 30 skewed draws are already close to normal. ch1_7_probability.py, section 7 · ch1_7_clt_hist.csv · bins of width 0.2](images/07-2-averages-of-30-skewed-draws-are.png)

*ch1\_7\_probability.py, section 7 · ch1\_7\_clt\_hist.csv · bins of width 0.2*

The skewness of the standardized mean falls like 2/√n. The simulation gives 2.0158, 0.8778 and 0.3638 for n = 1, 5 and 30, against 2, 0.894 and 0.365 exactly. The Kolmogorov–Smirnov distance to the normal falls from 0.159 to 0.025. The Berry–Esseen theorem (L4) says that this distance shrinks like 1/√n in general.

### What the theorems buy in practice

- **Confidence intervals.** By the CLT, X̄ₙ ± 1.96 σ/√n contains μ about 95% of the time. A classifier that is right on 90% of 10,000 test examples has standard error √(0.9 × 0.1 / 10,000) = 0.003. Its true accuracy is therefore 90% ± 0.6 points, and a difference of 0.3 points between two models on that test set means nothing.
- **Monte Carlo integration.** Any expectation can be estimated by averaging samples, with error σ/√n *whatever the dimension*. Estimating π from the fraction of random points that fall inside a quarter circle, the Python layer measures a root-mean-square error of 0.173 with 100 points and 0.00168 with a million, against the predicted √(π(4 − π)/n) = 0.164 and 0.00164. Each extra correct digit costs 100 times more samples. This is the same arithmetic behind stochastic gradient descent, whose mini-batch gradient is a Monte Carlo estimate of the full gradient.
- **A warning about heavy tails.** Both theorems need assumptions. Without a finite mean, as for the Cauchy distribution, the average of n draws is exactly as spread out as a single draw and never settles. With a finite mean but infinite variance, the law of large numbers holds but the CLT does not. Heavy-tailed quantities (incomes, file sizes, the norms of some gradients) deserve robust statistics such as medians and trimmed means.

## [L3] Python: every result, checked

Each numbered section of the script checks one result of the chapter, either by simulation with NumPy's random generator or by exact computation with SciPy. The generator is seeded, so every run prints the same numbers. The script takes about seven seconds and also writes the histogram data used by the central-limit chart.

```python
"""Chapter 1.7 Probability: every result in the chapter, checked by simulation or exact computation.

Run:  python3 ch1_7_probability.py
Tested with Python 3.15.2, NumPy 2.5.5 and SciPy 1.18.1.
"""
import math

import numpy as np
from scipy import stats

rng = np.random.default_rng(7)

# --- 1. Bayes' rule: a test for a rare condition ----------------------------------------
prevalence, sensitivity, false_pos = 0.01, 0.90, 0.09
p_pos = sensitivity * prevalence + false_pos * (1 - prevalence)
posterior = sensitivity * prevalence / p_pos
n_people = 1_000_000
sick = rng.random(n_people) < prevalence
positive = np.where(sick, rng.random(n_people) < sensitivity, rng.random(n_people) < false_pos)
print("1. Bayes: prevalence 1%, sensitivity 90%, false-positive rate 9%")
print(f"   P(positive) = {p_pos:.4f}, P(sick | positive) = {posterior:.4f}")
print(f"   simulated with {n_people:,} people: {positive.sum():,} positives, "
      f"{(sick & positive).sum():,} of them sick -> {(sick & positive).sum() / positive.sum():.4f}")

# --- 2. Law of large numbers: the running mean of die rolls --------------------------
rolls = rng.integers(1, 7, size=1_000_000)
sigma = math.sqrt(35 / 12)
print("\n2. Law of large numbers: mean of n fair die rolls (expected value 3.5)")
print("          n   sample mean   |error|   sigma/sqrt(n)")
for n in [10, 100, 1_000, 10_000, 100_000, 1_000_000]:
    m = rolls[:n].mean()
    print(f"   {n:9,d}   {m:11.4f}   {abs(m - 3.5):7.4f}   {sigma / math.sqrt(n):13.4f}")

# --- 3. The common distributions: sample moments against theory -----------------------
N = 1_000_000
dists = [
    ("Bernoulli(0.3)", rng.binomial(1, 0.3, N), stats.bernoulli(0.3)),
    ("Binomial(10, 0.3)", rng.binomial(10, 0.3, N), stats.binom(10, 0.3)),
    ("Poisson(4)", rng.poisson(4, N), stats.poisson(4)),
    ("Uniform(0, 1)", rng.random(N), stats.uniform(0, 1)),
    ("Normal(2, 1.5^2)", rng.normal(2, 1.5, N), stats.norm(2, 1.5)),
    ("Exponential(rate 2)", rng.exponential(1 / 2, N), stats.expon(scale=1 / 2)),
]
print("\n3. Sample mean and variance of 1,000,000 draws against the formulas")
print("   distribution            mean (sample / exact)    variance (sample / exact)")
for name, x, d in dists:
    mean, var = d.stats(moments="mv")
    print(f"   {name:<22} {x.mean():9.4f} / {float(mean):<9.4f}   {x.var():9.4f} / {float(var):.4f}")

# --- 4. Covariance and correlation; uncorrelated is not independent -------------------
x = rng.normal(size=N)
y = 2 * x + rng.normal(size=N)
z = x**2
print("\n4. Covariance and correlation")
print(f"   y = 2x + noise: cov(x, y) = {np.cov(x, y)[0, 1]:.4f} (exact 2), "
      f"corr = {np.corrcoef(x, y)[0, 1]:.4f} (exact 2/sqrt(5) = {2 / math.sqrt(5):.4f})")
print(f"   z = x^2: corr(x, z) = {np.corrcoef(x, z)[0, 1]:.4f}, yet z is a function of x; "
      f"E[z | |x| > 2] = {z[np.abs(x) > 2].mean():.2f} vs E[z] = {z.mean():.2f}")

# --- 5. The multivariate Gaussian: sampling, covariance, conditioning -------------------
mu = np.array([1.0, -1.0])
Sigma = np.array([[2.0, 1.2], [1.2, 1.0]])
Lc = np.linalg.cholesky(Sigma)
X = mu + rng.normal(size=(4 * N, 2)) @ Lc.T              # x = mu + L z with z ~ N(0, I)
cond_mean = mu[0] + Sigma[0, 1] / Sigma[1, 1] * (0.0 - mu[1])
cond_var = Sigma[0, 0] - Sigma[0, 1] ** 2 / Sigma[1, 1]
near = np.abs(X[:, 1]) < 0.02
print("\n5. Multivariate Gaussian, mu = (1, -1), Sigma = [[2, 1.2], [1.2, 1]]")
print(f"   Cholesky factor L = {np.round(Lc, 4).tolist()}")
print(f"   sample mean {np.round(X.mean(axis=0), 4)}, sample covariance {np.round(np.cov(X.T), 4).tolist()}")
print(f"   X1 given X2 = 0: formula mean {cond_mean:.4f}, variance {cond_var:.4f}; "
      f"simulated ({near.sum():,} draws with |X2| < 0.02) mean {X[near, 0].mean():.4f}, "
      f"variance {X[near, 0].var():.4f}")

# --- 6. Sampling from scratch: inverse CDF and Box-Muller ------------------------------
U = rng.random(N)
expo = -np.log1p(-U) / 2.0                               # inverse CDF of Exponential(rate 2)
U1, U2 = rng.random(N), rng.random(N)
bm = np.sqrt(-2 * np.log1p(-U1)) * np.cos(2 * np.pi * U2)  # Box-Muller
ks_e = stats.kstest(expo, stats.expon(scale=0.5).cdf)
ks_n = stats.kstest(bm, stats.norm.cdf)
print("\n6. Samplers built from uniforms, against the exact CDFs (Kolmogorov-Smirnov)")
print(f"   inverse CDF, Exponential(2): KS statistic {ks_e.statistic:.5f}, p-value {ks_e.pvalue:.3f}")
print(f"   Box-Muller, Normal(0, 1):     KS statistic {ks_n.statistic:.5f}, p-value {ks_n.pvalue:.3f}")

# --- 7. Central limit theorem: standardized means of exponential draws -----------------
reps = 200_000
edges = np.linspace(-3, 4, 36)
centres = (edges[:-1] + edges[1:]) / 2
print("\n7. Central limit theorem: standardized mean of n Exponential(1) draws, 200,000 repetitions")
print("    n   skewness (sample / exact 2/sqrt(n))   KS distance to N(0, 1)")
clt_rows = []
for n in [1, 2, 5, 30]:
    means = rng.exponential(1.0, size=(reps, n)).mean(axis=1)
    zs = (means - 1.0) * math.sqrt(n)
    ks = stats.kstest(zs, stats.norm.cdf).statistic
    print(f"   {n:2d}   {stats.skew(zs):9.4f} / {2 / math.sqrt(n):.4f}{'':20s}{ks:.4f}")
    if n in (1, 5, 30):
        dens, _ = np.histogram(zs, bins=edges, density=True)
        clt_rows += [(n, round(float(c), 2), round(float(dv), 4)) for c, dv in zip(centres, dens)]
with open("ch1_7_clt_hist.csv", "w") as fh:                # rows for the chapter's chart
    fh.write("n,z,density\n")
    fh.writelines(f"{n},{c},{dv}\n" for n, c, dv in clt_rows)
print(f"   (histogram rows written to ch1_7_clt_hist.csv: {len(clt_rows)} rows, bins of width {edges[1] - edges[0]:.1f})")

# --- 8. Monte Carlo error falls like 1/sqrt(n): estimating pi ---------------------------
print("\n8. Monte Carlo estimate of pi from n random points, root-mean-square error over 200 runs")
print("          n   RMSE        theory sqrt(pi (4 - pi) / n)")
for n in [100, 1_000, 10_000, 100_000, 1_000_000]:
    est = np.array([4 * np.mean(np.sum(rng.random((n, 2)) ** 2, axis=1) <= 1) for _ in range(200)])
    rmse = math.sqrt(np.mean((est - math.pi) ** 2))
    print(f"   {n:9,d}   {rmse:.5f}     {math.sqrt(math.pi * (4 - math.pi) / n):.5f}")

# --- 9. Gradients of expectations: reparameterization vs score function -----------------
theta = 1.5
eps = rng.normal(size=N)
xs = theta + eps                                          # x ~ N(theta, 1)
g_reparam = 2 * xs                                        # d/dtheta f(theta + eps) with f(x) = x^2
g_score = xs**2 * (xs - theta)                            # f(x) d/dtheta log p(x; theta)
print("\n9. d/dtheta E[x^2] for x ~ N(theta, 1) at theta = 1.5 (exact 2 theta = 3)")
print(f"   reparameterization: mean {g_reparam.mean():.4f}, variance {g_reparam.var():.3f} (exact 4)")
print(f"   score function:     mean {g_score.mean():.4f}, variance {g_score.var():.3f} "
      f"(exact theta^4 + 14 theta^2 + 15 = {theta**4 + 14 * theta**2 + 15:.4f})")

# --- 10. Concentration: exact tail of a binomial mean against three bounds ---------------
p, n = 0.1, 100
var = p * (1 - p)
print(f"\n10. P(|mean - p| >= t) for the mean of n = {n} Bernoulli({p}) draws: exact vs bounds")
print("      t     exact       Chebyshev   Hoeffding   Bernstein")
conc_rows = []
for t in np.arange(0.02, 0.201, 0.02):
    hi = math.ceil(n * (p + t) - 1e-9)                    # S >= n (p + t)
    lo = math.floor(n * (p - t) + 1e-9)                   # S <= n (p - t)
    exact = stats.binom.sf(hi - 1, n, p) + (stats.binom.cdf(lo, n, p) if lo >= 0 else 0.0)
    cheb = min(1.0, var / (n * t**2))
    hoeff = min(1.0, 2 * math.exp(-2 * n * t**2))
    bern = min(1.0, 2 * math.exp(-n * t**2 / (2 * var + 2 * t / 3)))
    conc_rows.append((round(float(t), 2), exact, cheb, hoeff, bern))
    print(f"   {t:4.2f}   {exact:.3e}   {cheb:.3e}   {hoeff:.3e}   {bern:.3e}")

# --- 11. Probabilities in log space ----------------------------------------------------
probs = np.full(2000, 0.5)
print(f"\n11. product of 2,000 probabilities of 0.5: direct {np.prod(probs)}, "
      f"log-sum {np.sum(np.log(probs)):.2f} (= 2000 ln 0.5)")
```

Output:

```text
1. Bayes: prevalence 1%, sensitivity 90%, false-positive rate 9%
   P(positive) = 0.0981, P(sick | positive) = 0.0917
   simulated with 1,000,000 people: 97,882 positives, 8,978 of them sick -> 0.0917

2. Law of large numbers: mean of n fair die rolls (expected value 3.5)
          n   sample mean   |error|   sigma/sqrt(n)
          10        3.0000    0.5000          0.5401
         100        3.3500    0.1500          0.1708
       1,000        3.4960    0.0040          0.0540
      10,000        3.5111    0.0111          0.0171
     100,000        3.5009    0.0009          0.0054
   1,000,000        3.4987    0.0013          0.0017

3. Sample mean and variance of 1,000,000 draws against the formulas
   distribution            mean (sample / exact)    variance (sample / exact)
   Bernoulli(0.3)            0.2998 / 0.3000         0.2099 / 0.2100
   Binomial(10, 0.3)         2.9993 / 3.0000         2.0987 / 2.1000
   Poisson(4)                4.0010 / 4.0000         4.0049 / 4.0000
   Uniform(0, 1)             0.4998 / 0.5000         0.0834 / 0.0833
   Normal(2, 1.5^2)          2.0007 / 2.0000         2.2522 / 2.2500
   Exponential(rate 2)       0.5009 / 0.5000         0.2508 / 0.2500

4. Covariance and correlation
   y = 2x + noise: cov(x, y) = 1.9995 (exact 2), corr = 0.8944 (exact 2/sqrt(5) = 0.8944)
   z = x^2: corr(x, z) = -0.0016, yet z is a function of x; E[z | |x| > 2] = 5.74 vs E[z] = 1.00

5. Multivariate Gaussian, mu = (1, -1), Sigma = [[2, 1.2], [1.2, 1]]
   Cholesky factor L = [[1.4142, 0.0], [0.8485, 0.5292]]
   sample mean [ 1.     -1.0004], sample covariance [[2.0011, 1.2001], [1.2001, 0.9996]]
   X1 given X2 = 0: formula mean 2.2000, variance 0.5600; simulated (38,479 draws with |X2| < 0.02) mean 2.2023, variance 0.5610

6. Samplers built from uniforms, against the exact CDFs (Kolmogorov-Smirnov)
   inverse CDF, Exponential(2): KS statistic 0.00097, p-value 0.308
   Box-Muller, Normal(0, 1):     KS statistic 0.00125, p-value 0.087

7. Central limit theorem: standardized mean of n Exponential(1) draws, 200,000 repetitions
    n   skewness (sample / exact 2/sqrt(n))   KS distance to N(0, 1)
    1      2.0158 / 2.0000                    0.1587
    2      1.4171 / 1.4142                    0.0945
    5      0.8778 / 0.8944                    0.0591
   30      0.3638 / 0.3651                    0.0250
   (histogram rows written to ch1_7_clt_hist.csv: 105 rows, bins of width 0.2)

8. Monte Carlo estimate of pi from n random points, root-mean-square error over 200 runs
          n   RMSE        theory sqrt(pi (4 - pi) / n)
         100   0.17336     0.16422
       1,000   0.05293     0.05193
      10,000   0.01701     0.01642
     100,000   0.00498     0.00519
   1,000,000   0.00168     0.00164

9. d/dtheta E[x^2] for x ~ N(theta, 1) at theta = 1.5 (exact 2 theta = 3)
   reparameterization: mean 3.0018, variance 3.998 (exact 4)
   score function:     mean 2.9964, variance 51.175 (exact theta^4 + 14 theta^2 + 15 = 51.5625)

10. P(|mean - p| >= t) for the mean of n = 100 Bernoulli(0.1) draws: exact vs bounds
      t     exact       Chebyshev   Hoeffding   Bernstein
   0.02   6.178e-01   1.000e+00   1.000e+00   1.000e+00
   0.04   2.410e-01   5.625e-01   1.000e+00   9.222e-01
   0.06   6.360e-02   2.500e-01   9.735e-01   3.894e-01
   0.08   1.195e-02   1.406e-01   5.561e-01   1.288e-01
   0.10   2.005e-03   9.000e-02   2.707e-01   3.470e-02
   0.12   3.119e-04   6.250e-02   1.123e-01   7.865e-03
   0.14   3.964e-05   4.592e-02   3.968e-02   1.538e-03
   0.16   4.100e-06   3.516e-02   1.195e-02   2.647e-04
   0.18   3.481e-07   2.778e-02   3.068e-03   4.080e-05
   0.20   2.445e-08   2.250e-02   6.709e-04   5.713e-06

11. product of 2,000 probabilities of 0.5: direct 0.0, log-sum -1386.29 (= 2000 ln 0.5)
```

**Reading it.** Every simulated value lands within a few standard errors of its formula, and the standard error is itself predictable. For the die, the actual error tracks σ/√n from 0.54 at n = 10 down to 0.0017 at a million (the error at n = 1,000 happens to be unusually small, which chance allows). For π, the measured error matches √(π(4 − π)/n) at every n. Section 9 previews the L4 layer: two unbiased estimators of the same gradient, both averaging close to the exact 3, have variances of 4 and 51. Section 10 previews the L6 layer, and section 11 the L5 layer: 2,000 modest probabilities multiply to exactly 0.0 in float64, while their log-sum is a perfectly ordinary −1386.29.

## [L4] Theory: measure, projection, convergence and gradients

### Probability as measure

A *probability space* is a triple (Ω, ℱ, P). Here Ω is the sample space, and ℱ is a σ-algebra of events: it contains Ω and is closed under complements and countable unions. P is a measure on ℱ with P(Ω) = 1 that is *countably additive*: P(⋃ Aᵢ) = Σ P(Aᵢ) for disjoint events. The σ-algebra is not pedantry. On \[0, 1\] there is no way to assign a length to *every* subset that is translation invariant and countably additive (the Vitali construction), so one must restrict to the measurable sets.

A *random variable* is a measurable function X: Ω → ℝ, and its distribution is the pushforward measure Pₓ(B) = P(X⁻¹(B)). The expectation is the Lebesgue integral E\[X\] = ∫ X dP. That single definition covers sums, integrals and everything in between. A PMF and a PDF are both *densities* (Radon–Nikodym derivatives) of Pₓ, with respect to counting measure and Lebesgue measure respectively, which is why every formula holds in both versions. Mixed cases need the general view. The output of a ReLU applied to a Gaussian has a point mass at 0 and a density on (0, ∞), and neither a PMF nor a PDF alone describes it.

### Conditional expectation is a projection

For X with E\[X²\] < ∞ and a sub-σ-algebra 𝒢 (the information available, for example σ(Z), what can be computed from Z), the conditional expectation E\[X | 𝒢\] is the orthogonal projection of X onto the closed subspace of 𝒢-measurable variables in L²(Ω, ℱ, P). Equivalently, it is the 𝒢-measurable Y that minimizes E\[(X − Y)²\]. Three consequences matter constantly in ML:

- **What models learn.** Among all functions of the input, the one with the smallest mean squared error is E\[Y | X\]. A regression network trained with squared error is therefore estimating a conditional mean, and a classifier trained with cross-entropy is estimating conditional probabilities P(Y = k | X).
- **The tower property**: E\[E\[X | 𝒢\]\] = E\[X\], projecting twice onto nested subspaces.
- **The law of total variance**: Var(X) = E\[Var(X | 𝒢)\] + Var(E\[X | 𝒢\]). This is Pythagoras in L². The first term is noise that no model can remove (the *irreducible* or *aleatoric* error); the second is what a perfect model explains.

### Modes of convergence

| Mode | Definition | Implies | Example |
| --- | --- | --- | --- |
| Almost surely | P(Xₙ → X) = 1 | In probability | Strong law of large numbers |
| In Lᵖ | E\|Xₙ − X\|ᵖ → 0 | In probability | Mean-square convergence of an average, E(X̄ₙ − μ)² = σ²/n |
| In probability | P(\|Xₙ − X\| > ε) → 0 for every ε | In distribution | Weak law of large numbers |
| In distribution | P(Xₙ ≤ x) → P(X ≤ x) wherever the limit CDF is continuous | — | Central limit theorem |

None of the arrows reverses in general. The weak law follows from Chebyshev's inequality in one line, as shown in the L3 layer. The strong law needs more work: Etemadi's proof uses only pairwise independence and a finite mean, and the classical route assumes a finite fourth moment and uses the Borel–Cantelli lemma.

### Why the central limit theorem holds

The *characteristic function* φₓ(t) = E\[e^{itX}\] determines a distribution, and convergence of characteristic functions is equivalent to convergence in distribution (Lévy's continuity theorem). Take X with mean 0 and variance 1. By Taylor's theorem φₓ(t) = 1 − t²/2 + o(t²), and independence turns sums into products, so

```math
\varphi_{S_n/\sqrt{n}}(t) = \varphi_X\!\Big(\frac{t}{\sqrt n}\Big)^{n} = \Big(1 - \frac{t^2}{2n} + o\big(\tfrac1n\big)\Big)^{n} \longrightarrow e^{-t^2/2}
```

which is the characteristic function of N(0, 1). The *Berry–Esseen theorem* gives the rate: the CDF of the standardized mean differs from Φ by at most Cρ/(σ³√n) everywhere, where ρ = E|X − μ|³ and the best known constant C is below 0.48. For the exponential distribution, ρ = 12/e − 2 ≈ 2.41, so the bound at n = 30 is 0.21. The measured distance is 0.025: the 1/√n rate is right, but the bound is loose for this distribution.

### Jensen's inequality

For convex φ, φ(E\[X\]) ≤ E\[φ(X)\]: a convex function of an average is at most the average of the function. With φ = −log it gives log E\[X\] ≥ E\[log X\] for positive X. That is the step behind the evidence lower bound (ELBO) of variational inference and behind the non-negativity of the KL divergence (chapter [1.10](10-information-theory.md)).

### Gradients of expectations

Many objectives are gradients of expectations, ∇θ E\[f(x)\] with x drawn from a distribution pθ that depends on the parameters: the expected reward of a policy, the expected reconstruction error of a variational autoencoder. The derivative cannot simply be moved inside, because the distribution itself depends on θ. There are two standard estimators.

**The score-function estimator** (also called REINFORCE or the likelihood-ratio estimator) uses the identity ∇θ pθ = pθ ∇θ log pθ:

```math
\nabla_\theta\, \mathbb{E}_{p_\theta}[f(x)] = \int f(x)\, \nabla_\theta p_\theta(x)\, dx = \mathbb{E}_{p_\theta}\big[f(x)\, \nabla_\theta \log p_\theta(x)\big]
```

It needs only the log-density's gradient, so it works when f is not differentiable and when x is discrete, as with actions in reinforcement learning or tokens in language generation. Its variance is often large, which is why it is used with a *baseline*: subtracting a constant b from f leaves the mean unchanged, because E\[∇θ log pθ(x)\] = 0, and can cut the variance sharply.

**The reparameterization (pathwise) estimator** writes the sample as a differentiable function of θ and parameter-free noise, x = g(θ, ε), for example x = μ + σε with ε \~ N(0, 1). Then ∇θ E\[f(g(θ, ε))\] = E\[∇f(g(θ, ε)) ∂g/∂θ\], and ordinary autodiff (chapter [1.6](06-automatic-differentiation.md)) computes the integrand. It needs a differentiable f and a reparameterizable distribution, and it usually has far lower variance. This is the *reparameterization trick* that makes variational autoencoders trainable.

For f(x) = x² with x \~ N(θ, 1), both estimators average to the exact 2θ. With x = θ + ε, the pathwise sample is 2x, with variance exactly 4. The score-function sample is x²(x − θ) = (θ + ε)²ε. Its second moment is E\[(θ + ε)⁴ε²\] = θ⁴ + 18θ² + 15, using Eε² = 1, Eε⁴ = 3 and Eε⁶ = 15, so its variance is θ⁴ + 14θ² + 15 = 51.56 at θ = 1.5. The Python layer measures 3.998 and 51.175. For the same accuracy, the score-function estimator needs about 13 times as many samples here.

## [L4] Rust: a generator, samplers and stable statistics

The crate `prob` builds the random-number stack from the bottom, with no dependencies. The generator is xoshiro256\*\* (Blackman and Vigna), seeded through SplitMix64 so that nearby seeds give unrelated streams. On top of it sit the samplers of the L3 layer, two categorical samplers, and Welford's running mean and variance. Welford's summaries can be merged, which is how statistics are combined across data-parallel workers. Rust 1.100.1, edition 2024.

```rust
//! Chapter 1.7: random numbers from scratch.
//!
//! A xoshiro256** generator seeded through SplitMix64, samplers built on it (uniform,
//! normal, exponential, Poisson, and categorical by binary search or by the alias
//! method), and Welford's numerically stable running mean and variance, which can be
//! merged across workers.

use std::fmt;

/// SplitMix64: turns one 64-bit seed into a stream of well-mixed words (used to seed xoshiro).
fn splitmix64(state: &mut u64) -> u64 {
    *state = state.wrapping_add(0x9E37_79B9_7F4A_7C15);
    let mut z = *state;
    z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    z ^ (z >> 31)
}

/// xoshiro256** (Blackman and Vigna): fast, statistically strong, not cryptographic.
#[derive(Clone, Debug)]
pub struct Rng {
    s: [u64; 4],
}

impl Rng {
    pub fn seed(seed: u64) -> Self {
        let mut sm = seed;
        Rng {
            s: [
                splitmix64(&mut sm),
                splitmix64(&mut sm),
                splitmix64(&mut sm),
                splitmix64(&mut sm),
            ],
        }
    }

    /// A new generator seeded from this one, for handing to another worker. Overlap between the
    /// two streams is astronomically unlikely but not guaranteed; xoshiro's jump function would be.
    pub fn fork(&mut self) -> Self {
        Rng::seed(self.next_u64())
    }

    pub fn next_u64(&mut self) -> u64 {
        let result = self.s[1].wrapping_mul(5).rotate_left(7).wrapping_mul(9);
        let t = self.s[1] << 17;
        self.s[2] ^= self.s[0];
        self.s[3] ^= self.s[1];
        self.s[1] ^= self.s[2];
        self.s[0] ^= self.s[3];
        self.s[2] ^= t;
        self.s[3] = self.s[3].rotate_left(45);
        result
    }

    /// Uniform on [0, 1), using the top 53 bits (every representable multiple of 2^-53).
    pub fn uniform(&mut self) -> f64 {
        (self.next_u64() >> 11) as f64 * (1.0 / (1u64 << 53) as f64)
    }

    /// Standard normal by the Box-Muller transform.
    pub fn normal(&mut self) -> f64 {
        let u1 = 1.0 - self.uniform(); // in (0, 1], so the logarithm is finite
        let u2 = self.uniform();
        (-2.0 * u1.ln()).sqrt() * (2.0 * std::f64::consts::PI * u2).cos()
    }

    /// Exponential with the given rate, by the inverse CDF.
    pub fn exponential(&mut self, rate: f64) -> f64 {
        -(1.0 - self.uniform()).ln() / rate
    }

    /// Poisson by Knuth's method: count uniforms until their product drops below e^-mean.
    /// Takes about mean + 1 uniforms, so it suits small means.
    pub fn poisson(&mut self, mean: f64) -> u64 {
        let limit = (-mean).exp();
        let mut k = 0;
        let mut product = self.uniform();
        while product > limit {
            k += 1;
            product *= self.uniform();
        }
        k
    }
}

/// Why a list of weights cannot define a distribution.
#[derive(Debug, Clone, PartialEq)]
pub enum WeightError {
    Empty,
    NotFinite(usize),
    Negative(usize),
    ZeroTotal,
}

impl fmt::Display for WeightError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            WeightError::Empty => write!(f, "no weights given"),
            WeightError::NotFinite(i) => write!(f, "weight {i} is not finite"),
            WeightError::Negative(i) => write!(f, "weight {i} is negative"),
            WeightError::ZeroTotal => write!(f, "weights sum to zero"),
        }
    }
}

impl std::error::Error for WeightError {}

fn total_weight(weights: &[f64]) -> Result<f64, WeightError> {
    if weights.is_empty() {
        return Err(WeightError::Empty);
    }
    for (i, &w) in weights.iter().enumerate() {
        if !w.is_finite() {
            return Err(WeightError::NotFinite(i));
        }
        if w < 0.0 {
            return Err(WeightError::Negative(i));
        }
    }
    let total: f64 = weights.iter().sum();
    if total > 0.0 {
        Ok(total)
    } else {
        Err(WeightError::ZeroTotal)
    }
}

/// Categorical sampling by inverse CDF: O(k) setup, O(log k) per draw.
pub struct CumulativeTable {
    cdf: Vec<f64>,
}

impl CumulativeTable {
    pub fn new(weights: &[f64]) -> Result<Self, WeightError> {
        let total = total_weight(weights)?;
        let mut running = 0.0;
        let cdf = weights
            .iter()
            .map(|w| {
                running += w / total;
                running
            })
            .collect();
        Ok(CumulativeTable { cdf })
    }

    pub fn sample(&self, rng: &mut Rng) -> usize {
        let u = rng.uniform();
        self.cdf
            .partition_point(|&c| c <= u)
            .min(self.cdf.len() - 1)
    }
}

/// Categorical sampling by Walker's alias method (Vose's construction): O(k) setup, O(1) per draw.
/// Column i keeps outcome i with probability prob[i] and otherwise gives alias[i].
pub struct AliasTable {
    prob: Vec<f64>,
    alias: Vec<usize>,
}

impl AliasTable {
    pub fn new(weights: &[f64]) -> Result<Self, WeightError> {
        let total = total_weight(weights)?;
        let n = weights.len();
        let mut scaled: Vec<f64> = weights.iter().map(|w| w * n as f64 / total).collect();
        let (mut small, mut large): (Vec<usize>, Vec<usize>) =
            (0..n).partition(|&i| scaled[i] < 1.0);
        let mut prob = vec![1.0; n];
        let mut alias: Vec<usize> = (0..n).collect();
        // Pair one under-full column with one over-full outcome until one list runs out.
        // Anything left over is full up to rounding error and keeps probability 1.
        while let (Some(s), Some(&l)) = (small.pop(), large.last()) {
            prob[s] = scaled[s];
            alias[s] = l;
            scaled[l] -= 1.0 - scaled[s];
            if scaled[l] < 1.0 {
                large.pop();
                small.push(l);
            }
        }
        Ok(AliasTable { prob, alias })
    }

    pub fn sample(&self, rng: &mut Rng) -> usize {
        let n = self.prob.len();
        let u = rng.uniform() * n as f64;
        let i = (u as usize).min(n - 1);
        if u - (i as f64) < self.prob[i] {
            i
        } else {
            self.alias[i]
        }
    }
}

/// Running mean and variance by Welford's update; `merge` combines summaries from separate workers.
#[derive(Clone, Debug, Default)]
pub struct Welford {
    n: u64,
    mean: f64,
    m2: f64,
}

impl Welford {
    pub fn push(&mut self, x: f64) {
        self.n += 1;
        let delta = x - self.mean;
        self.mean += delta / self.n as f64;
        self.m2 += delta * (x - self.mean);
    }

    /// Chan, Golub and LeVeque's pairwise combination of two summaries.
    pub fn merge(&mut self, other: &Welford) {
        if other.n == 0 {
            return;
        }
        let n = self.n + other.n;
        let delta = other.mean - self.mean;
        self.mean += delta * other.n as f64 / n as f64;
        self.m2 += other.m2 + delta * delta * self.n as f64 * other.n as f64 / n as f64;
        self.n = n;
    }

    pub fn count(&self) -> u64 {
        self.n
    }

    pub fn mean(&self) -> f64 {
        self.mean
    }

    /// Variance with divisor n (the population variance of what was seen).
    pub fn variance(&self) -> f64 {
        if self.n == 0 {
            f64::NAN
        } else {
            self.m2 / self.n as f64
        }
    }
}
```

The alias method deserves a word. Scale the k weights so they average 1 and picture k columns of height 1. Each outcome with weight below 1 is topped up with probability mass from an outcome above 1, which is then recorded as that column's *alias*. Once every column holds at most two outcomes, a draw needs one uniform number: its integer part picks a column and its fractional part decides between the column's own outcome and its alias.

The five tests (in the [code bundle](code/)) check several things. The moments of the uniform, normal, exponential and Poisson samplers over a million draws must match. Both categorical samplers must pass a chi-square test against their weights. Empty, negative, non-finite and all-zero weights must be rejected with the right error. Welford's variance must stay exact for values near 10⁹ and merge exactly, and equal seeds must reproduce equal streams. All pass, and `cargo clippy` is clean. The example program measures the generator, samples tokens from a Zipf vocabulary and tests numerical stability:

```rust
//! Generator speed, alias method vs binary search on a Zipf vocabulary, and Welford vs the naive formula.
//! Run with: cargo run --release

use std::hint::black_box;
use std::time::Instant;

use prob::{AliasTable, CumulativeTable, Rng, Welford};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut rng = Rng::seed(2026);

    // 1. Raw speed of the generator.
    let n = 100_000_000;
    let start = Instant::now();
    let mut acc = 0u64;
    for _ in 0..n {
        acc ^= rng.next_u64();
    }
    black_box(acc);
    println!(
        "xoshiro256**: {:.2} ns per 64-bit word",
        start.elapsed().as_secs_f64() * 1e9 / n as f64
    );

    // 2. Sampling tokens from a Zipf distribution over a 100,000-word vocabulary.
    let k = 100_000;
    let weights: Vec<f64> = (1..=k).map(|r| 1.0 / r as f64).collect();
    let total: f64 = weights.iter().sum();
    let t0 = Instant::now();
    let cumulative = CumulativeTable::new(&weights)?;
    let t_build_cum = t0.elapsed().as_secs_f64();
    let t0 = Instant::now();
    let alias = AliasTable::new(&weights)?;
    let t_build_alias = t0.elapsed().as_secs_f64();
    let draws = 10_000_000;
    let mut counts_cum = vec![0u32; k];
    let mut counts_alias = vec![0u32; k];
    let t0 = Instant::now();
    for _ in 0..draws {
        counts_cum[cumulative.sample(&mut rng)] += 1;
    }
    let t_cum = t0.elapsed().as_secs_f64();
    let t0 = Instant::now();
    for _ in 0..draws {
        counts_alias[alias.sample(&mut rng)] += 1;
    }
    let t_alias = t0.elapsed().as_secs_f64();
    println!("\nZipf vocabulary of {k} words, {draws} draws each:");
    println!(
        "  binary search: setup {:6.2} ms, {:5.1} ns per draw",
        t_build_cum * 1e3,
        t_cum * 1e9 / draws as f64
    );
    println!(
        "  alias method:  setup {:6.2} ms, {:5.1} ns per draw",
        t_build_alias * 1e3,
        t_alias * 1e9 / draws as f64
    );
    println!("  rank   exact p    binary search   alias");
    for r in [0, 1, 2, 99, 9_999] {
        println!(
            "  {:5}   {:.6}   {:.6}        {:.6}",
            r + 1,
            weights[r] / total,
            counts_cum[r] as f64 / draws as f64,
            counts_alias[r] as f64 / draws as f64
        );
    }

    // 3. Variance of values near 1e9: the naive one-pass formula against Welford.
    let m = 1_000_000;
    let xs: Vec<f64> = (0..m).map(|_| 1e9 + rng.uniform()).collect();
    let (mut sum, mut sum_sq) = (0.0, 0.0);
    for &x in &xs {
        sum += x;
        sum_sq += x * x;
    }
    let naive = sum_sq / m as f64 - (sum / m as f64).powi(2);
    let mut whole = Welford::default();
    xs.iter().for_each(|&x| whole.push(x));
    let mut merged = Welford::default();
    for chunk in xs.chunks(m / 4) {
        let mut part = Welford::default();
        chunk.iter().for_each(|&x| part.push(x));
        merged.merge(&part);
    }
    println!(
        "\nvariance of 1e9 + Uniform(0, 1), {m} values (exact 1/12 = {:.6}):",
        1.0 / 12.0
    );
    println!("  naive E[x^2] - E[x]^2:      {naive:.6}");
    println!("  Welford, one pass:          {:.6}", whole.variance());
    println!("  Welford, 4 chunks merged:   {:.6}", merged.variance());
    Ok(())
}
```

Output:

```text
xoshiro256**: 0.97 ns per 64-bit word

Zipf vocabulary of 100000 words, 10000000 draws each:
  binary search: setup   0.45 ms,  26.4 ns per draw
  alias method:  setup   1.58 ms,   8.9 ns per draw
  rank   exact p    binary search   alias
      1   0.082712   0.082651        0.082678
      2   0.041356   0.041257        0.041291
      3   0.027571   0.027540        0.027554
    100   0.000827   0.000821        0.000846
  10000   0.000008   0.000008        0.000008

variance of 1e9 + Uniform(0, 1), 1000000 values (exact 1/12 = 0.083333):
  naive E[x^2] - E[x]^2:      -61312.000000
  Welford, one pass:          0.083486
  Welford, 4 chunks merged:   0.083486
```

Three lessons come out of this run. First, the generator costs about 1.0 ns per 64-bit word, so randomness is almost never the bottleneck; how it is consumed is. Second, the alias method's O(1) beat binary search's O(log k) here, but only since a compiler upgrade. Across four runs with Rust 1.100, binary search took 25 to 31 ns per draw and the alias method 8 to 14. With Rust 1.97, when this chapter was first written, the two were within noise of each other (34 to 47 ns against 28 to 45). With a Zipf distribution, most binary searches end among the first few cumulative entries, which stay in cache, while the alias method reads a random column of a 1.6 MB table, which often misses it, so the outcome depends on how well the compiler schedules those loads. Asymptotic complexity predicts operation counts, not memory traffic or code generation: measure before choosing, and measure again after upgrading. Third, the textbook formula E\[x²\] − E\[x\]² returned a variance of −61,312 for values near 10⁹ whose true variance is 1/12. Both terms are about 10¹⁸, where float64 resolves only steps of 128, so their difference is pure rounding noise (chapter [1.12](12-numerical-computing.md)). Welford's update and its merged version give 0.083486, about two standard errors from 1/12 for a million draws.

## [L5] Architecture and trade-offs

### Reproducible randomness at scale

A training run consumes randomness in many places: initialization, data order, augmentation, dropout masks, sampling during evaluation. It also has sources of nondeterminism that are not random at all. Floating-point addition is not associative, so a parallel reduction that adds in a different order, or GPU atomics that finish in a different order, give slightly different sums. Libraries may also pick different kernels from run to run. Two levels of reproducibility are worth separating. *Statistical* reproducibility means rerunning with new seeds gives results within the expected spread, and should always be checked by running several seeds. *Bitwise* reproducibility means the same seed gives identical numbers. It needs deterministic kernels and fixed reduction orders, and costs some speed.

Sequential generators such as the Mersenne Twister or this chapter's xoshiro256\*\* carry a state that every draw advances, which is awkward when thousands of workers draw at once. Three designs handle parallelism:

| Approach | How streams are made independent | Used in |
| --- | --- | --- |
| Jump-ahead | Advance a copy of the state by 2¹²⁸ steps per worker, so streams provably never overlap | xoshiro's jump functions |
| Seed spawning | Derive child seeds from a parent seed through a hash with good mixing | NumPy's `SeedSequence.spawn`; this chapter's `fork` |
| Counter-based generators | The n-th number is a keyed bijective hash of n, so any element can be computed directly, in any order, on any device | Philox and Threefry (Salmon and colleagues, 2011); cuRAND, PyTorch on GPUs, JAX |

JAX makes the counter-based design explicit. There is no global generator: every random function takes a key, and `jax.random.split` derives new keys. The same program then produces the same numbers regardless of how it is parallelized or compiled. Two practical rules follow. Save the generator state in every checkpoint along with the weights, so a resumed run continues exactly. And give every data-loading worker its own seed: forked worker processes inherit a copy of the parent's generator state, so unless each is reseeded they all produce the same “random” augmentations.

### Sampling in production

A language model produces logits **z** over its vocabulary at every step, and decoding is categorical sampling from a modified softmax:

- **Temperature** divides the logits, pᵢ ∝ exp(zᵢ/T). T → 0 gives greedy decoding, T = 1 the model's own distribution, and larger T a flatter, more varied one.
- **Top-k** keeps the k most likely tokens, and **nucleus (top-p) sampling** keeps the smallest set whose probabilities add up to p (Holtzman and colleagues, 2020). Both renormalize before sampling, cutting off the long tail of individually unlikely tokens that otherwise derails long generations.
- **The Gumbel-max trick** draws an exact categorical sample without any cumulative sum. Add independent Gumbel noise gᵢ = −log(−log Uᵢ) to each logit and take the argmax: P(argmaxᵢ (zᵢ + gᵢ) = j) = softmax(**z**)ⱼ. On a GPU this is one fused elementwise operation followed by a reduction, which is why it is popular for batched decoding.

The choice between the samplers of the Rust layer depends on how often the distribution changes. A distribution that changes at every step, like next-token probabilities, gets a fresh cumulative sum or a Gumbel-max pass. A fixed distribution sampled millions of times, such as word2vec's table for negative sampling or the mixture weights over training datasets, justifies an alias table's setup. As the Rust layer showed, though, measure before assuming which is faster.

### Keep probabilities in log space

The product of 2,000 probabilities of 0.5 is exactly 0.0 in float64, which is why every system works with log-probabilities and adds them. Three habits follow:

- Normalize with **log-sum-exp**, log Σ e^(aᵢ) = m + log Σ e^(aᵢ − m) with m = max aᵢ, never by exponentiating raw logits. Compute log-softmax directly rather than the log of a softmax.
- Keep probabilities close to 1 as **logits** or log-odds. In float32, 1 − 10⁻⁸ rounds to 1, so a model can never express that certainty as a probability, but it can as a logit of 18.4. This is why losses come as `BCEWithLogits` and `cross_entropy(logits, …)`.
- Use `log1p` and `expm1` for log(1 + x) and eˣ − 1 when x is small; the inverse-CDF samplers of the Python layer use `log1p` for that reason.

### Can the probabilities be trusted? Calibration

A model is *calibrated* if, among all predictions made with confidence about p, a fraction of about p are correct. The standard check is a reliability diagram: bin predictions by confidence and compare each bin's accuracy with its average confidence. The *expected calibration error* is the bin-size-weighted average gap. Guo and colleagues (2017) found that modern deep networks are often overconfident even when accurate. They also found a remarkably effective fix, *temperature scaling*: divide the logits by one scalar T fitted on validation data. Because dividing by T never changes the argmax, accuracy is untouched.

Calibration on the training distribution is not enough when class frequencies change at deployment. This is the base-rate effect of the L1 layer again. If a classifier was trained with class priors π(y) and deployed where they are π′(y), Bayes' rule gives the corrected posterior p′(y | x) ∝ p(y | x) π′(y)/π(y). A fraud model trained on a balanced sample and deployed on real traffic where fraud is 1 in 1,000 must be corrected this way, or its probabilities will overstate risk by orders of magnitude.

## [L6] Research frontier: concentration and high-dimensional probability

The central limit theorem describes the typical size of a fluctuation, about σ/√n, but it is an asymptotic statement and says nothing reliable about rare events at a fixed n. Learning theory, randomized algorithms and the analysis of high-dimensional data need non-asymptotic guarantees of the form “this deviation has probability at most …”. *Concentration inequalities* provide them.

### From Markov to exponential tails

Everything starts from Markov's inequality, P(X ≥ a) ≤ E\[X\]/a for X ≥ 0. Applied to (X − μ)² it gives Chebyshev's inequality, with a tail that decays only like 1/t². Applied to e^{λX} and optimized over λ, it gives the *Chernoff method*, P(X ≥ a) ≤ inf over λ > 0 of e^{−λa} E\[e^{λX}\], whose tails decay exponentially. For the mean of n independent variables with values in \[0, 1\], mean μ and variance σ², the method yields

```math
\text{Hoeffding: } P(|\bar X_n - \mu| \ge t) \le 2e^{-2nt^2} \qquad \text{Bernstein: } P(|\bar X_n - \mu| \ge t) \le 2\exp\!\Big(-\frac{n t^2}{2\sigma^2 + 2t/3}\Big)
```

Hoeffding's bound uses only the range, which implicitly assumes the worst-case variance 1/4. Bernstein's uses the actual variance, so it is far tighter for variables that rarely move, such as rare events. For the mean of 100 Bernoulli(0.1) draws, with σ² = 0.09, the exact binomial tail and the three bounds compare as follows:

![Bernstein comes closest to the exact tail; Chebyshev misses by six orders of magnitude at t = 0.2. ch1_7_probability.py, section 10 · exact tail from scipy.stats.binom · bounds capped at 1](images/07-3-bernstein-comes-closest-to-the-exact.png)

*ch1\_7\_probability.py, section 10 · exact tail from scipy.stats.binom · bounds capped at 1*

At t = 0.1, about 3.3 standard deviations of the mean, the exact probability is 0.0020. Bernstein's bound is 0.035, Chebyshev's 0.09 and Hoeffding's 0.27. At t = 0.2 the exact tail is 2.4 × 10⁻⁸ and Chebyshev still claims 0.0225, six orders of magnitude too high. All three are valid bounds; they differ in how much of the distribution they use. Polynomial tails come from knowing only a variance. Exponential tails come from bounded or light-tailed variables, and variance-sensitive exponential tails from knowing both.

### Sub-Gaussian and sub-exponential variables

A centred variable X is *sub-Gaussian* with parameter σ if E\[e^{λX}\] ≤ e^{λ²σ²/2} for every λ, which makes its tails at least as light as those of N(0, σ²): P(|X| ≥ t) ≤ 2e^{−t²/(2σ²)}. Bounded variables in \[a, b\] are sub-Gaussian with σ = (b − a)/2 (Hoeffding's lemma), and the parameters of independent sub-Gaussian variables add like variances. That is the whole proof of Hoeffding's inequality. Squares and products of Gaussians, such as the entries of XᵀX or a chi-square variable, are only *sub-exponential*. They obey Bernstein-type bounds with a Gaussian regime for small deviations and an exponential regime for large ones. One consequence explains a familiar trap: the expected maximum of n sub-Gaussian variables is at most σ√(2 ln n). Pick the best of many noisy estimates, such as validation scores in a large hyperparameter search or entries on a public leaderboard, and its score is biased upwards by about that much. Re-evaluate the winner on fresh data.

### Where concentration leads

- **Generalization.** For one fixed classifier, Hoeffding's inequality bounds how far its test error can be from its true error. For a finite set of N candidate classifiers, a union bound gives, with probability at least 1 − δ, |error − test error| ≤ √(ln(2N/δ)/(2n)) for all of them at once. The dependence on N is only logarithmic. With n = 10,000 and δ = 0.05 the margin is 0.0136 for one model and 0.0296 for a million. Infinite model classes replace ln N by complexity measures: VC dimension, Rademacher complexity, PAC-Bayes bounds. The learning-theory chapters of the series develop these.
- **Stability.** McDiarmid's bounded-differences inequality says that any function of n independent inputs that changes by at most cᵢ when input i changes concentrates around its mean. Applied to a learning algorithm whose output barely depends on any single training example, it yields generalization bounds that do not count models at all.
- **Random matrices.** Matrix versions of Bernstein's inequality (Tropp, 2015) bound the spectral norm of sums of random matrices. They underpin randomized SVD (chapter [1.3](03-linear-algebra-in-depth.md)), random features and sketching.
- **High dimensions.** Concentration makes high-dimensional space behave unexpectedly. A standard Gaussian vector in ℝᵈ lies, with overwhelming probability, in a thin shell of radius √d and width O(1). Two random vectors are nearly orthogonal. Lipschitz functions of many independent variables are nearly constant. Chapter [1.11](11-high-dimensional-geometry.md) builds on these facts, including the Johnson–Lindenstrauss lemma, which lets n points be projected to O(log n / ε²) dimensions while all distances are preserved within a factor 1 ± ε.
- **Dependent data.** Martingale versions (Azuma–Hoeffding, Freedman) extend the bounds to sequences where each step depends on the past, the setting of online learning and of the analysis of stochastic gradient descent.

## Summary

- A probability is a number in \[0, 1\] obeying three axioms. It can be read as a long-run frequency or as a degree of belief, and the same rules govern both.
- Conditional probability shrinks the sample space, and Bayes' rule inverts conditionals. Base rates dominate when the condition is rare: a 90%-sensitive test with 9% false positives gives only a 9.2% chance of disease at 1% prevalence. The same arithmetic governs the precision of every classifier for a rare class.
- Random variables have PMFs, PDFs and CDFs. Expectation is linear, variances of independent variables add, and correlation measures only linear association: z = x² has correlation −0.0016 with x.
- The multivariate Gaussian is closed under affine maps, marginals and conditioning; the conditional covariance is a Schur complement. Samples come from **μ** + L**z** with Σ = LLᵀ, from the inverse CDF, or from Box–Muller. Densities transform with the Jacobian determinant, the basis of normalizing flows.
- Averages converge to the mean (law of large numbers), and their fluctuations become normal with size σ/√n (central limit theorem). Monte Carlo error falls as 1/√n in any dimension, and 90% accuracy on 10,000 test examples is known to ±0.6 points.
- In measure-theoretic terms, expectation is a Lebesgue integral and conditional expectation is an L² projection. That is why models trained with squared error learn conditional means and those trained with cross-entropy learn conditional probabilities.
- Gradients of expectations come from the score-function estimator (general but noisy) or the reparameterization estimator (needs differentiability, far less noisy): variances of 51 against 4 in the worked example.
- In production, use counter-based generators or properly spawned seeds, save generator state, and reseed data workers. Sample with temperature, top-p or Gumbel-max, work in log space, and check calibration (temperature scaling) and prior shift. Measure samplers rather than trusting asymptotics, and never compute a variance as E\[x²\] − E\[x\]².
- Concentration inequalities give non-asymptotic tails: Chebyshev (polynomial), Hoeffding (exponential, range only) and Bernstein (exponential, variance-aware). With union bounds they become generalization bounds that grow only with the logarithm of the number of models.

## Cheat sheet

| Topic | Formula |
| --- | --- |
| Conditional probability | P(A \| B) = P(A and B) / P(B) |
| Bayes' rule | P(A \| B) = P(B \| A) P(A) / \[P(B \| A) P(A) + P(B \| not A) P(not A)\] |
| Expectation and variance | E\[aX + bY\] = aE\[X\] + bE\[Y\]; Var(X) = E\[X²\] − (E\[X\])²; Var(aX + b) = a² Var(X) |
| Sums | Var(X + Y) = Var(X) + Var(Y) + 2 Cov(X, Y) |
| Correlation | ρ = Cov(X, Y) / (σₓσᵧ), always in \[−1, 1\] |
| Gaussian sampling | **x** = **μ** + L**z**, Σ = LLᵀ, **z** \~ N(0, I) |
| Gaussian conditioning | X₁ given X₂ = **x**₂: mean **μ**₁ + Σ₁₂Σ₂₂⁻¹(**x**₂ − **μ**₂), covariance Σ₁₁ − Σ₁₂Σ₂₂⁻¹Σ₂₁ |
| Change of variables | log pᵧ(**y**) = log pₓ(**x**) − log \|det J\_g(**x**)\| for **y** = g(**x**) |
| Inverse CDF | X = F⁻¹(U), U \~ Uniform(0, 1); exponential: −ln(1 − U)/λ |
| Standard error | Mean: σ/√n; proportion: √(p(1 − p)/n); 95% interval: estimate ± 1.96 standard errors |
| Tail bounds, mean of n variables in \[0, 1\] | Chebyshev σ²/(nt²); Hoeffding 2e^(−2nt²); Bernstein 2exp(−nt²/(2σ² + 2t/3)) |
| Many models at once | \|error − test error\| ≤ √(ln(2N/δ)/(2n)) for all N, with probability 1 − δ |
| Gradient estimators | Score function: E\[f(x) ∇θ log pθ(x)\]; pathwise: E\[∇f(g(θ, ε)) ∂g/∂θ\] |
| Log space | log Σ e^(aᵢ) = m + log Σ e^(aᵢ − m), m = max aᵢ |
| Prior shift | p′(y \| x) ∝ p(y \| x) π′(y)/π(y) |

## Exercises

1. **L1.** Two fair dice are rolled. Find P(sum = 7), P(at least one six) and P(sum = 7 | at least one six).
2. **L1.** Redo the test example with a prevalence of 10% and the same test. What changes, and why?
3. **L2.** X \~ Binomial(20, 0.25). Find E\[X\], Var(X) and P(X = 0).
4. **L2.** Construct two dependent random variables with correlation exactly 0, other than the x² example, and explain what correlation misses.
5. **L3.** For the Gaussian of the L3 layer (**μ** = (1, −1), Σ = \[\[2, 1.2\], \[1.2, 1\]\]), find the distribution of X₂ given X₁ = 3 and check it by simulation.
6. **L3.** How many test examples are needed to estimate an accuracy near 95% to within ±0.5 percentage points with 95% confidence?
7. **L4.** Using the projection characterization, prove that E\[X | 𝒢\] minimizes E\[(X − Y)²\] over 𝒢-measurable Y, and derive the law of total variance.
8. **L4.** Add a constant baseline b to the score-function estimator of section 9 of the script. Find the b that minimizes the variance, and the variance it achieves.
9. **L4.** Implement the Gumbel-max trick with the Rust `Rng` and check with a chi-square test that it samples from softmax(**z**) for **z** = (2, 1, 0.1).
10. **L5.** A fraud classifier trained on a balanced 50/50 sample outputs 0.8 for a transaction. In deployment, 0.1% of transactions are fraudulent. What is the corrected probability?
11. **L6.** Using Hoeffding's inequality, how large must a test set be to guarantee |accuracy − true accuracy| ≤ 1% with probability 95% for one model? For 1,000 models at once?
12. **L6.** Show that the expected maximum of n independent N(0, σ²) variables is at most σ√(2 ln n).

**Answer sketches.** (1) 6/36 = 1/6; 11/36; 2/11, because of the 11 outcomes containing a six only (1, 6) and (6, 1) sum to 7. (2) P(sick | +) = 0.09/(0.09 + 0.081) = 0.526. A rarer condition means fewer true positives per false alarm; at 10% prevalence the two are comparable. (3) E\[X\] = 5, Var(X) = 3.75, P(X = 0) = 0.75²⁰ = 0.00317. (4) Take X uniform on {−1, 0, 1} and Y = 1 if X = 0, else 0. Then Cov(X, Y) = E\[XY\] − E\[X\]E\[Y\] = 0 − 0 = 0, yet Y is a function of X. Correlation only detects linear trends, and here the relationship is symmetric. (5) The mean is −1 + (1.2/2)(3 − 1) = 0.2 and the variance 1 − 1.2²/2 = 0.28. (6) n = 1.96² × 0.95 × 0.05 / 0.005² ≈ 7,300. (7) For any 𝒢-measurable Y, X − E\[X | 𝒢\] is orthogonal to E\[X | 𝒢\] − Y, so E\[(X − Y)²\] = E\[(X − E\[X | 𝒢\])²\] + E\[(E\[X | 𝒢\] − Y)²\] (Pythagoras). Taking Y = E\[X\] gives the law of total variance. (8) With score ε = x − θ, the variance of (x² − b)ε is minimized at b = E\[x²ε²\]/E\[ε²\] = θ² + 3 = 5.25. The variance falls from 51.56 to 60.5625 − 2(5.25)(5.25) + 5.25² − 9 = 24.0, which is still six times the pathwise estimator's 4. (9) Draw gᵢ = −ln(−ln Uᵢ) for each logit and take the argmax of zᵢ + gᵢ. Expected frequencies are softmax(2, 1, 0.1) = (0.659, 0.242, 0.099), and the chi-square statistic for 10⁶ draws should be below 13.8 (99.9%, 2 degrees of freedom). (10) p′ ∝ 0.8 × 0.001/0.5 for fraud and 0.2 × 0.999/0.5 for legitimate, so p′ = 0.0008/(0.0008 + 0.1998) ≈ 0.4%. (11) n ≥ ln(2/δ)/(2t²) = ln 40/0.0002 ≈ 18,445. For 1,000 models, ln(2,000/0.05)/0.0002 ≈ 52,983: about three times as many examples for a thousand times as many models. (12) For any λ > 0, E\[max\] ≤ (1/λ) log E\[e^(λ max)\] ≤ (1/λ) log(n e^(λ²σ²/2)) = (ln n)/λ + λσ²/2, using Jensen and then a sum over the n variables. Choosing λ = √(2 ln n)/σ gives σ√(2 ln n).

## Interview questions

**L1. Explain the base-rate fallacy with an example from machine learning.** A fraud detector catches 99% of fraud and wrongly flags 1% of legitimate transactions. If one transaction in 10,000 is fraudulent, then among a million transactions it flags 99 frauds and about 10,000 legitimate ones, so fewer than 1% of its alerts are fraud. Precision depends on prevalence, which is why rare-class problems are judged on precision and recall at the deployment base rate, not on accuracy.

**L2. What is the difference between independent and uncorrelated variables?** Independence means the joint distribution factorizes: knowing one variable tells you nothing about the other. Uncorrelated means only that the covariance is zero, so there is no *linear* trend. Independence implies zero correlation, but not conversely. X and X² for a symmetric X are uncorrelated yet perfectly dependent. For jointly Gaussian variables, and only in special cases like that, the two notions coincide.

**L3. How do you sample from a distribution when you only know its CDF? From a multivariate Gaussian?** Invert the CDF and apply it to a uniform draw, numerically if there is no closed form. For a Gaussian N(**μ**, Σ), compute a Cholesky factor Σ = LLᵀ, draw a vector **z** of independent standard normals, and return **μ** + L**z**. If Σ is only positive semidefinite, use an eigendecomposition instead.

**L3. Model A scores 85.2% and model B 85.6% on a 2,000-example test set. Is B better?** The standard error of each accuracy is √(0.85 × 0.15/2,000) ≈ 0.8 points, so a 0.4-point gap is well within noise. A paired comparison on the same examples, such as McNemar's test or a bootstrap of the per-example differences, is more sensitive. Training several seeds of each model shows whether the gap survives retraining noise as well.

**L4. What does a network trained with squared error estimate? With cross-entropy?** Squared error is minimized by the conditional mean E\[Y | X\], because conditional expectation is the L² projection onto functions of X. Cross-entropy is a proper scoring rule, minimized by the true conditional probabilities P(Y | X). Both statements hold for the best function in the model class, given enough data. Capacity and finite samples limit how close training gets.

**L4. Compare the reparameterization trick and REINFORCE.** Both estimate ∇θ E\[f(x)\] for x \~ pθ. REINFORCE multiplies f(x) by the score ∇θ log pθ(x). It works for discrete x and non-differentiable f, but its variance is high and it needs baselines. Reparameterization writes x = g(θ, ε) and differentiates through g and f. It needs continuous, reparameterizable distributions and differentiable f, but its variance is usually much lower. VAEs use reparameterization; policy gradients in reinforcement learning and RL fine-tuning of language models use the score-function form.

**L5. Two runs with the same seed give different results. What could cause it?** Unseeded sources: data-loader workers, augmentation libraries, Python's hash randomization. Non-deterministic GPU kernels and atomics. Parallel reductions in a different order. A different number of devices or a different batch split. Library or driver versions. Fixes: seed every generator and save generator states in checkpoints; enable deterministic algorithms and accept the speed cost; pin versions; and, above all, decide whether bitwise or statistical reproducibility is actually required.

**L5. What is calibration and how do you fix an overconfident classifier?** A classifier is calibrated if its confidence matches its accuracy: among predictions made at 80% confidence, 80% are right. Measure it with a reliability diagram and the expected calibration error on held-out data. Fix it with temperature scaling, which fits one scalar dividing the logits on a validation set, or with isotonic regression or Platt scaling. Recalibrate whenever the class balance in deployment differs from training.

**L6. When does Bernstein's inequality beat Hoeffding's?** When the variance is much smaller than the range would allow. Hoeffding uses only the range \[a, b\], effectively assuming the worst-case variance (b − a)²/4. Bernstein's exponent has σ² in the denominator, so for rare events or low-noise variables its bound is far tighter. For the mean of 100 Bernoulli(0.1) draws at t = 0.2, it gives 5.7 × 10⁻⁶ against Hoeffding's 6.7 × 10⁻⁴.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1–L3 | Joseph Blitzstein and Jessica Hwang, *Introduction to Probability*, 2nd edition (CRC Press, 2019), [free online](http://probabilitybook.net) | The best first course: intuition, stories and simulations, with Harvard's Stat 110 lectures alongside |
| L2–L3 | Marc Deisenroth, A. Aldo Faisal and Cheng Soon Ong, [Mathematics for Machine Learning](https://mml-book.github.io), chapter 6 | Probability and distributions in the notation of ML, with the multivariate Gaussian treated carefully |
| L4 | Rick Durrett, [Probability: Theory and Examples](https://sites.math.duke.edu/~rtd/PTE/pte.html), 5th edition (Cambridge, 2019) | The measure-theoretic course: laws of large numbers, CLT, martingales; the author posts a free version |
| L4 | Shakir Mohamed, Mihaela Rosca, Michael Figurnov and Andriy Mnih, [Monte Carlo Gradient Estimation in Machine Learning](https://arxiv.org/abs/1906.10652) (JMLR, 2020) | Score-function, pathwise and measure-valued gradient estimators compared in depth |
| L5 | John Salmon, Mark Moraes, Ron Dror and David Shaw, [Parallel Random Numbers: As Easy as 1, 2, 3](https://github.com/DEShawResearch/random123) (SC11) | The counter-based generators (Philox, Threefry) used by GPUs and JAX; the link is the Random123 library |
| L5 | Chuan Guo, Geoff Pleiss, Yu Sun and Kilian Weinberger, [On Calibration of Modern Neural Networks](https://arxiv.org/abs/1706.04599) (ICML, 2017) | Why accurate networks are overconfident, and temperature scaling as the fix |
| L6 | Roman Vershynin, [High-Dimensional Probability](https://www.math.uci.edu/~rvershyn/papers/HDP-book/HDP-book.html), 2nd edition (Cambridge), free online | Sub-Gaussian and sub-exponential variables, concentration, random matrices, applications to data science |

---

[Contents](../README.md) · [Part I](README.md) · [← 1.6 Automatic differentiation](06-automatic-differentiation.md) · [1.8 Statistics and inference →](08-statistics-and-inference.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
