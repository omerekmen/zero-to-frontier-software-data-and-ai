"""Many small groups: 18 batters after 45 turns each, and the radon in 85 counties. Each
group on its own, all groups together, and the way in between. Writes baseball.csv."""

import csv
import logging

import numpy as np
import pymc as pm

from data import baseball, radon

type Array = np.ndarray


def batters(hits: Array, turns: int) -> pm.Model:
    """Every batter has a chance of his own; the chances come from one distribution."""
    with pm.Model() as model:
        typical = pm.Normal("typical", 0, 1.5)  # on the scale of log odds
        spread = pm.HalfNormal("spread", 1)
        z = pm.Normal("z", 0, 1, shape=len(hits))
        chance = pm.Deterministic("chance", pm.math.invlogit(typical + spread * z))
        pm.Binomial("hits", turns, chance, observed=hits)
    return model


def houses(
    county: Array, floor: Array, y: Array, uranium: Array, use_uranium: bool
) -> pm.Model:
    """Log radon = level of the county + effect of the floor + noise."""
    with pm.Model() as model:
        typical = pm.Normal("typical", 0, 10)
        slope = pm.Normal("slope", 0, 10) if use_uranium else 0.0
        first_floor = pm.Normal("first_floor", 0, 10)
        spread, noise = pm.HalfNormal("spread", 1), pm.HalfNormal("noise", 2)
        z = pm.Normal("z", 0, 1, shape=len(uranium))
        level = pm.Deterministic("level", typical + slope * uranium + spread * z)
        pm.Normal("y", level[county] + first_floor * floor, noise, observed=y)
    return model


def sample(model: pm.Model, seed: int) -> dict[str, Array]:
    """Four chains of 1,000 draws, all chains in one row per draw."""
    with model:
        result = pm.sample(
            1_000, chains=4, cores=2, random_seed=seed, progressbar=False
        )
    posterior = result["posterior"]
    return {
        str(name): np.concatenate(posterior[name].to_numpy())
        for name in posterior.data_vars
    }


def rmse(error: Array) -> float:
    return float(np.sqrt((error**2).mean()))


if __name__ == "__main__":
    logging.getLogger("pymc").setLevel(logging.ERROR)
    names, hits, later = baseball()
    draws = sample(batters(hits, 45), 0)
    early, chance = hits / 45, draws["chance"]
    between = chance.mean(0)
    print("18 batters: 45 turns, then the rest of the season")
    print(f"  spread between batters {np.median(draws['spread']):.2f} on the log odds")
    for name, guess in (
        ("each on his own", early),
        ("all the same", np.full(18, early.mean())),
        ("in between", between),
    ):
        print(f"  {name:16s} root mean squared error {rmse(guess - later):.4f}")
    low, high = np.quantile(chance, [0.05, 0.95], axis=0)
    print(
        f"  later average inside the 90% interval: {((low < later) & (later < high)).sum()}"
    )
    best = chance.argmax(1)
    print(
        f"  {names[0]}: {early[0]:.3f}, estimate {between[0]:.3f}, later {later[0]:.3f}"
    )
    print(f"    the best of the 18 with probability {(best == 0).mean():.2f}")
    with open("baseball.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["player", "early", "estimate", "low", "high", "later"])
        for j, name in enumerate(names):
            values = early[j], between[j], low[j], high[j], later[j]
            writer.writerow([name, *(f"{v:.4f}" for v in values)])

    county, floor, y, uranium = radon()
    fold = np.random.default_rng(0).permutation(len(y)) % 10
    guesses = {name: np.zeros(len(y)) for name in ("same", "own", "between", "uranium")}
    seen = np.zeros(len(y), int)
    for k in range(10):
        a, b = fold != k, fold == k
        c, f = county[b], floor[b]
        count = np.bincount(county[a], minlength=85)
        seen[b] = count[c]
        same = np.linalg.lstsq(np.stack([floor[a] ** 0, floor[a]], 1), y[a])[0]
        guesses["same"][b] = same[0] + same[1] * f
        own = np.linalg.lstsq(np.column_stack([np.eye(85)[county[a]], floor[a]]), y[a])[
            0
        ]
        level = np.where(count > 0, own[:85], same[0])
        guesses["own"][b] = level[c] + own[85] * f
        for name in ("between", "uranium"):
            model = houses(county[a], floor[a], y[a], uranium, name == "uranium")
            d = sample(model, k)
            guesses[name][b] = d["level"].mean(0)[c] + d["first_floor"].mean() * f
    print(
        "\n919 houses in 85 counties: error for houses left out, by the houses seen in"
    )
    print("the county")
    print(
        "  seen    houses   all the same   each on its own   in between   with uranium"
    )
    for low_count, high_count in ((0, 4), (5, 14), (15, 200), (0, 200)):
        rows = (seen >= low_count) & (seen <= high_count)
        errors = [rmse((g - y)[rows]) for g in guesses.values()]
        label = f"{low_count}-{high_count}" if high_count < 200 else f"{low_count}+"
        print(
            f"  {label:6s} {rows.sum():6d} {errors[0]:14.3f} {errors[1]:17.3f} "
            f"{errors[2]:12.3f} {errors[3]:14.3f}"
        )
