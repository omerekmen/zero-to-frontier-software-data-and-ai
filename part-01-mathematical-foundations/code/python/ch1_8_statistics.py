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
