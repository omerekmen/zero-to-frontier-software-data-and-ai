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
