"""Chapter 2.5: drawing a million points: timings, file sizes, and density plots."""

import csv
import io
import time
from collections.abc import Callable
from functools import partial

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from matplotlib.axes import Axes

rides = pl.read_parquet("data/rides.parquet")
x = rides["distance_km"].to_numpy()
y = rides["fare_eur"].to_numpy()
print(f"1. points: {len(x):,}")


def draw_scatter(ax: Axes) -> None:
    ax.scatter(x, y, s=1, alpha=0.1)


def draw_pixels(ax: Axes) -> None:
    ax.plot(x, y, ",", alpha=0.1)  # one-pixel markers, a single Line2D


def draw_hexbin(ax: Axes) -> None:
    ax.hexbin(x, y, gridsize=120, bins="log", extent=(0, 20, 0, 30), mincnt=1)


def draw_hist2d(ax: Axes) -> None:
    counts, xe, ye = np.histogram2d(x, y, bins=300, range=[[0, 20], [0, 30]])
    ax.pcolormesh(xe, ye, np.log1p(counts.T), cmap="viridis")


methods: dict[str, Callable[[Axes], None]] = {
    "scatter": draw_scatter,
    "plot with ',' markers": draw_pixels,
    "hexbin": draw_hexbin,
    "histogram2d + pcolormesh": draw_hist2d,
}


def save_seconds(draw: Callable[[Axes], None], fmt: str = "png") -> tuple[float, int]:
    """Draw on a fresh figure, save to memory, return seconds and bytes."""
    t0 = time.perf_counter()
    fig, ax = plt.subplots(figsize=(5, 4), dpi=100)
    draw(ax)
    ax.set(xlim=(0, 20), ylim=(0, 30))
    buf = io.BytesIO()
    fig.savefig(buf, format=fmt)
    plt.close(fig)
    return time.perf_counter() - t0, len(buf.getvalue())


# 2. Time each method, best of 3
rows = []
for name, draw in methods.items():
    best = min(save_seconds(draw)[0] for _ in range(3))
    rows.append((name, round(best, 3)))
    print(f"2. {name:<26} {best:6.3f} s to draw and save a PNG")
with open("ch2_5_scale.csv", "w", newline="") as f:
    csv.writer(f).writerows([("method", "seconds"), *rows])

# 3. Vector files store every mark: rasterize the heavy layer instead
n = 100_000


def sample_scatter(ax: Axes, rasterized: bool) -> None:
    ax.scatter(x[:n], y[:n], s=1, alpha=0.2, rasterized=rasterized)


for fmt in ["svg", "pdf"]:
    for rasterized in [False, True]:
        secs, size = save_seconds(partial(sample_scatter, rasterized=rasterized), fmt)
        how = "rasterized" if rasterized else "vector"
        print(
            f"3. {n:,} points as {fmt}, {how:<10}: {size / 1e6:6.2f} MB in {secs:.2f} s"
        )

# 4. The picture: overplotting against density
fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), layout="constrained")
titles = [
    "scatter, alpha 0.1: a solid blob",
    "hexbin, log counts",
    "2-D histogram, log counts",
]
for ax, draw, title in zip(axes, [draw_scatter, draw_hexbin, draw_hist2d], titles):
    draw(ax)
    ax.set(xlim=(0, 20), ylim=(0, 30), title=title, xlabel="Distance (km)")
axes[0].set_ylabel("Fare (euros)")
fig.savefig("figures/ch2_5_scale.png", dpi=110)
plt.close(fig)
print("4. saved figures/ch2_5_scale.png")
