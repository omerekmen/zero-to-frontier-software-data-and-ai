"""An experiment in a market: half of the riders of a taxi app get a coupon and ask for more
rides, but both halves share the same cars. A test between riders gives a wrong answer. A test
that switches the whole city back and forth gives the right one."""

import numpy as np

HOURS = 24 * 28
rng = np.random.default_rng(0)
clock = np.arange(HOURS) % 24
wishes = (
    300
    + 220 * np.exp(-((clock - 8.5) ** 2) / 4)
    + 330 * np.exp(-((clock - 18.5) ** 2) / 9)
)
CARS, COUPON = 480, 0.20


def rides(
    coupon: np.ndarray, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    """Rides per hour of the riders with a coupon and without. `coupon` is the share of riders
    who have one. If there are too few cars, chance decides who gets one."""
    size = rng.normal(1, 0.1, HOURS)
    a = rng.poisson(wishes * size * coupon * (1 + COUPON))
    b = rng.poisson(wishes * size * (1 - coupon))
    served = np.minimum(1, CARS / np.maximum(a + b, 1))
    return a * served, b * served


def average(rounds: int = 400) -> float:
    """The truth: everybody has a coupon, compared with nobody."""
    everybody, nobody = np.ones(HOURS), np.zeros(HOURS)
    yes = sum(rides(everybody, rng)[0].sum() for _ in range(rounds))
    no = sum(rides(nobody, rng)[1].sum() for _ in range(rounds))
    return yes / no - 1


truth = average()
between, switched = [], []
for _ in range(2000):
    a, b = rides(np.full(HOURS, 0.5), rng)
    between.append(a.sum() / b.sum() - 1)
    day, hour = np.arange(HOURS) // 24, clock // 4
    on = rng.permuted(np.tile([0.0, 1.0], (6, 14)), axis=1)[
        hour, day
    ]  # per 4-hour block
    a, b = rides(on, rng)
    switched.append((a.sum() / on.sum()) / (b.sum() / (1 - on).sum()) - 1)
busy = (wishes > CARS).mean()
print(
    f"{HOURS} hours, {CARS} cars; in {busy:.0%} of the hours there are too few of them"
)
print(f"coupons for everybody against coupons for nobody: {truth:+.1%} rides")
for name, values in (("riders by lot", between), ("4-hour blocks by lot", switched)):
    v = np.array(values)
    print(f"  {name:22} mean {v.mean():+.1%}, standard error {v.std():.1%}")
