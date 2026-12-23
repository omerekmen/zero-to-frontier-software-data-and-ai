"""Seconds and effective draws of five NUTS programs on the radon model (90 unknowns):
4 chains, each with 1,000 steps to warm up and 1,000 draws, on two cores."""

import logging
import os
import time
import warnings

import numpy as np
import pymc as pm

from diagnostics import ess, r_hat
from mcmc import NUTS
from radon_model import COUNTY, FLOOR, SIZE, URANIUM, Y, readable, target

type Array = np.ndarray


def in_pymc() -> pm.Model:
    with pm.Model() as model:
        a, g, b = (pm.Normal(name, 0, 10) for name in "agb")
        tau, noise = pm.HalfNormal("tau", 1), pm.HalfNormal("noise", 2)
        z = pm.Normal("z", 0, 1, shape=len(URANIUM))
        level = a + g * URANIUM + tau * z
        pm.Normal("y", level[COUNTY] + b * FLOOR, noise, observed=Y)
    return model


def gather(draws: dict[str, Array]) -> Array:
    """Draws of all programs in the order of radon_model.target: chains x draws x 90."""
    parts = [draws[name][..., None] for name in "agb"]
    parts += [np.log(draws[name])[..., None] for name in ("tau", "noise")]
    return np.concatenate([*parts, draws["z"]], axis=-1)


def scratch(seed: int) -> tuple[Array, float]:
    chains = []
    for c in range(4):
        rng = np.random.default_rng([seed, c])
        chains.append(NUTS(target, SIZE, rng).sample(0.1 * rng.normal(size=SIZE))[0])
    return np.array(chains), 0.0


def pymc_run(sampler: str, seed: int) -> tuple[Array, float]:
    """The draws, and the seconds that were not spent on sampling, if they are known."""
    begin = time.perf_counter()
    with in_pymc():
        result = pm.sample(
            1_000,
            chains=4,
            cores=2,
            random_seed=seed,
            progressbar=False,
            nuts_sampler=sampler,
        )
    total = time.perf_counter() - begin
    draws = {str(n): result["posterior"][n].to_numpy() for n in result["posterior"]}
    inside = result["sample_stats"].attrs.get("sampling_time", total)
    return gather(draws), total - inside


def numpyro_run(seed: int) -> tuple[Array, float]:
    import jax
    import numpyro
    from numpyro import distributions as dist
    from numpyro.infer import MCMC, NUTS

    def model() -> None:
        a, g, b = (numpyro.sample(name, dist.Normal(0, 10)) for name in "agb")
        tau = numpyro.sample("tau", dist.HalfNormal(1))
        noise = numpyro.sample("noise", dist.HalfNormal(2))
        with numpyro.plate("county", len(URANIUM)):
            z = numpyro.sample("z", dist.Normal(0, 1))
        level = a + g * URANIUM + tau * z
        numpyro.sample("y", dist.Normal(level[COUNTY] + b * FLOOR, noise), obs=Y)

    settings = {"num_warmup": 1_000, "num_samples": 1_000, "num_chains": 4}
    run = MCMC(NUTS(model), progress_bar=False, **settings)
    run.run(jax.random.key(seed))
    samples = run.get_samples(group_by_chain=True)
    return gather({name: np.asarray(x) for name, x in samples.items()}), 0.0


def blackjax_run(seed: int) -> tuple[Array, float]:
    import blackjax
    import jax
    import jax.numpy as jnp

    def log_density(x):  # the same as radon_model.target
        (a, g, b), tau, noise, z = x[:3], jnp.exp(x[3]), jnp.exp(x[4]), x[5:]
        rest = (Y - (a + g * URANIUM + tau * z)[COUNTY] - b * FLOOR) / noise
        prior = (a * a + g * g + b * b) / 100 + tau**2 + noise**2 / 4 + z @ z
        return -0.5 * (rest @ rest + prior) + x[3] - (len(Y) - 1) * x[4]

    def chain(key):
        start, warm, go = jax.random.split(key, 3)
        adapt = blackjax.window_adaptation(blackjax.nuts, log_density)
        begin = 0.1 * jax.random.normal(start, (SIZE,))
        (state, settings), _ = adapt.run(warm, begin, 1_000)
        step = blackjax.nuts(log_density, **settings).step

        def one(state, key):
            state, _ = step(key, state)
            return state, state.position

        return jax.lax.scan(one, state, jax.random.split(go, 1_000))[1]

    chains = jax.pmap(chain)
    seconds = []
    for s in (seed, seed + 1):  # the first call compiles
        begin = time.perf_counter()
        draws = np.asarray(chains(jax.random.split(jax.random.key(s), 4)))
        seconds.append(time.perf_counter() - begin)
    return draws, seconds[0] - seconds[1]


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    logging.getLogger("pymc").setLevel(logging.ERROR)
    os.environ["XLA_FLAGS"] = "--xla_force_host_platform_device_count=4"
    os.environ["JAX_ENABLE_X64"] = "1"
    programs = {
        "mcmc.py": lambda: scratch(0),
        "PyMC": lambda: pymc_run("pymc", 0),
        "PyMC with NumPyro": lambda: pymc_run("numpyro", 0),
        "NumPyro": lambda: numpyro_run(0),
        "BlackJAX": lambda: blackjax_run(0),
    }
    print(
        "program             compile     sample   effective draws   per second   R-hat"
    )
    print("                                         of the worst unknown")
    for name, program in programs.items():
        begin = time.perf_counter()
        draws, start = program()
        total = time.perf_counter() - begin
        if name == "BlackJAX":
            total = (total - start) / 2 + start  # it ran twice
        values = readable(draws)
        worth = min(ess(values[..., j]) for j in range(values.shape[-1]))
        hat = max(r_hat(values[..., j]) for j in range(values.shape[-1]))
        print(
            f"time {name:18s} {start:6.2f} s {total - start:7.2f} s   {worth:7,.0f}   "
            f"{worth / (total - start):8,.0f}   {hat:.3f}   level {values[..., 0].mean():.2f}"
            f" spread {values[..., 3].mean():.2f}",
            flush=True,
        )
