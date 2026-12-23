"""How many random cuts until a row is alone? The exact answer for one column, against trees."""

import numpy as np

from forest import depth, grow, usual

type Array = np.ndarray


def expected(x: Array) -> Array:
    """The mean number of cuts for every value, from the gaps between the values."""
    order = np.argsort(x)
    s, cuts = x[order], np.zeros(len(x))
    gap = np.diff(s)
    for i, value in enumerate(s):
        cuts[i] = (gap[i:] / (s[i + 1 :] - value)).sum() + (
            gap[:i] / (value - s[:i])
        ).sum()
    out = np.empty(len(x))
    out[order] = cuts
    return out


rng = np.random.default_rng(0)
small = np.array([0.0, 1.0, 2.0, 10.0])
trees = [depth(grow(small[:, None], 99, rng), small[:, None]) for _ in range(20_000)]
print(f"0, 1, 2, 10: formula {expected(small).round(3)}")
print(f"  20,000 trees       {np.mean(trees, axis=0).round(3)}")
print(
    f"  10 is alone after the first cut in {np.mean(np.array(trees)[:, 3] == 1):.1%} of them"
)

for name, x in (("equal steps", np.arange(256.0)), ("normal", rng.normal(size=256))):
    print(
        f"\n256 values, {name}: mean {expected(x).mean():.2f}, 2 (H - 1) = {usual(256):.2f}"
    )
    cuts = expected(np.sort(x))
    print(f"  smallest value {cuts[0]:.2f}, middle value {cuts[128]:.2f}")

print("\none value far away, 255 normal ones: cuts for the far value")
base = rng.normal(size=255)
for far in (3, 5, 10, 100):
    cuts = expected(np.append(base, far))[-1]
    print(f"  at {far:3}: {cuts:5.2f} cuts, score {2 ** (-cuts / usual(256)):.3f}")
clump = np.append(rng.normal(size=246), 100 + rng.normal(size=10) / 1000)
print(f"  ten close together at 100: {expected(clump)[-10:].mean():.2f} cuts each")
