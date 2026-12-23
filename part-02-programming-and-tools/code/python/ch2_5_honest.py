"""Chapter 2.5: truncated axes, the lie factor, and colormaps that tell the truth."""

import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# 1. Bars must start at zero: measure how much a cut axis exaggerates
cities, fares = ["Seville", "Madrid"], np.array([5.67, 7.08])  # chapter 2.4 means
data_change = fares[1] / fares[0] - 1
for start in [0.0, 5.0, 5.5]:
    drawn = fares - start  # the bar lengths a reader sees
    shown_change = drawn[1] / drawn[0] - 1
    print(
        f"1. axis from {start:3.1f}: Madrid bar {drawn[1] / drawn[0]:5.2f}x Seville's,"
        f" lie factor {shown_change / data_change:5.1f}"
    )


# 2. Perceived lightness (CIELAB L*) along two colormaps
def lightness(rgb: np.ndarray) -> np.ndarray:
    """CIELAB L* of sRGB colours in [0, 1], with the D65 white point."""
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    y = linear @ np.array([0.2126, 0.7152, 0.0722])
    f = np.where(y > (6 / 29) ** 3, np.cbrt(y), y / (3 * (6 / 29) ** 2) + 4 / 29)
    return 116 * f - 16


positions = np.linspace(0, 1, 256)
curves = {}
for name in ["viridis", "jet", "gray"]:
    rgb = plt.colormaps[name](positions)[:, :3]
    lstar = lightness(rgb)
    turns = int(np.sum(np.diff(np.sign(np.diff(lstar))) != 0))
    curves[name] = lstar
    print(
        f"2. {name:<7}: L* from {lstar[0]:5.1f} to {lstar[-1]:5.1f}, peak {lstar.max():5.1f}, direction changes {turns}"
    )
with open("ch2_5_lightness.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["position", "colormap", "lstar"])
    for name in ["viridis", "jet"]:
        for p, v in zip(positions, curves[name]):
            w.writerow([round(float(p), 3), name, round(float(v), 2)])

# 3. A colour sequence designed for colour-vision deficiency, new in Matplotlib 3.11
okabe = matplotlib.color_sequences["okabe_ito"]
print(
    f"3. okabe_ito has {len(okabe)} colours; first three:",
    [matplotlib.colors.to_hex(c) for c in okabe[:3]],
)

# 4. The figure: honest and cut bars, and one smooth bump in two colormaps
fig, ((a, b), (c, d)) = plt.subplots(2, 2, figsize=(10, 7), layout="constrained")
a.bar(cities, fares, color="C0")
a.set(title="Axis from zero: Madrid costs 25% more", ylabel="Mean fare (euros)")
b.bar(cities, fares, color="C0")
b.set_ylim(5.5, 7.2)
b.set(title="Axis from 5.5: Madrid looks 9 times more", ylabel="Mean fare (euros)")
yy, xx = np.mgrid[-3:3:300j, -3:3:300j]
bump = np.exp(-(xx**2 + yy**2) / 2)  # one smooth hill, no edges anywhere
for ax, cmap in [(c, "viridis"), (d, "jet")]:
    im = ax.imshow(bump, cmap=cmap)
    ax.set(title=f"One smooth hill in '{cmap}'", xticks=[], yticks=[])
    fig.colorbar(im, ax=ax, shrink=0.8)
fig.savefig("figures/ch2_5_honest.png", dpi=120)
plt.close(fig)
print("4. saved figures/ch2_5_honest.png and ch2_5_lightness.csv")
