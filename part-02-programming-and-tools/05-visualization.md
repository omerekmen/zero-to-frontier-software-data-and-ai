# 2.5 Visualization

[Contents](../README.md) · [Part II](README.md) · [← 2.4 Tabular data tools](04-tabular-data-tools.md) · [2.6 PyTorch →](06-pytorch.md) · [Code](code/)

A chart is how you check your own data and how you convince other people. This chapter teaches Matplotlib, the plotting library that most of the Python data stack builds on, together with the principles that decide whether a chart tells the truth. Every figure here is produced by a script in the [code bundle](code/), and the pictures in this chapter are those scripts' output files.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | First chart, anatomy of a figure, choosing a chart | Make, label and save a chart with the object-oriented API, and pick the chart type that answers a question |
| L2 | Distributions, honest charts and colour, charts for ML work | Show a distribution without being fooled by bins, avoid truncated axes and misleading colormaps, and plot training curves, residuals and confusion matrices |
| L3 | Layout and export, plotting a million points | Build multi-panel figures that export identically on every run, choose vector or raster output, and draw millions of points quickly |

**Prerequisites.** Chapters [2.1](01-programming-from-zero.md) to [2.4](04-tabular-data-tools.md): the charts are drawn from NumPy arrays and the ride table of chapter [2.4](04-tabular-data-tools.md). The distribution layer uses the ideas of Part I 1.7 (probability) and 1.8 (statistics).

## [L1] Your first chart

Matplotlib has two ways to draw. The *pyplot* way calls functions such as `plt.plot(x, y)` that act on whatever figure is "current". That is quick for a look in a notebook, but in a script it gets confusing about which chart a call changes. The *object-oriented* way asks for the objects first, `fig, ax = plt.subplots()`, then calls methods on them: `ax.plot`, `ax.set_title`, `fig.savefig`. Every listing in this chapter uses the object-oriented way, and so does most real code.

Three more ideas appear in the first script. A *backend* is the part of Matplotlib that turns a figure into output: `matplotlib.use("Agg")` picks the one that draws into image files and never opens a window, which is what scripts and servers need. `fig.savefig` writes the file, and its format comes from the file extension. `plt.close(fig)` frees the figure: pyplot keeps every figure it creates alive until it is closed, and by default it warns once more than 20 are open.

The data is the loss history saved by chapter [2.1](01-programming-from-zero.md)'s first model, which ran gradient descent with two learning rates.

```python
"""Chapter 2.5: a first chart, made with the object-oriented API and saved to a file."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw into files, never open a window
import matplotlib.pyplot as plt
from PIL import Image

# 1. Read the loss curves saved by chapter 2.1: one list of steps and losses per rate
curves: dict[str, tuple[list[int], list[float]]] = {}
with open("ch2_1_loss.csv") as f:
    for row in csv.DictReader(f):
        steps, losses = curves.setdefault(row["learning_rate"], ([], []))
        steps.append(int(row["step"]))
        losses.append(float(row["loss"]))
for rate, (steps, losses) in curves.items():
    print(
        f"1. rate {rate}: {len(steps)} logged points, last step {steps[-1]}, loss {losses[0]:g} -> {losses[-1]:.3g}"
    )

# 2. One figure, two axes side by side: the same data on a linear and a log scale
fig, (lin, log) = plt.subplots(1, 2, figsize=(9, 3.6), layout="constrained")
for rate, (steps, losses) in curves.items():
    lin.plot(steps, losses, label=f"learning rate {rate}")
    log.plot(steps, losses, label=f"learning rate {rate}")
lin.set_title("Linear scale: one curve hides the other")
log.set_title("Log scale: both curves readable")
log.set_yscale("log")
for ax in (lin, log):
    ax.set_xlabel("Gradient descent step")
    ax.set_ylabel("Mean squared error")
log.legend()
fig.suptitle("Too large a learning rate makes the loss explode")

# 3. Save, close, and check what was written
out = Path("figures/ch2_5_first.png")
fig.savefig(out, dpi=150)
plt.close(fig)
width, height = Image.open(out).size
bottom, top = log.get_ylim()
print(f"2. linear axis top {lin.get_ylim()[1]:.3g}; log axis {bottom:.0e} to {top:.0e}")
print(f"3. {out}: {width} x {height} pixels ({9 * 150} x {3.6 * 150:.0f} expected)")
```

Output:

```text
1. rate 0.001: 220 logged points, last step 10000, loss 4426 -> 9.03e-08
1. rate 0.002: 23 logged points, last step 147, loss 4426 -> 1.08e+12
2. linear axis top 1.14e+12; log axis 1e-08 to 1e+13
3. figures/ch2_5_first.png: 1350 x 540 pixels (1350 x 540 expected)
```

The saved file, `figures/ch2_5_first.png`:

![Two panels of loss against gradient descent step: on a linear axis the exploding curve hides the converging one; on a log axis both are readable](images/05-1-two.png)

**Reading it.** With the smaller learning rate the loss fell from 4,426 to 0.00000009 over 10,000 steps. With the larger one it rose to about a trillion in 147 steps, when chapter [2.1](01-programming-from-zero.md)'s code stopped it. On the linear axis, which has to reach 1.14 × 10¹², the good curve never rises above 4,426: about four billionths of the axis height, so it is drawn as a flat line on zero. The log axis gives each power of ten the same height, so a range of 21 powers of ten, from 10⁻⁸ to 10¹³, fits and both curves are readable. Use a log scale whenever values span several orders of magnitude, as training losses usually do. The last line shows how size works: a figure is sized in inches, and `dpi` (dots per inch) turns inches into pixels, so 9 by 3.6 inches at 150 dpi gives 1350 by 540 pixels.

The picture uses a few things this script never asked for: blue and orange lines, tick positions and labels, and the layout. Those come from defaults. `layout="constrained"` asked Matplotlib to make room for titles and labels so that nothing overlaps or gets cut off; without it, labels of neighbouring axes can collide.

## [L1] Anatomy of a figure

Everything Matplotlib draws is an *artist*, a Python object that knows how to draw itself, and the artists form a tree. At the root is the `Figure`, the whole page. Inside it are one or more `Axes`, each a plot area with its own data coordinates (not to be confused with an `Axis`, the ruler along one edge of it). An `Axes` holds the lines, points, bars, text and legend drawn in it. Every plotting method returns the artists it created, which you can keep and change later. When you save, the backend walks the tree and draws each artist.

![A figure is a tree of artists; the backend turns the tree into a file. The artist tree, simplified to the parts named in this chapter](images/05-2-a-figure-is-a-tree-of.png)

*The artist tree, simplified to the parts named in this chapter*

Drawing needs one more idea: *coordinate systems*. A point can be given in data units (where `ax.plot` puts it), in axes units (0 to 1 across the plot area, used for labels that must stay in a corner), or in figure units (0 to 1 across the page). *Transforms* convert each of these to display pixels. The script builds a small figure, lists its artists, converts a few points, and finally labels the parts of its own picture.

```python
"""Chapter 2.5: what a figure is made of, and the coordinate systems it uses."""

from collections import Counter
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

x = np.linspace(0, 10, 50)
fig, ax = plt.subplots(figsize=(6, 4), dpi=100, layout="constrained")
ax.plot(x, np.sqrt(x), label="sqrt(x)")
ax.scatter(x[::5], np.sqrt(x[::5]) + 0.3, color="C1", label="samples")
ax.set(title="A small figure", xlabel="x", ylabel="y")
ax.legend(loc="lower right")
fig.canvas.draw()  # lay everything out, as saving would

# 1. Everything on the page is an Artist, in a tree rooted at the Figure
print("1. figure children:", [type(c).__name__ for c in fig.get_children()])
kinds = Counter(type(c).__name__ for c in ax.get_children())
print("   axes children:", dict(sorted(kinds.items())))
labels = [t.get_text() for t in ax.get_xticklabels()]
print("   x tick labels:", labels)

# 2. Four coordinate systems, all mapped to display pixels by transforms
point = ax.transData.transform((5, np.sqrt(5)))
corner = ax.transAxes.transform((1, 1))
middle = fig.transFigure.transform((0.5, 0.5))
print(f"2. data (5, 2.24) -> pixel {point.round(1)}")
print(f"   axes (1, 1), the top-right of the plot area -> pixel {corner.round(1)}")
print(f"   figure (0.5, 0.5), the page centre -> pixel {middle.round(1)}")
back = ax.transData.inverted().transform(point)
print(f"   and back to data: {back.round(3)}")

# 3. Size is set in inches; dpi turns inches into pixels, and fonts are in points
for dpi in (72, 150, 300):
    w, h = fig.get_size_inches() * dpi
    print(
        f"3. dpi {dpi:>3}: {w:.0f} x {h:.0f} pixels; 10-point text is {10 * dpi / 72:.1f} px tall"
    )

# 4. Label the parts on the figure itself and save it
note: dict[str, Any] = {
    "fontsize": 9,
    "color": "0.3",
    "arrowprops": {"arrowstyle": "->", "color": "0.5"},
}
fig.text(0.01, 0.96, "Figure: the whole page", fontsize=9, color="0.3")
ax.text(
    0.3, 0.12, "Axes: one plot area", transform=ax.transAxes, fontsize=9, color="0.3"
)
ax.annotate("Line2D", (7, np.sqrt(7)), xytext=(7.4, 1.7), **note)
ax.annotate("PathCollection", (2.04, 1.73), xytext=(0.1, 2.75), **note)
ticks = ax.get_xaxis_transform()  # x in data units, y in axes units
ax.annotate(
    "tick label", (4.12, -0.015), (5.2, 0.06), xycoords=ticks, textcoords=ticks, **note
)
fig.savefig("figures/ch2_5_anatomy.png", dpi=150)
plt.close(fig)
print("4. saved figures/ch2_5_anatomy.png")
```

Output:

```text
1. figure children: ['Rectangle', 'Axes']
   axes children: {'Legend': 1, 'Line2D': 1, 'PathCollection': 1, 'Rectangle': 1, 'Spine': 4, 'Text': 3, 'XAxis': 1, 'YAxis': 1}
   x tick labels: ['−2', '0', '2', '4', '6', '8', '10', '12']
2. data (5, 2.24) -> pixel [325.6 261.9]
   axes (1, 1), the top-right of the plot area -> pixel [595.8 374.5]
   figure (0.5, 0.5), the page centre -> pixel [300. 200.]
   and back to data: [5.    2.236]
3. dpi  72: 432 x 288 pixels; 10-point text is 10.0 px tall
3. dpi 150: 900 x 600 pixels; 10-point text is 20.8 px tall
3. dpi 300: 1800 x 1200 pixels; 10-point text is 41.7 px tall
4. saved figures/ch2_5_anatomy.png
```

The saved file, `figures/ch2_5_anatomy.png`:

![A small line and scatter chart with its parts labelled: Figure, Axes, Line2D, PathCollection and a tick label](images/05-3-a.png)

**Reading it.** The figure has two children: a `Rectangle` (the page background) and the `Axes`. The axes hold everything else. The `Line2D` came from `plot` and the `PathCollection` from `scatter`. There are four `Spine`s, the two `Axis` objects, and three `Text` slots for the left, centre and right titles. The `Rectangle` is the plot area's background, and the `Legend` is there too. The tick labels hold a surprise: there are ticks at −2 and 12, outside the visible range, which Matplotlib creates and then does not draw. The minus is the Unicode minus sign, not a hyphen.

The transforms show the coordinate systems at work. The data point (5, 2.24) lands at pixel (325.6, 261.9), counted from the bottom-left of the page, and the inverse transform brings it back exactly. The top-right corner of the plot area is at (595.8, 374.5); the page centre is at (300, 200), half of 600 by 400 pixels. Pixels change with dpi, but a 10-point font is always 10/72 of an inch tall: 10 pixels at 72 dpi, 41.7 at 300. So raising the dpi makes the file sharper without changing the layout. The labelled picture uses the same three systems: figure units for "Figure", axes units for "Axes", data units for the arrows to the line and points, and a mixed transform (x in data, y in axes) for the tick label.

## [L1] Choosing a chart for the question

Start from the question, not the chart type. Most questions asked of data fall into a few kinds, and each has a chart that answers it best.

| Question | Chart | Matplotlib | Watch out for |
| --- | --- | --- | --- |
| How do categories compare? | Bars, sorted, horizontal when labels are long | `ax.barh`, `ax.bar` | The bar axis must start at zero |
| How does it change over time? | Line | `ax.plot` | Too many lines; use small multiples |
| How are values spread? | Histogram, box plot, ECDF | `ax.hist`, `ax.boxplot`, `ax.ecdf` | The bin width changes the story |
| How do two values relate? | Scatter | `ax.scatter` | Overplotting when points are many |
| What share does each part have? | Stacked bar, or a sorted bar of shares | `ax.bar(..., bottom=...)` | Pies make close shares hard to compare |

The script asks one question of each kind about the 1,000,000 rides of chapter [2.4](04-tabular-data-tools.md) and draws the four answers in one figure.

```python
"""Chapter 2.5: four questions about the rides, four chart types."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

rides = pl.read_parquet("data/rides.parquet")

# Comparison: which city has the highest mean fare? -> sorted horizontal bars
by_city = rides.group_by("city").agg(pl.col("fare_eur").mean()).sort("fare_eur")
# Trend: how do daily rides change over time? -> a line per city
daily = (
    rides.group_by(pl.col("start").dt.date().alias("day"), "city")
    .len()
    .sort("day")
    .filter(pl.col("city").is_in(["Lisbon", "Madrid"]))
)
# Distribution: how long are rides? -> histogram
km = rides["distance_km"]
# Relationship: how does the fare depend on distance? -> scatter of a sample
sample = rides.sample(2_000, seed=0)

fig, axes = plt.subplots(2, 2, figsize=(10, 7), layout="constrained")
(bar, line), (hist, scatter) = axes

bar.barh(by_city["city"], by_city["fare_eur"], color="C0")
bar.set(title="Comparison: mean fare by city", xlabel="Mean fare (euros)")

for city, part in daily.group_by("city", maintain_order=True):
    line.plot(part["day"], part["len"], label=city[0])
line.set(title="Trend: rides per day", ylabel="Rides")
line.legend()
line.tick_params(axis="x", labelrotation=30)

hist.hist(km, bins=60, color="C0")
hist.set(title="Distribution: ride length", xlabel="Distance (km)", ylabel="Rides")

scatter.scatter(sample["distance_km"], sample["fare_eur"], s=6, alpha=0.5)
scatter.set(
    title="Relationship: fare against distance",
    xlabel="Distance (km)",
    ylabel="Fare (euros)",
)
fig.savefig("figures/ch2_5_choose.png", dpi=120)
plt.close(fig)

print("1. mean fare by city:", dict(zip(by_city["city"], by_city["fare_eur"].round(2))))
days = daily["day"].unique().sort()
print(f"2. days plotted: {len(days)}, from {days[0]} to {days[-1]}")
median, p99, longest = np.percentile(km.to_numpy(), [50, 99, 100])
print(
    f"3. distance median {median:.2f} km, 99th percentile {p99:.2f}, max {longest:.2f}"
)
r = sample.select(pl.corr("distance_km", "fare_eur")).item()
print(f"4. correlation of fare and distance in the sample: {r:.3f}")
```

Output:

```text
1. mean fare by city: {'Seville': 5.67, 'Porto': 5.93, 'Valencia': 6.09, 'Lisbon': 6.34, 'Madrid': 7.08}
2. days plotted: 90, from 2026-01-01 to 2026-03-31
3. distance median 2.72 km, 99th percentile 11.01, max 45.72
4. correlation of fare and distance in the sample: 0.942
```

The saved file, `figures/ch2_5_choose.png`:

![Four panels: sorted bars of mean fare by city, daily rides as lines, a histogram of ride length, and a scatter of fare against distance](images/05-4-four.png)

**Reading it.** Sorting the bars before drawing them makes the order of the cities, from Seville at 5.67 euros to Madrid at 7.08, readable at a glance; unsorted, the reader has to compare every pair. The horizontal layout keeps city names readable. The line chart shows that daily rides in both cities stay flat over the 90 days, around 3,900 a day in Madrid and 3,350 in Lisbon, with day-to-day noise. Its y-axis does not start at zero, which is fine for a line, whose meaning is in its shape; the next layers explain why bars are different.

The histogram shows a long right tail: half the rides are shorter than 2.72 km and 99% shorter than 11.01 km, yet the axis has to stretch to 45.72 km for a few rare rides, so most of the chart is empty. The distribution layer shows how to deal with that. The scatter shows fare rising almost linearly with distance, with a correlation of 0.942 in the 2,000-ride sample. The sample is deliberate: two thousand points with some transparency (`alpha=0.5`) show the pattern, while a million would merge into a solid blob. The last layer returns to drawing all of them.

## [L2] Distributions

Looking at how a variable is spread out is the first thing to do with new data, and the easiest chart to get wrong. Four tools cover most cases.

- A **histogram** splits the range into bins and counts the values in each. Its shape depends on the bin width you choose. Rules of thumb pick a width from the data. *Sturges* uses log₂(n) + 1 bins and assumes roughly normal data. *Freedman–Diaconis* (`"fd"`) uses a width of 2 × IQR × n^(−1/3), where the IQR (interquartile range) is the distance between the 25th and 75th percentiles. NumPy's `"auto"` takes the narrower of the two widths.
- A **box plot** summarizes a distribution in five numbers. The box runs from the 25th to the 75th percentile, the line inside it is the median, and the whiskers reach the furthest points within 1.5 IQR of the box. Every point beyond the whiskers is drawn on its own. Box plots make it easy to compare many groups side by side.
- An **ECDF** (empirical cumulative distribution function) plots, for each value x, the share of the data at or below x. It needs no bins, and it answers questions such as "what share of rides is under 5 km?" by reading one point.
- A **log scale** stretches the small values and squeezes the large ones. It suits data that spans orders of magnitude or has a long tail.

```python
"""Chapter 2.5: drawing distributions without being fooled by the bins."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

rides = pl.read_parquet("data/rides.parquet")
fare = rides["fare_eur"].to_numpy()
km = rides["distance_km"].to_numpy()

# 1. Rules for choosing the number of bins give very different answers
for rule in ["sturges", "fd", "auto"]:
    edges = np.histogram_bin_edges(fare, bins=rule)
    print(f"1. {rule:<7}: {len(edges) - 1:>4} bins of {edges[1] - edges[0]:.3f} euros")

# 2. Two equal groups 2.6 standard deviations apart: one peak or two?
rng = np.random.default_rng(0)
mixed = np.concatenate([rng.normal(0, 1, 5_000), rng.normal(2.6, 1, 5_000)])


def peaks(counts: np.ndarray) -> int:
    """Count bins higher than both neighbours."""
    return int(np.sum((counts[1:-1] > counts[:-2]) & (counts[1:-1] > counts[2:])))


for bins in [5, 10, 20, 40, 80]:
    counts, _ = np.histogram(mixed, bins=bins)
    print(f"2. {bins:>2} bins: {peaks(counts)} peak(s)")
print(
    f"   the 'fd' rule picks {len(np.histogram_bin_edges(mixed, bins='fd')) - 1} bins"
)

# 3. What a box plot draws, computed by hand for Madrid
madrid = rides.filter(pl.col("city") == "Madrid")["fare_eur"].to_numpy()
q1, med, q3 = np.percentile(madrid, [25, 50, 75])
iqr = q3 - q1
low, high = (
    madrid[madrid >= q1 - 1.5 * iqr].min(),
    madrid[madrid <= q3 + 1.5 * iqr].max(),
)
outliers = np.sum((madrid < low) | (madrid > high))
print(
    f"3. Madrid: box {q1:.2f} to {q3:.2f}, median {med:.2f}, whiskers {low:.2f} to {high:.2f}"
)
print(
    f"   points drawn as outliers: {outliers:,} of {len(madrid):,} ({outliers / len(madrid):.1%})"
)

# 4. An ECDF answers 'what share is below x?' directly
for limit in [2, 5, 10]:
    print(f"4. share of rides up to {limit:>2} km: {np.mean(km <= limit):.3f}")

# 5. The figure: bins, box plots, ECDF, and a log scale for the long tail
fig, ((a, b), (c, d)) = plt.subplots(2, 2, figsize=(10, 7), layout="constrained")
a.hist(mixed, bins=5, density=True, histtype="step", linewidth=2, label="5 bins")
a.hist(mixed, bins=20, density=True, histtype="step", linewidth=1.5, label="20 bins")
a.set(title="Same data, different bins", xlabel="Value", ylabel="Density")
a.legend()

cities = sorted(rides["city"].unique().to_list())
groups = [rides.filter(pl.col("city") == c)["fare_eur"].to_numpy() for c in cities]
b.boxplot(groups, tick_labels=cities, flierprops={"markersize": 2, "alpha": 0.3})
b.set(title="Fare by city: box plots", ylabel="Fare (euros)")

for c_name, g in zip(cities, groups):
    c.ecdf(g, label=c_name)
c.set(
    title="Fare by city: ECDF", xlabel="Fare (euros)", ylabel="Share of rides up to x"
)
c.set_xlim(0, 20)
c.legend()

d.hist(km, bins=np.geomspace(km.min(), km.max(), 60))
d.set(xscale="log", yscale="log", title="Ride length on log scales")
d.set(xlabel="Distance (km, log scale)", ylabel="Rides (log scale)")
fig.savefig("figures/ch2_5_distributions.png", dpi=120)
plt.close(fig)
print("5. saved figures/ch2_5_distributions.png")
```

Output:

```text
1. sturges:   21 bins of 2.078 euros
1. fd     :  917 bins of 0.048 euros
1. auto   :  917 bins of 0.048 euros
2.  5 bins: 1 peak(s)
2. 10 bins: 2 peak(s)
2. 20 bins: 2 peak(s)
2. 40 bins: 4 peak(s)
2. 80 bins: 13 peak(s)
   the 'fd' rule picks 41 bins
3. Madrid: box 5.48 to 8.04, median 6.53, whiskers 2.50 to 11.87
   points drawn as outliers: 15,366 of 349,767 (4.4%)
4. share of rides up to  2 km: 0.306
4. share of rides up to  5 km: 0.846
4. share of rides up to 10 km: 0.985
5. saved figures/ch2_5_distributions.png
```

The saved file, `figures/ch2_5_distributions.png`:

![Four panels: the same data with 5 and 20 bins, box plots and ECDFs of fare by city, and ride length on log scales](images/05-5-four.png)

**Reading it.** For the million fares, the two rules disagree by a factor of 44: Sturges gives 21 bins two euros wide, Freedman–Diaconis 917 bins five cents wide. Sturges grows the bin count only with log n, so it oversmooths large data sets. The 917 bins are narrow, but with a million values each bin still holds plenty of rides.

Section 2 shows both ways to get it wrong. The data is two equal groups, and with 5 bins the histogram has one peak: the two groups disappear into one wide hump, as the top-left panel shows. With 10 or 20 bins both peaks appear. With 40 bins, and even more with 80, random noise in the small bins creates 4 and then 13 local peaks that are not real. The Freedman–Diaconis rule chose 41 bins here, near the noisy end, which is why a rule's choice is a starting point, not the answer. Draw two or three bin widths before believing a shape.

The box plot numbers match the picture. The Madrid box spans 5.48 to 8.04 euros around a median of 6.53, and the upper whisker ends at 11.87, the last fare within 1.5 IQR above the box. Yet 15,366 Madrid rides, 4.4%, are drawn as "outliers". They are ordinary long rides. The 1.5 IQR rule was designed with roughly symmetric data in mind, and in skewed data it flags a whole tail. The ECDF needs no such rule: the Madrid curve sits to the right of every other city, and the distance shares read straight off a curve. 30.6% of rides are up to 2 km, 84.6% up to 5 km, and 98.5% up to 10 km.

On log scales the ride lengths form a symmetric bell, the signature of a *log-normal* distribution. That is exactly how chapter [2.4](04-tabular-data-tools.md) generated them, with `rng.lognormal(mean=1.0, sigma=0.6)`, whose median is e¹ = 2.72 km, the median printed in the previous layer. The bins come from `np.geomspace`, so they are equally wide on the log axis. The log count axis shows the tail down to single rides, which a linear axis draws as nothing.

## [L2] Honest charts and colour

A chart can be technically correct and still mislead. Two mistakes cause most of the damage.

The first is a **cut axis on a bar chart**. A bar encodes its value by its length, so the reader compares lengths. If the axis starts above zero, the lengths stop being proportional to the values. Edward Tufte, in *The Visual Display of Quantitative Information* (1983), measured this with the *lie factor*: the size of an effect as drawn, divided by its size in the data. An honest chart has a lie factor of 1. Lines and scatter plots are different: they encode values by position, so their axes may start wherever the data is.

The second is a **colormap that changes lightness unevenly**. The eye reads lightness as order: darker means less, lighter means more. A colormap whose lightness rises and falls draws bright bands where the data has none. Matplotlib's default colormap was `jet` until version 2.0, which replaced it with `viridis`. To compare them, the script computes CIELAB L\*, a standard measure of how light a colour looks, for every colour in each map.

```python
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
```

Output:

```text
1. axis from 0.0: Madrid bar  1.25x Seville's, lie factor   1.0
1. axis from 5.0: Madrid bar  3.10x Seville's, lie factor   8.5
1. axis from 5.5: Madrid bar  9.29x Seville's, lie factor  33.4
2. viridis: L* from  14.9 to  90.9, peak  90.9, direction changes 0
2. jet    : L* from  12.9 to  25.4, peak  95.9, direction changes 5
2. gray   : L* from   0.0 to 100.0, peak 100.0, direction changes 0
3. okabe_ito has 8 colours; first three: ['#000000', '#e69f00', '#56b4e9']
4. saved figures/ch2_5_honest.png and ch2_5_lightness.csv
```

The saved file, `figures/ch2_5_honest.png`:

![Four panels: bars of mean fare from zero and from 5.5, and one smooth hill drawn in viridis and in jet](images/05-6-four.png)

![Viridis gets steadily lighter; jet goes dark, bright and dark again. ch2_5_lightness.csv · written by ch2_5_honest.py from Matplotlib 3.11.2's viridis and jet](images/05-7-viridis-gets-steadily-lighter-jet-goes.png)

*ch2\_5\_lightness.csv · written by ch2\_5\_honest.py from Matplotlib 3.11.2's viridis and jet*

**Reading it.** Madrid's mean fare is 25% higher than Seville's. Drawn from zero, Madrid's bar is 1.25 times as long, and the lie factor is 1.0. Start the axis at 5 and the bar is 3.1 times as long, a lie factor of 8.5. Start it at 5.5, just below the smaller value, where a tool that fits the axis to the data range would start it, and Madrid looks 9.3 times as expensive: a lie factor of 33.4. Matplotlib's `bar` starts at zero by default; the damage comes from setting the limits by hand, or from a library that picks them for you.

In `viridis`, lightness rises steadily from 14.9 to 90.9 and never changes direction, so higher values always look lighter, in colour and in a greyscale print. In `jet`, lightness starts at 12.9, climbs to 95.9 about two thirds of the way along, and falls back to 25.4 at the top: the highest values are almost as dark as the lowest. In the bottom panels of the figure, the same smooth hill looks smooth in `viridis`, while `jet` draws a bright yellow-cyan ring partway up its slope that a reader would take for a feature of the data. Use a sequential map such as `viridis` for values that run from low to high, a diverging map such as `RdBu` for values around a meaningful centre such as zero, and a qualitative colour sequence for categories. Matplotlib 3.11 added `okabe_ito`, a categorical sequence chosen to stay distinguishable for the common forms of colour-vision deficiency and when printed. Finally, never let colour carry the only copy of a meaning: label the lines, or use line styles and markers too.

## [L2] Charts for ML work

Three charts answer the first questions about any model, and the numbers they summarize can hide what the charts show.

- **Learning curves** plot the loss on the training data and on held-out validation data after each pass over the data (an *epoch*). Both falling means the model is still learning. Training loss falling while validation loss rises means *overfitting*: the model is memorizing the training rows. Stopping at the lowest validation loss is called *early stopping*.
- A **confusion matrix** counts, for a classifier, each pair of true class and predicted class. *Precision* is the share of predicted positives that are right; *recall* is the share of real positives that were found. Accuracy alone hides which mistakes the model makes.
- A **residual plot** draws, for a regression model, the error (true minus predicted) against the prediction. A good model leaves a shapeless cloud around zero. Any pattern, such as a slope, a curve, a funnel or separate bands, is something the model failed to learn.

The script builds an overfitting classifier on purpose: 100 features, of which only 5 matter, and just 60 training rows. Then it fits two fare models to the rides, one that ignores the city and one that includes it.

```python
"""Chapter 2.5: the three charts every model needs: learning curves, confusion matrix, residuals."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

# 1. A classifier with more features (100) than training rows (60) will overfit
rng = np.random.default_rng(1)
n_train, n_val, n_test, p = 60, 2_000, 2_000, 100
w_true = np.zeros(p)
w_true[:5] = [2, -2, 1.5, -1.5, 1]  # only five features matter
X = rng.normal(size=(n_train + n_val + n_test, p))
y = (rng.random(len(X)) < 1 / (1 + np.exp(-X @ w_true))).astype(float)
Xtr, Xva, Xte = np.split(X, [n_train, n_train + n_val])
ytr, yva, yte = np.split(y, [n_train, n_train + n_val])


def log_loss(X: np.ndarray, y: np.ndarray, w: np.ndarray) -> float:
    z = X @ w
    return float(np.mean(np.logaddexp(0, z) - y * z))


w = np.zeros(p)
train_curve, val_curve, best_w = [], [], w.copy()
for epoch in range(3_000):
    w -= 0.1 * Xtr.T @ (1 / (1 + np.exp(-Xtr @ w)) - ytr) / n_train
    train_curve.append(log_loss(Xtr, ytr, w))
    val_curve.append(log_loss(Xva, yva, w))
    if val_curve[-1] == min(val_curve):
        best_w = w.copy()
best = int(np.argmin(val_curve))
print(f"1. best validation loss {val_curve[best]:.3f} after {best + 1} epochs")
print(
    f"   after 3000 epochs: train {train_curve[-1]:.4f}, validation {val_curve[-1]:.3f}"
)

# 2. Confusion matrix of the early-stopped model on the untouched test set
pred = (Xte @ best_w > 0).astype(float)
cm = np.array([[np.sum((yte == t) & (pred == q)) for q in (0, 1)] for t in (0, 1)])
tn, fp, fn, tp = cm.ravel()
print(f"2. confusion matrix [[TN FP] [FN TP]] = {cm.tolist()}")
print(
    f"   accuracy {(tp + tn) / cm.sum():.3f}, precision {tp / (tp + fp):.3f},"
    f" recall {tp / (tp + fn):.3f}"
)
overfit_acc = np.mean((Xte @ w > 0) == yte)
oracle_acc = np.mean((Xte @ w_true > 0) == yte)
print(
    f"   test accuracy after 3000 epochs {overfit_acc:.3f}; true weights {oracle_acc:.3f}"
)

# 3. Residuals of two fare models: without and with the city
rides = pl.read_parquet("data/rides.parquet").sample(5_000, seed=0)
km, fare = rides["distance_km"].to_numpy(), rides["fare_eur"].to_numpy()
city = rides["city"].to_numpy()
names = sorted(set(city))
A1 = np.column_stack([np.ones_like(km), km])  # one line for all cities
onehot = np.column_stack([city == c for c in names]).astype(float)
A2 = np.column_stack([onehot, onehot * km[:, None]])  # a line per city
fits = {}
for label, A in [("distance only", A1), ("distance and city", A2)]:
    coef, *_ = np.linalg.lstsq(A, fare, rcond=None)
    fitted = A @ coef
    fits[label] = (fitted, fare - fitted)
    print(
        f"3. {label:<17}: residual std {np.std(fare - fitted, ddof=A.shape[1]):.3f} euros"
    )
_, res1 = fits["distance only"]
means = {c: round(float(res1[city == c].mean()), 2) for c in names}
print("   mean residual by city, distance-only model:", means)

# 4. The figure
fig, ((a, b), (c, d)) = plt.subplots(2, 2, figsize=(10, 7.5), layout="constrained")
epochs = np.arange(1, 3_001)
a.plot(epochs, train_curve, label="training")
a.plot(epochs, val_curve, label="validation")
a.axvline(best + 1, color="0.5", linestyle="--", linewidth=1)
a.annotate(
    f"best: epoch {best + 1}",
    (best + 1, val_curve[best]),
    (60, 1.0),
    arrowprops={"arrowstyle": "->", "color": "0.5"},
)
a.set(
    xscale="log",
    title="Learning curves: validation loss turns up",
    xlabel="Epoch (log scale)",
    ylabel="Log loss",
)
a.legend()

b.imshow(cm, cmap="Blues")
for (i, j), count in np.ndenumerate(cm):
    b.text(
        j,
        i,
        f"{count}",
        ha="center",
        va="center",
        color="white" if count > cm.max() / 2 else "black",
        fontsize=14,
    )
b.set(
    xticks=[0, 1],
    yticks=[0, 1],
    xticklabels=["predicted 0", "predicted 1"],
    yticklabels=["true 0", "true 1"],
)
b.set_title("Confusion matrix, test set")

for ax, label in [(c, "distance only"), (d, "distance and city")]:
    fitted, res = fits[label]
    for k, name in enumerate(names):
        mask = city == name
        ax.scatter(fitted[mask], res[mask], s=4, alpha=0.4, color=f"C{k}", label=name)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set(
        title=f"Residuals, model with {label}",
        xlabel="Fitted fare (euros)",
        ylabel="Residual (euros)",
        ylim=(-3, 3),
    )
c.legend(markerscale=3, fontsize=8, ncols=2)
fig.savefig("figures/ch2_5_ml.png", dpi=120)
plt.close(fig)
print("4. saved figures/ch2_5_ml.png")
```

Output:

```text
1. best validation loss 0.605 after 30 epochs
   after 3000 epochs: train 0.0039, validation 1.202
2. confusion matrix [[TN FP] [FN TP]] = [[687, 338], [292, 683]]
   accuracy 0.685, precision 0.669, recall 0.701
   test accuracy after 3000 epochs 0.689; true weights 0.851
3. distance only    : residual std 0.752 euros
3. distance and city: residual std 0.500 euros
   mean residual by city, distance-only model: {'Lisbon': -0.1, 'Madrid': 0.66, 'Porto': -0.54, 'Seville': -0.78, 'Valencia': -0.36}
4. saved figures/ch2_5_ml.png
```

The saved file, `figures/ch2_5_ml.png`:

![Four panels: training and validation learning curves, a confusion matrix, and residual plots of the fare models without and with the city](images/05-8-four.png)

**Reading it.** The learning curves show textbook overfitting. Validation loss bottoms out at 0.605 after 30 epochs and then climbs to 1.202, while training loss falls almost to zero (0.0039). The log-scaled epoch axis matters here: on a linear axis the first 30 of 3,000 epochs would take up 1% of the width, and the turning point would be invisible.

The confusion matrix of the early-stopped model, counted on a test set that played no part in choosing the epoch, shows errors split fairly evenly: 338 false positives and 292 false negatives, giving precision 0.669 and recall 0.701. Two comparisons put the accuracy of 0.685 in context. The true weights reach 0.851 on the same test set, so 60 rows were simply too few to find the five features that matter among a hundred. And the overfit model after 3,000 epochs scores about the same accuracy, 0.689, even though its validation log loss is twice as high. Its decisions barely changed, but it became far too confident in them, and log loss punishes confident mistakes. Look at both kinds of metric: accuracy for decisions, log loss for probabilities.

The residual plots show what a missing variable looks like. The distance-only model leaves the cities in separate bands: Madrid rides sit 0.66 euros above the line on average and Seville rides 0.78 below, because each city has its own tariff. Adding the city flattens the cloud around zero and cuts the residual standard deviation from 0.752 to 0.500 euros, which is exactly the noise chapter [2.4](04-tabular-data-tools.md) put into the fares. When the residuals of a model match the known noise, there is nothing left for the model to learn.

## [L3] Layout, style and reproducible export

A figure in a report or paper has to come out the same tomorrow, on a colleague's laptop and on the build server. Three tools help.

- **Layout.** `plt.subplot_mosaic` takes a grid of names and gives back a dictionary of axes, so a panel can span several cells: `[["trend", "trend", "city"], ["fare", "pay", "city"]]` makes a wide trend panel on top and a tall bar panel on the right. `layout="constrained"` then spaces everything so that no label is cut off.
- **Style.** Every default, from fonts to tick sizes, lives in `matplotlib.rcParams`. Defaults come from the installed Matplotlib and from any `matplotlibrc` file on the machine, so they can differ between machines. `plt.rc_context({...})` sets values for one block of code, and a style file (`plt.style.use("file.mplstyle")`) sets them for a whole project.
- **Formats.** PNG is a *raster* format: a grid of pixels, sharp only at the resolution it was saved at. PDF and SVG are *vector* formats: they store lines, shapes and text, stay sharp at any zoom, and suit papers and slides. A figure with hundreds of thousands of marks is the exception; the next layer deals with it.

The script draws a four-panel summary of the rides, then checks whether saving it twice produces identical files.

```python
"""Chapter 2.5: a multi-panel layout, a pinned style, and files identical on every run."""

import hashlib
import io
import time
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import polars as pl
from matplotlib.figure import Figure

# 1. Defaults differ between machines: look at this one's, then pin what matters
rc = matplotlib.rcParams
print("1. this machine's defaults:", rc["font.family"], "| dpi", rc["figure.dpi"])
PINNED: dict[Any, Any] = {
    "font.family": "DejaVu Sans",  # ships with Matplotlib, so every machine has it
    "font.size": 10,
    "figure.dpi": 100,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "svg.hashsalt": "ch2-5",  # fixed ids inside SVG files
}


def text_width(text: str) -> float:
    fig = plt.figure()
    t = fig.text(0, 0, text, fontsize=12)
    fig.canvas.draw()
    width = t.get_window_extent().width / fig.dpi * 72  # in points, independent of dpi
    plt.close(fig)
    return width


label = "Daily revenue in Lisbon, Madrid and Porto"
print(f"   width of a 12-point label: {text_width(label):.1f} pt here", end="")
with plt.rc_context(PINNED):
    print(f", {text_width(label):.1f} pt in DejaVu Sans")

# 2. Data for a four-panel summary of the rides
rides = pl.read_parquet("data/rides.parquet")
daily = (
    rides.group_by(pl.col("start").dt.date().alias("day"))
    .agg(pl.col("fare_eur").sum() / 1000)
    .sort("day")
)
by_city = rides.group_by("city").len().sort("len")
fares = rides["fare_eur"].to_numpy()
pay = {
    p: rides.filter(pl.col("payment") == p)["fare_eur"].to_numpy()
    for p in ["card", "cash"]
}


def dashboard() -> Figure:
    fig, axd = plt.subplot_mosaic(
        [["trend", "trend", "city"], ["fare", "pay", "city"]],
        figsize=(10, 6),
        layout="constrained",
    )
    axd["trend"].plot(daily["day"], daily["fare_eur"])
    axd["trend"].set(title="Revenue per day", ylabel="Thousand euros", ylim=(0, None))
    locator = mdates.AutoDateLocator()
    axd["trend"].xaxis.set_major_locator(locator)
    axd["trend"].xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    axd["city"].barh(by_city["city"], by_city["len"] / 1000)
    axd["city"].set(title="Rides by city", xlabel="Thousand rides")
    axd["fare"].hist(fares, bins=[2 + 0.25 * i for i in range(73)])
    axd["fare"].set(title="Fares up to 20 euros", xlabel="Euros")
    axd["pay"].boxplot(list(pay.values()), tick_labels=list(pay), showfliers=False)
    axd["pay"].set(title="Fare by payment", ylabel="Euros")
    fig.suptitle("Rides, January to March 2026")
    return fig


def render(fmt: str, fixed: bool) -> bytes:
    """Draw the dashboard and return the file's bytes."""
    meta = {"png": None, "pdf": {"CreationDate": None}, "svg": {"Date": None}}[fmt]
    with plt.rc_context(PINNED if fixed else {}):
        fig = dashboard()
        buf = io.BytesIO()
        fig.savefig(buf, format=fmt, dpi=150, metadata=meta if fixed else None)
        plt.close(fig)
    return buf.getvalue()


# 3. Save twice, a second apart: are the two files identical?
for fmt in ["png", "pdf", "svg"]:
    for fixed in [False, True]:
        first = render(fmt, fixed)
        time.sleep(1.1)
        second = render(fmt, fixed)
        same = hashlib.sha256(first).digest() == hashlib.sha256(second).digest()
        how = "pinned" if fixed else "default"
        print(f"3. {fmt} {how:<7}: {len(first) / 1024:6.1f} KiB, identical: {same}")

# 4. A raster file stores pixels, so its size grows with dpi
with plt.rc_context(PINNED):
    fig = dashboard()
    for dpi in [100, 300]:
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=dpi)
        print(f"4. PNG at {dpi} dpi: {len(buf.getvalue()) / 1024:6.1f} KiB")
    fig.savefig("figures/ch2_5_dashboard.png", dpi=120)
    plt.close(fig)
print("   saved figures/ch2_5_dashboard.png")
```

Output:

```text
1. this machine's defaults: ['sans-serif'] | dpi 100.0
   width of a 12-point label: 253.5 pt here, 253.5 pt in DejaVu Sans
3. png default:   82.8 KiB, identical: True
3. png pinned :   82.5 KiB, identical: True
3. pdf default:   19.1 KiB, identical: False
3. pdf pinned :   19.0 KiB, identical: True
3. svg default:   70.7 KiB, identical: False
3. svg pinned :   69.2 KiB, identical: True
4. PNG at 100 dpi:   51.2 KiB
4. PNG at 300 dpi:  182.1 KiB
   saved figures/ch2_5_dashboard.png
```

The saved file, `figures/ch2_5_dashboard.png`:

![A four-panel summary of the rides: revenue per day, rides by city, a fare histogram, and fare by payment method](images/05-9-a.png)

**Reading it.** The first line depends on the machine. Upstream Matplotlib's documented defaults are the DejaVu Sans font and 100 dpi for figures, and that is what the current test machine reports: the family `sans-serif`, whose first choice is DejaVu Sans, so the label measures 253.5 points both ways. The machine this chapter was first written on was different. Its Matplotlib had been configured with the Inter font and 200 dpi, though nothing in the scripts asked for that, and there the same label was 236.7 points wide in Inter against 250.9 in DejaVu Sans, a 6% difference, enough to change where line breaks and layout fall. The pictures in this chapter come from that machine and are set in Inter, so your copies will look slightly different. The fix is to pin what matters, as `PINNED` does, instead of trusting whatever defaults a machine has.

Saving twice a second apart gives identical PNG files, because PNG output here stores no time. The default PDF and SVG files differ: PDF records a creation date, and SVG records a date and gives its internal elements random ids. Passing `metadata={"CreationDate": None}` for PDF, `metadata={"Date": None}` for SVG, and setting `svg.hashsalt` makes all three byte-for-byte identical. That matters when figures are committed to git, where every pointless change shows up as a diff, or compared in tests. One caveat remains: identical across runs is not identical across Matplotlib versions. The 3.11 release notes say the rewritten text rendering cannot reproduce the exact pixels of earlier versions, so pin the version too.

The PNG grew from 51.2 KiB at 100 dpi to 182.1 KiB at 300 dpi: nine times the pixels for about 3.6 times the bytes, since PNG compresses the large flat areas. Use 150 to 300 dpi for raster figures that will be printed, and a vector format when you can. The picture also shows two layout fixes. `ConciseDateFormatter` replaced long, overlapping dates with "Jan", "15", "Feb" and a year, and turning off the top and right spines removed lines that carried no information.

## [L3] Plotting a million points

The scatter in the chart-choice layer drew a sample of 2,000 rides. Drawing all 1,000,000 raises two problems. The first is *overplotting*: once points overlap, the picture shows where data exists but not how much of it, so a dense core and a thin edge look the same. The second is cost: every point is a mark to draw, and in a vector file a mark to store.

The usual answer is to *bin before drawing*. `ax.hexbin` counts the points in hexagonal cells and colours each cell by its count. `np.histogram2d` does the same on a square grid, and `pcolormesh` draws the result. Either way the picture has a few thousand cells instead of a million points, and the colour shows density. A log colour scale keeps sparse areas visible next to dense ones. When a vector file must contain a huge layer, `rasterized=True` stores that one layer as an image inside the PDF or SVG while keeping text and axes as vectors.

```python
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
```

Output (run 4 of 4):

```text
1. points: 1,000,000
2. scatter                     0.197 s to draw and save a PNG
2. plot with ',' markers       0.100 s to draw and save a PNG
2. hexbin                      0.130 s to draw and save a PNG
2. histogram2d + pcolormesh    0.167 s to draw and save a PNG
3. 100,000 points as svg, vector    :  14.26 MB in 0.95 s
3. 100,000 points as svg, rasterized:   0.04 MB in 0.05 s
3. 100,000 points as pdf, vector    :   0.60 MB in 1.07 s
3. 100,000 points as pdf, rasterized:   0.02 MB in 0.05 s
4. saved figures/ch2_5_scale.png
```

![A million points draw in 0.1 to 0.2 s whichever way you plot them. ch2_5_scale.csv · run 4 of 4 of ch2_5_scale.py, two-core Xeon VM](images/05-10-a-million-points-draw-in-0.png)

*ch2\_5\_scale.csv · run 4 of 4 of ch2\_5\_scale.py, two-core Xeon VM*

The saved file, `figures/ch2_5_scale.png`:

![Three panels of a million rides: a scatter that merges into a blob, a hexbin and a 2-D histogram with log counts](images/05-11-three.png)

**Reading it.** Over four runs, a full scatter of the million rides took 0.18 to 0.22 seconds to draw and save. One-pixel markers through `plot` took 0.085 to 0.103 seconds, the 2-D histogram 0.15 to 0.17, and `hexbin` 0.10 to 0.13. None of that is slow on this machine; the real difference is in what the pictures show. With transparency at 0.1, the scatter is still a solid blob from 2 to 10 km, because a thousand overlapping points look exactly like a hundred. The two density panels reveal what the blob hides: almost all rides crowd between 1 and 5 km and 3 and 8 euros, and beyond 10 km the cloud splits into separate thin lines, one per city tariff.

File size is where drawing every mark really costs. As SVG, the first 100,000 points made a 14.26 MB file, which a browser or slide program will struggle to open, and took 0.95 to 1.17 seconds to write. With `rasterized=True` the file was 0.04 MB, about 350 times smaller, and was written in under a tenth of a second. PDF compresses its vector data, so the vector version was 0.60 MB, still 30 times the rasterized 0.02 MB. The rule: for more than a few thousand marks, either bin them or rasterize that layer, and keep the text and axes as vectors.

## Summary

- Use the object-oriented API: `fig, ax = plt.subplots()`, then methods on `ax`. In scripts pick the `Agg` backend, save with `fig.savefig`, and close every figure.
- A figure is a tree of artists: `Figure` → `Axes` → axes, spines, lines, patches and text. Points can be placed in data, axes or figure coordinates, and transforms map each to pixels. Size is in inches and dpi turns inches into pixels, so a higher dpi sharpens the file without changing the layout.
- Choose the chart from the question: sorted bars to compare, lines for trends, histograms, box plots or ECDFs for spread, scatter for relationships.
- Never trust one bin width. Too few bins merged two groups into one peak, and too many turned noise into 13 peaks. ECDFs need no bins, and the 1.5 IQR rule of box plots flags whole tails in skewed data.
- Bars must start at zero: cutting the axis near the smaller value gave a lie factor of 33. Lines may start anywhere.
- Use colormaps whose lightness changes steadily, such as `viridis`. `jet` rises to a lightness of 95.9 and falls back to 25.4, so it draws bright bands that are not in the data.
- Every model needs three charts: learning curves (validation loss turning up means overfitting), a confusion matrix, and residuals against fitted values (bands mean a missing variable).
- Pin the style that matters (fonts, dpi, ids, dates) and the Matplotlib version. With that, PNG, PDF and SVG files come out byte-for-byte identical on every run.
- For many points, bin first with `hexbin` or `histogram2d`, or set `rasterized=True` on the heavy layer. 100,000 points made a 14.26 MB SVG, or 0.04 MB rasterized.

## Cheat sheet

| Task | Code |
| --- | --- |
| Figure and axes | `fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")` |
| Grid of panels | `fig, axs = plt.subplots(2, 2)`, or `plt.subplot_mosaic([["a", "a", "b"], ["c", "d", "b"]])` |
| Line, scatter, bars | `ax.plot(x, y)`, `ax.scatter(x, y, s=4, alpha=0.5)`, `ax.barh(names, values)` |
| Distributions | `ax.hist(v, bins="fd")`, `ax.boxplot(groups, tick_labels=names)`, `ax.ecdf(v)` |
| Density of many points | `ax.hexbin(x, y, gridsize=100, bins="log", mincnt=1)` |
| Images and heatmaps | `im = ax.imshow(a, cmap="viridis")`, then `fig.colorbar(im, ax=ax)` |
| Labels | `ax.set(title=..., xlabel=..., ylabel=...)`, `ax.legend()`, `fig.suptitle(...)` |
| Log scale | `ax.set_yscale("log")`, bins `np.geomspace(lo, hi, n)` |
| Limits | `ax.set_ylim(0, None)` keeps the zero baseline |
| Annotate | `ax.annotate("text", xy, xytext, arrowprops={"arrowstyle": "->"})` |
| Coordinates | `transform=ax.transAxes` for axes units, `fig.transFigure` for the page |
| Dates | `ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))` |
| Accessible colours | `plt.colormaps["viridis"]`, `matplotlib.color_sequences["okabe_ito"]` |
| Temporary style | `with plt.rc_context({"font.family": "DejaVu Sans"}):` |
| Save | `fig.savefig("f.png", dpi=200)`, `fig.savefig("f.pdf")`, `fig.savefig("f.svg")` |
| Reproducible files | `metadata={"CreationDate": None}` (PDF), `{"Date": None}` (SVG), `svg.hashsalt` |
| Heavy layer in a vector file | `ax.scatter(..., rasterized=True)` |
| Free memory | `plt.close(fig)` |

## Exercises

The answer sketches cite `ch2_5_exercise_check.py`, whose saved output is `ch2_5_exercise_check.out`.

**L1.**

1. Plot only the converging loss curve from `ch2_1_loss.csv` (learning rate 0.001) on a log y-axis, label both axes, and save it as a 6 by 4 inch PNG at 200 dpi. How many pixels should the file have? Check.
2. Change the comparison chart to show the number of rides per city instead of the mean fare, still sorted. Which city has the fewest rides?
3. Find out what `ax.bar` returns, and use it to colour only the shortest bar differently.

**L2.**

4. Draw the histogram of ride duration (`duration_min`) with the Sturges and Freedman–Diaconis rules. How many bins does each choose, and which would you show?
5. A colleague's bar chart of mean fares starts its axis at 6.0 euros: Lisbon 6.34, Madrid 7.08. Compute the lie factor.
6. Using the data of the ML layer, build the simplest baseline: always predict the class that is most common in the 60 training rows. Report its test accuracy and recall, and compare them with the early-stopped model.

**L3.**

7. Save a small figure as PDF twice, a second apart, without the `metadata` fix. Find exactly which bytes differ.
8. Measure how many bytes each scatter point adds to an SVG file, and estimate the size of an SVG of all 1,000,000 rides. What would you deliver instead?

**Answer sketches.**

1. Inches times dpi: 6 × 200 by 4 × 200 = 1200 by 800 pixels, which the saved file confirms (check line 1).
2. `rides.group_by("city").len().sort("len")`, then `ax.barh`. Seville has the fewest rides, 99,963, and Madrid the most, 349,767 (check line 2).
3. A `BarContainer` holding one `Rectangle` per bar, 5 here (check line 3). Index it like a list: `bars[0].set_color("C3")` recolours the first, which is the shortest because the data is sorted. Keeping the returned artists and changing them is how you adjust a chart after drawing it.
4. Sturges gives 21 bins of 8.64 minutes; Freedman–Diaconis gives 1,260 bins of 0.14 minutes (check line 4). Sturges is far too coarse for a million rides. The FD bins have a subtler problem: durations are rounded to 0.1 minute in the data, and a 0.144-minute bin catches two rounded values in some bins and one in the next. The counts alternate, 7,397, 3,494, 6,964, 3,440, and the histogram becomes a comb. Bins 0.3 minutes wide with edges halfway between the rounded values give smooth counts (24,276, 23,337, 22,935, …). When data is rounded, make the bin width a multiple of the rounding step.
5. The data says Madrid is 11.7% more expensive. Drawn from 6.0, the bars are 0.34 and 1.08 long, so Madrid looks 218% more: a lie factor of 18.6 (check line 5).
6. Class 1 is the majority in the training rows, so the baseline predicts 1 for everything: test accuracy 0.4875 and recall 1.000 (check line 6). It finds every positive by calling everything positive, and its accuracy is below a coin flip because the test set happens to have slightly more zeros. The early-stopped model's 0.685 accuracy is a real improvement. Always report a baseline next to a model.
7. Search both files for `/CreationDate`. The two values are the save times, one second apart, written with the machine's time zone (check line 7). Everything else is identical, which is why `metadata={"CreationDate": None}` is enough to make PDFs reproducible.
8. Saving 25,000 and 50,000 points and dividing the difference by 25,000 gives 106 bytes per point, so a million points would make an SVG of about 106 MB (check line 8). Deliver a PNG, a hexbin, or a PDF or SVG whose point layer has `rasterized=True`.

## Interview questions

**L1. What is the difference between `plt.plot` and `ax.plot`?** `plt.plot` draws on the current axes that pyplot tracks for you; `ax.plot` draws on the axes object you hold. The explicit `ax` style is clearer in scripts and functions, because you always know which plot a call changes.

**L1. When would you use a line chart, a bar chart and a scatter plot?** Lines for a value changing over an ordered axis such as time; bars to compare categories, with the axis starting at zero; scatter to show the relationship between two numeric variables.

**L2. A histogram looks different every time you change the bins. How do you decide what is real?** Try several widths, or a rule such as Freedman–Diaconis as a start. Trust features that survive across widths, and compare with an ECDF, which has no bins. Peaks that appear only with narrow bins are usually noise.

**L2. Why is `jet` a poor colormap, and what would you use instead?** Its lightness is not monotonic: it rises to a bright band and falls again, so it draws edges that are not in the data and prints badly in greyscale. Use a perceptually uniform sequential map such as `viridis` for ordered values, a diverging map for values around a centre, and a qualitative palette for categories.

**L2. Your validation loss starts rising while training loss keeps falling. What is happening, and what do you do?** The model is overfitting. Stop at the best validation epoch, add regularization or data, or reduce model capacity, and check the final model on a test set that played no part in those choices.

**L2. What can a residual plot tell you that R² cannot?** Where and how the model is wrong: a curve means a missing nonlinearity, a funnel means the noise grows with the value, and separate bands mean a missing categorical variable. R² compresses all of that into one number.

**L3. How do you make figures reproducible in a CI pipeline?** Pin the Matplotlib version and the style (font, dpi, sizes) instead of relying on machine defaults. Remove timestamps with `metadata`, fix SVG ids with `svg.hashsalt`, and compare files by hash or with an image tolerance.

**L3. You need to show a scatter of 50 million points in a paper. What do you do?** Do not draw 50 million markers. Bin them, with `hexbin`, a 2-D histogram or a datashading tool, and show density with a log colour scale. If individual points must appear, rasterize that layer inside the PDF and keep the axes and text as vectors.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1 | [Matplotlib quick start guide](https://matplotlib.org/stable/users/explain/quick_start.html) | The official tour: the explicit and implicit interfaces, the parts of a figure, and the common plot types. |
| L1 | [Fundamentals of Data Visualization](https://clauswilke.com/dataviz/), Claus O. Wilke | A free book on choosing and designing charts, independent of any library. |
| L2 | [Choosing colormaps in Matplotlib](https://matplotlib.org/stable/users/explain/colors/colormaps.html) | Sequential, diverging, qualitative and cyclic maps, with the lightness of every built-in colormap plotted. |
| L2 | [The Visual Display of Quantitative Information](https://www.edwardtufte.com/book/the-visual-display-of-quantitative-information/), Edward R. Tufte | The classic on honest graphics, where the lie factor comes from; second edition 2001. |
| L2 | [seaborn](https://seaborn.pydata.org/) | A library built on Matplotlib for statistical charts with less code; worth knowing once the Matplotlib basics are clear. |
| L3 | [Scientific Visualization: Python + Matplotlib](https://github.com/rougier/scientific-visualization-book), Nicolas P. Rougier | A free, open-access book on publication-quality figures, with all its code. |
| L3 | [What's new in Matplotlib 3.11.0](https://matplotlib.org/stable/release/prev_whats_new/whats_new_3.11.0) | The text-rendering rewrite that changes pixel output, and the new accessible colour sequences. |

---

[Contents](../README.md) · [Part II](README.md) · [← 2.4 Tabular data tools](04-tabular-data-tools.md) · [2.6 PyTorch →](06-pytorch.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
