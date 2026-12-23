"""The radon model with nutpie 0.16.11, which runs nuts-rs on a compiled PyMC model. There
is no wheel for Python 3.15 yet, so this script needs Python 3.14."""

import time

import numpy as np
import nutpie
import pymc as pm

from diagnostics import ess, r_hat
from radon_model import COUNTY, FLOOR, URANIUM, Y, readable

if __name__ == "__main__":
    with pm.Model() as model:
        a, g, b = (pm.Normal(name, 0, 10) for name in "agb")
        tau, noise = pm.HalfNormal("tau", 1), pm.HalfNormal("noise", 2)
        z = pm.Normal("z", 0, 1, shape=len(URANIUM))
        level = a + g * URANIUM + tau * z
        pm.Normal("y", level[COUNTY] + b * FLOOR, noise, observed=Y)
    begin = time.perf_counter()
    compiled = nutpie.compile_pymc_model(model)
    middle = time.perf_counter()
    result = nutpie.sample(
        compiled, draws=1_000, tune=1_000, chains=4, cores=2, seed=0, progress_bar=False
    )
    end = time.perf_counter()
    draws = {
        n: np.asarray(result.posterior[n]) for n in ("a", "g", "b", "tau", "noise", "z")
    }
    parts = [draws[n][..., None] for n in "agb"]
    parts += [np.log(draws[n])[..., None] for n in ("tau", "noise")]
    values = readable(np.concatenate([*parts, draws["z"]], axis=-1))
    worth = min(ess(values[..., j]) for j in range(values.shape[-1]))
    hat = max(r_hat(values[..., j]) for j in range(values.shape[-1]))
    print(
        f"time nutpie             {middle - begin:6.2f} s {end - middle:7.2f} s   "
        f"{worth:7,.0f}   {worth / (end - middle):8,.0f}   {hat:.3f}   "
        f"level {values[..., 0].mean():.2f} spread {values[..., 3].mean():.2f}"
    )
