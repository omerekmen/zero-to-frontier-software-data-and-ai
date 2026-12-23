"""The small problems of the worked example."""

import math

import numpy as np

from graph import fair_sets
from trial import compare, group_size, without_past

print("kidney stones: patients and successes")
stones = {"small": ((87, 81), (270, 234)), "large": ((263, 192), (80, 55))}
total = sum(n for pair in stones.values() for n, _ in pair)
for name, k in (("open surgery", 0), ("puncture", 1)):
    n, s = (sum(pair[k][i] for pair in stones.values()) for i in (0, 1))
    rates = {size: pair[k][1] / pair[k][0] for size, pair in stones.items()}
    share = {size: (pair[0][0] + pair[1][0]) / total for size, pair in stones.items()}
    fair = sum(share[size] * rates[size] for size in stones)
    print(f"  {name:13} small {rates['small']:.1%}, large {rates['large']:.1%}", end="")
    print(f", all {s}/{n} = {s / n:.1%}, same mix {fair:.1%}")
print(f"  share of small stones {share['small']:.1%}")
parts = [p[0][1] * (p[0][0] + p[1][0]) / p[0][0] for p in stones.values()]
print("  by weights: open surgery", " + ".join(f"{part:.1f}" for part in parts), end="")
print(f" = {sum(parts):.1f}/{total} = {sum(parts) / total:.1%}")

graph = {
    "size": set[str](),
    "treatment": {"size"},
    "pain": {"treatment"},
    "success": {"size", "treatment"},
}
print("  fair sets:", fair_sets(graph, "treatment", "success"))

print("\nsample size: from 10% to 11%")
spread = math.sqrt(0.1 * 0.9)
print(
    f"  16 p (1 - p) / d² = {16 * 0.09 / 0.01**2:,.0f}, exact {group_size(spread, 0.01):,}"
)
print(f"  half the effect: {group_size(spread, 0.005):,}")

print("\nCUPED with eight customers")
before = np.array([2.0, 4, 6, 8, 2, 4, 6, 8])
after = np.array([5.0, 6, 9, 10, 2, 5, 6, 9])
treated = np.array([True] * 4 + [False] * 4)
clean = without_past(after, before)
slope = np.cov(before, after)[0, 1] / before.var(ddof=1)
print(f"  slope {slope:.3f}, without the past {clean.round(2)}")
for name, y in (("plain", after), ("CUPED", clean)):
    e = compare(y, treated)
    print(f"  {name}: {e.value:.2f} ± {e.error:.2f}, ratio {e.value / e.error:.1f}")

print("\ncholera: before and after, deaths per 10,000")
print(
    f"  ({84.9} - {130.1}) - ({146.6} - {134.9}) = {(84.9 - 130.1) - (146.6 - 134.9):.1f}"
)

print("\nan offer that 40% accept: 12% and 10% buy")
print(
    f"  effect of the offer {0.12 - 0.10:.2f}, of accepting {(0.12 - 0.10) / 0.40:.2f}"
)

print("\nfour kinds of customers, buying with and without a mail")
kinds = {"always": (0.10, 1, 1), "never": (0.70, 0, 0), "only with": (0.15, 1, 0)}
kinds["only without"] = (0.05, 0, 1)
yes, no = (sum(k[0] * k[i] for k in kinds.values()) for i in (1, 2))
print(f"  with {yes:.0%}, without {no:.0%}, effect {yes - no:+.0%}")
