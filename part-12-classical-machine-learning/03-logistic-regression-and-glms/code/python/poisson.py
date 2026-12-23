"""A generalized linear model for counts: Poisson regression by IRLS, then a check for
overdispersion and the negative binomial alternative.

Data: RAND Health Insurance Experiment (statsmodels' randhie), 20,190 person-years.
Target: mdvis, the number of outpatient visits to a doctor in the year.
"""

import numpy as np
import statsmodels.api as sm
from sklearn.linear_model import PoissonRegressor

FEATURES = [
    "lncoins",
    "idp",
    "lpi",
    "fmde",
    "physlm",
    "disea",
    "hlthg",
    "hlthf",
    "hlthp",
]


def fit_poisson_irls(
    X: np.ndarray, y: np.ndarray, tol: float = 1e-10
) -> tuple[np.ndarray, int]:
    """IRLS for the log link: weights mu, working response eta + (y - mu) / mu."""
    w = np.zeros(X.shape[1])
    w[0] = np.log(y.mean())  # start at the intercept-only fit
    for it in range(1, 101):
        eta = X @ w
        mu = np.exp(eta)
        z = eta + (y - mu) / mu
        w_new = np.linalg.solve(X.T @ (X * mu[:, None]), X.T @ (mu * z))
        if np.max(np.abs(w_new - w)) < tol:
            return w_new, it
        w = w_new
    raise RuntimeError("IRLS did not converge")


df = sm.datasets.randhie.load_pandas().data
y = df["mdvis"].to_numpy(dtype=float)
F = df[FEATURES].to_numpy(dtype=float)
X = np.column_stack([np.ones(len(y)), F])
n, d = X.shape
print(
    f"{n} person-years; visits: mean {y.mean():.3f}, variance {y.var():.3f}, zeros {np.mean(y == 0):.1%}"
)

w, iters = fit_poisson_irls(X, y)
print(f"\nPoisson IRLS: {iters} iterations")
glm = sm.GLM(y, X, family=sm.families.Poisson()).fit(tol=1e-12)
skp = PoissonRegressor(alpha=0.0, solver="newton-cholesky", tol=1e-12).fit(F, y)
w_sk = np.concatenate([[skp.intercept_], skp.coef_])
print(f"max |ours - statsmodels GLM| = {np.max(np.abs(w - glm.params)):.1e}")
print(
    f"max |ours - scikit-learn PoissonRegressor(alpha=0)| = {np.max(np.abs(w - w_sk)):.1e}"
)

mu = np.exp(X @ w)
pearson = float(np.sum((y - mu) ** 2 / mu))
dev = float(
    2 * np.sum(np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0.0) - (y - mu))
)
phi = pearson / (n - d)
print(f"sum of fitted means {mu.sum():.1f} = total visits {y.sum():.0f}")
print(
    f"deviance {dev:.1f} on {n - d} degrees of freedom (statsmodels: {glm.deviance:.1f})"
)
print(
    f"Pearson dispersion = chi2 / (n - p) = {phi:.2f}  (1 if the Poisson variance were right)"
)

se_model = np.sqrt(np.diag(np.linalg.inv(X.T @ (X * mu[:, None]))))
robust = sm.GLM(y, X, family=sm.families.Poisson()).fit(cov_type="HC0")
nb = sm.NegativeBinomial(y, X).fit(disp=0, maxiter=200)
nb_alpha = float(nb.params[-1])
print("\n  term        rate ratio  s.e. Poisson  x sqrt(phi)  robust   NB rate ratio")
for j, name in enumerate(["intercept", *FEATURES]):
    print(
        f"  {name:10s} {np.exp(w[j]):10.3f} {se_model[j]:12.4f} {se_model[j] * np.sqrt(phi):11.4f}"
        f" {robust.bse[j]:8.4f} {np.exp(nb.params[j]):12.3f}"
    )
print(f"\nnegative binomial: alpha = {nb_alpha:.3f} (variance = mu + alpha mu^2)")
print(f"log-likelihood: Poisson {glm.llf:.1f}, negative binomial {nb.llf:.1f}")
print(f"AIC: Poisson {glm.aic:.1f}, negative binomial {nb.aic:.1f}")

# A check of the fitted distributions: how many people saw no doctor at all?
p0_pois = float(np.mean(np.exp(-mu)))
mu_nb = np.exp(X @ nb.params[:-1])
p0_nb = float(np.mean((1 + nb_alpha * mu_nb) ** (-1 / nb_alpha)))
print(
    f"share with zero visits: observed {np.mean(y == 0):.3f}, "
    f"Poisson {p0_pois:.3f}, negative binomial {p0_nb:.3f}"
)
