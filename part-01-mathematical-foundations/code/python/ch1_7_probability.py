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
