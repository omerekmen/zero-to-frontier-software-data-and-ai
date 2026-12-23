# 3.4 Exploratory data analysis

[Contents](../README.md) · [Part III](README.md) · [← 3.3 Cleaning data](03-cleaning-data.md) · [3.5 Feature engineering →](05-feature-engineering.md) · [Code](code/)

Exploratory data analysis (EDA) is looking at data before deciding what to do with it: what it contains, how each column is distributed, how the columns relate, and what seems odd. The statistician John Tukey set out its methods in his 1977 book Exploratory Data Analysis and contrasted it with confirmatory analysis, which tests a hypothesis fixed in advance. Both are needed, and confusing them is one of the most common ways to report a finding that is not there.

This chapter works mostly with the penguins, because real data has the structure that makes exploration rewarding: species that differ, groups that overlap, and a famous trap in the relationship between two measurements. It starts with summaries and distributions, moves to relationships between columns and why a correlation alone can mislead, and ends with the discipline that keeps exploration honest when there are many things to look at.

## Level map

| Layer | Level | Read it if |
| --- | --- | --- |
| A first look | L1 | You are about to work with a dataset you have not seen before |
| The shape of a distribution | L1 | You summarize columns with a mean and want to know what it hides |
| Relationships between columns | L2 | You compute correlations, or compare groups |
| Exploring without fooling yourself | L3 | You search data for patterns and report what you find |
| Summaries in one pass, and in parts | L3 | Your data is too large to load at once, or is spread across machines |

An L1 reader can stop after the first two layers, the summary and the L1 exercises.

## Prerequisites

Chapters [3.1](01-what-data-is.md) and [3.3](03-cleaning-data.md): column kinds, and the outliers and missing values that a first look will find. From Part I: mean, median, variance, quantiles, correlation, and the idea of a p-value (statistics chapters). From Part II: Polars (chapter [2.4](../part-02-programming-and-tools/04-tabular-data-tools.md)) and plots (chapter [2.5](../part-02-programming-and-tools/05-visualization.md)). The Rust section assumes chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md).

The programs were run with Python 3.15.2, Polars 2.2.0, NumPy 2.5.5 and SciPy 1.18.1, and Rust 1.100.1 with the csv crate, on a Linux machine with 2 cores. Python programs run from the `python` folder after `make_rides.py` and `get_data.py`; this chapter also uses Anscombe's quartet, which `get_data.py` downloads.

## [L1] A first look

The first minutes with a new dataset follow the same steps every time: how big is it, what are the columns and their types, what do a few rows look like, what are the basic statistics of each column, and how do the obvious groups compare. None of it is clever, and skipping it is how analyses end up built on a column that was mostly empty or a group that only exists on one island.

```python
"""Chapter 3.4, layer 1: a first look at a dataset, before any chart or model."""

import polars as pl

penguins = pl.read_csv("data/penguins.csv")
pl.Config(tbl_hide_dataframe_shape=True, tbl_width_chars=110, float_precision=1)

# 1. Size, columns and a few rows
print(f"1. {penguins.height} rows, {penguins.width} columns")
print(penguins.head(4))

# 2. One line of numbers per statistic, for every column at once
print("2. describe():")
print(penguins.describe())

# 3. The same numbers, split by the most obvious grouping
print("3. by species:")
print(
    penguins.group_by("species")
    .agg(
        n=pl.len(),
        bill_length=pl.col("bill_length_mm").mean(),
        bill_depth=pl.col("bill_depth_mm").mean(),
        flipper=pl.col("flipper_length_mm").mean(),
        mass=pl.col("body_mass_g").mean(),
        mass_sd=pl.col("body_mass_g").std(),
    )
    .sort("species")
)

# 4. How the categories combine: which species lives on which island
print("4. penguins by island and species:")
print(
    penguins.pivot(
        on="species", index="island", values="species", aggregate_function="len"
    )
    .fill_null(0)
    .sort("island")
)
```

Output (`python3 ch3_4_first_look.py`):

```text
1. 344 rows, 7 columns
┌─────────┬───────────┬────────────────┬───────────────┬───────────────────┬─────────────┬────────┐
│ species ┆ island    ┆ bill_length_mm ┆ bill_depth_mm ┆ flipper_length_mm ┆ body_mass_g ┆ sex    │
│ ---     ┆ ---       ┆ ---            ┆ ---           ┆ ---               ┆ ---         ┆ ---    │
│ str     ┆ str       ┆ f64            ┆ f64           ┆ i64               ┆ i64         ┆ str    │
╞═════════╪═══════════╪════════════════╪═══════════════╪═══════════════════╪═════════════╪════════╡
│ Adelie  ┆ Torgersen ┆ 39.1           ┆ 18.7          ┆ 181               ┆ 3750        ┆ MALE   │
│ Adelie  ┆ Torgersen ┆ 39.5           ┆ 17.4          ┆ 186               ┆ 3800        ┆ FEMALE │
│ Adelie  ┆ Torgersen ┆ 40.3           ┆ 18.0          ┆ 195               ┆ 3250        ┆ FEMALE │
│ Adelie  ┆ Torgersen ┆ null           ┆ null          ┆ null              ┆ null        ┆ null   │
└─────────┴───────────┴────────────────┴───────────────┴───────────────────┴─────────────┴────────┘
2. describe():
(a table of count, null_count, mean, std, min, 25%, 50%, 75% and max for every column; the numbers for the
 four measurements are below)

   statistic  bill_length_mm  bill_depth_mm  flipper_length_mm  body_mass_g
   count               342.0          342.0              342.0        342.0
   null_count            2.0            2.0                2.0          2.0
   mean                 43.9           17.2              200.9       4201.8
   std                   5.5            2.0               14.1        802.0
   min                  32.1           13.1              172.0       2700.0
   25%                  39.2           15.6              190.0       3550.0
   50%                  44.5           17.3              197.0       4050.0
   75%                  48.5           18.7              213.0       4750.0
   max                  59.6           21.5              231.0       6300.0
3. by species:
┌───────────┬─────┬─────────────┬────────────┬─────────┬────────┬─────────┐
│ species   ┆ n   ┆ bill_length ┆ bill_depth ┆ flipper ┆ mass   ┆ mass_sd │
│ ---       ┆ --- ┆ ---         ┆ ---        ┆ ---     ┆ ---    ┆ ---     │
│ str       ┆ u32 ┆ f64         ┆ f64        ┆ f64     ┆ f64    ┆ f64     │
╞═══════════╪═════╪═════════════╪════════════╪═════════╪════════╪═════════╡
│ Adelie    ┆ 152 ┆ 38.8        ┆ 18.3       ┆ 190.0   ┆ 3700.7 ┆ 458.6   │
│ Chinstrap ┆ 68  ┆ 48.8        ┆ 18.4       ┆ 195.8   ┆ 3733.1 ┆ 384.3   │
│ Gentoo    ┆ 124 ┆ 47.5        ┆ 15.0       ┆ 217.2   ┆ 5076.0 ┆ 504.1   │
└───────────┴─────┴─────────────┴────────────┴─────────┴────────┴─────────┘
4. penguins by island and species:
┌───────────┬────────┬───────────┬────────┐
│ island    ┆ Adelie ┆ Chinstrap ┆ Gentoo │
│ ---       ┆ ---    ┆ ---       ┆ ---    │
│ str       ┆ u32    ┆ u32       ┆ u32    │
╞═══════════╪════════╪═══════════╪════════╡
│ Biscoe    ┆ 44     ┆ 0         ┆ 124    │
│ Dream     ┆ 56     ┆ 68        ┆ 0      │
│ Torgersen ┆ 52     ┆ 0         ┆ 0      │
└───────────┴────────┴───────────┴────────┘
```

**Reading it.**

- **The fourth row is already a warning.** An Adelie on Torgersen with every measurement missing: the first rows of a file are not representative, but they often show the problems at once.
- **`describe()` gives one summary per column.** (The full table is wide; above, its numbers for the four measurements are rearranged so they fit.) The count row is the first to read: 342 of 344 penguins were measured and 333 have a sex. Then compare the mean with the median (the 50% row): body mass has a mean of 4,201.8 g and a median of 4,050 g, a first sign that the distribution is not symmetric. The minimum and maximum are a check of plausibility: 2.7 to 6.3 kg is a believable range for these penguins, unlike the 8,600 km ride of chapter [3.3](03-cleaning-data.md).
- **Splitting by the obvious group changes the picture.** Gentoo penguins are about 1.4 kg heavier than the other two species, with flippers 20 to 27 mm longer and bills 3 mm shallower. Adelie and Chinstrap weigh the same but differ by 10 mm in bill length. Overall statistics mix these groups, and almost every later summary in this chapter will look different within species than across them.
- **The crosstab shows the design of the data.** Gentoo were measured only on Biscoe, Chinstrap only on Dream, and only Adelie on all three islands. Any comparison between islands is therefore mostly a comparison between species: the heaviest island is the one with Gentoo on it. Exercise L1.2 measures this. When two categorical columns are this entangled, neither can be studied without the other.

## [L1] The shape of a distribution

A mean and a standard deviation describe a distribution completely only when it has a particular shape: one hump, symmetric, with thin tails, like the normal distribution of Part I. Real columns often have two humps, a long tail on one side, or a few extreme values, and then the two numbers describe a distribution that does not exist. Two further numbers measure departures from that shape:

- **Skewness** measures asymmetry: 0 for a symmetric distribution, positive when the long tail is on the right (as for incomes, prices and ride distances), negative when it is on the left.
- **Kurtosis** here means excess kurtosis: how much heavier the tails are than a normal distribution's, which has 0. Positive values mean more extreme values than a normal distribution would produce; negative values often mean a flat top or two humps.

Numbers help, but a histogram shows the shape at once, and the chart after this section is the one the numbers below describe.

```python
"""Chapter 3.4, layer 1: the shape of a distribution, and what the summary numbers hide."""

from collections.abc import Callable

import numpy as np
import polars as pl
from scipy import stats

penguins = pl.read_csv("data/penguins.csv").drop_nulls("flipper_length_mm")
rides = pl.read_parquet(
    "data/rides.parquet", columns=["city", "distance_km", "fare_eur"]
)


def shape(x: np.ndarray) -> str:
    """Mean, median, skewness and excess kurtosis in one line."""
    return (
        f"mean {x.mean():8.2f}  median {np.median(x):8.2f}  "
        f"skew {stats.skew(x):+.2f}  kurtosis {stats.kurtosis(x):+.2f}"
    )


# 1. Flipper length: one hump or several?
flipper = penguins["flipper_length_mm"].to_numpy()
print(f"1. flipper length, all {flipper.size} penguins: {shape(flipper)}")
for (species,), group in penguins.group_by("species", maintain_order=True):
    print(
        f"   {species:<10} {group.height:>3} penguins:  {shape(group['flipper_length_mm'].to_numpy())}"
    )
edges = np.arange(170, 240, 5)
print(
    f"   counts in 5 mm bins from {edges[0]} to {edges[-1]} mm, by species (for the chart):"
)
for (species,), group in penguins.group_by("species", maintain_order=True):
    counts = np.histogram(group["flipper_length_mm"].to_numpy(), bins=edges)[0]
    print(f"   {species:<10} {counts.tolist()}")

# 2. Ride distance: a long right tail
km = rides["distance_km"].to_numpy()
print(f"2. ride distance, {km.size:,} rides: {shape(km)}")
q = np.quantile(km, [0.01, 0.25, 0.5, 0.75, 0.99])
print(
    f"   quantiles 1% {q[0]:.2f}, 25% {q[1]:.2f}, 50% {q[2]:.2f}, 75% {q[3]:.2f}, 99% {q[4]:.2f} km"
)
print(f"   share of rides longer than the mean: {(km > km.mean()).mean():.1%}")
print(f"   log(distance): {shape(np.log(km))}")

# 3. How much one extreme value moves each summary
sample = km[:1000]
# One ride of 400 km: a data error, or a real trip to another city
with_extreme = np.append(sample, 400.0)
SUMMARIES: dict[str, Callable[[np.ndarray], float]] = {
    "mean": lambda x: float(np.mean(x)),
    "median": lambda x: float(np.median(x)),
    "std": lambda x: float(np.std(x)),
    "IQR": lambda x: float(np.subtract(*np.quantile(x, [0.75, 0.25]))),
}
for name, f in SUMMARIES.items():
    print(
        f"3. {name:<6} of 1,000 rides {f(sample):6.3f}; with one 400 km ride added {f(with_extreme):6.3f}"
    )
```

Output (`python3 ch3_4_distributions.py`):

```text
1. flipper length, all 342 penguins: mean   200.92  median   197.00  skew +0.34  kurtosis -0.99
   Adelie     151 penguins:  mean   189.95  median   190.00  skew +0.09  kurtosis +0.28
   Chinstrap   68 penguins:  mean   195.82  median   196.00  skew -0.01  kurtosis -0.04
   Gentoo     123 penguins:  mean   217.19  median   216.00  skew +0.39  kurtosis -0.60
   counts in 5 mm bins from 170 to 235 mm, by species (for the chart):
   Adelie     [2, 5, 22, 36, 47, 30, 6, 2, 1, 0, 0, 0, 0]
   Chinstrap  [0, 1, 2, 9, 15, 21, 12, 4, 4, 0, 0, 0, 0]
   Gentoo     [0, 0, 0, 0, 0, 0, 1, 13, 30, 36, 24, 11, 8]
2. ride distance, 1,000,000 rides: mean     3.26  median     2.72  skew +2.29  kurtosis +10.58
   quantiles 1% 0.67, 25% 1.81, 50% 2.72, 75% 4.08, 99% 11.01 km
   share of rides longer than the mean: 38.2%
   log(distance): mean     1.00  median     1.00  skew +0.00  kurtosis +0.00
3. mean   of 1,000 rides  3.289; with one 400 km ride added  3.685
3. median of 1,000 rides  2.740; with one 400 km ride added  2.740
3. std    of 1,000 rides  2.185; with one 400 km ride added 12.721
3. IQR    of 1,000 rides  2.280; with one 400 km ride added  2.280
```

![Flipper lengths have two humps: Gentoo penguins, and the other two species. ch3_4_distributions.py, item 1 · the 342 measured Palmer penguins](images/04-1-flipper-lengths-have-two-humps-gentoo.png)

*ch3\_4\_distributions.py, item 1 · the 342 measured Palmer penguins*

**Reading it.**

- **The overall flipper length is a mixture.** Its kurtosis of −0.99 is the sign of a flat top or two humps, and the chart shows two: one around 190 mm made of Adelie and Chinstrap penguins, one around 215 mm made of Gentoo. Within each species the distribution has a single hump and is nearly symmetric (skewness between −0.01 and +0.39). The overall mean, 200.9 mm, falls in the dip between the humps, where few penguins are. A summary of a mixture describes no actual group; find the groups first.
- **Ride distance has a long right tail.** Skewness +2.29 and kurtosis +10.58: most rides are short, a few are much longer. The mean, 3.26 km, is pulled above the median, 2.72 km, by the long rides, so only 38.2% of rides are longer than the “average” ride. For skewed quantities the median is the better answer to “how long is a typical ride”, and the mean the right input to “how many kilometres will a thousand rides cover”.
- **The logarithm makes it symmetric, exactly.** After taking logs, the skewness and kurtosis are 0.00 and the mean equals the median. That is because the generator drew distances from a log-normal distribution with a mean log of 1.0, and the program has recovered it. Real right-skewed data is rarely this clean, but taking logs is the usual first step with amounts, durations and counts; chapter [3.5](05-feature-engineering.md) uses it as a feature transformation.
- **One extreme value moves the mean and the standard deviation, not the median or the IQR.** Adding a single 400 km ride to 1,000 others raised the mean by 12%, from 3.289 to 3.685 km, and multiplied the standard deviation by almost six, while the median and the interquartile range did not change at all. Statistics that a few values cannot move far are called robust. When a column may contain errors you have not found yet, report robust summaries alongside the usual ones.

## [L2] Relationships between columns

A correlation coefficient compresses the relationship between two columns into one number between −1 and +1. Pearson's correlation measures how well a straight line fits; Spearman's correlation is Pearson's correlation of the ranks, so it measures how consistently one column rises as the other does, whatever the shape. Both are useful, and both can hide almost everything about a relationship. This layer shows two classic ways that happens, and a correlation matrix, the usual tool for looking at many pairs at once.

```python
"""Chapter 3.4, layer 2: relationships between columns: what a correlation says, and what it hides."""

import numpy as np
import polars as pl
from scipy import stats

pl.Config(tbl_hide_dataframe_shape=True, float_precision=3)

# 1. Anscombe's quartet: four datasets with the same summary numbers
quartet = pl.read_csv("data/anscombe.csv")
print("1. Anscombe's quartet:")
print(
    f"   {'set':<4} {'mean x':>7} {'mean y':>7} {'var x':>6} {'var y':>6} {'Pearson':>8} {'line':>17} {'Spearman':>9}"
)
for (name,), d in quartet.group_by("dataset", maintain_order=True):
    x, y = d["x"].to_numpy(), d["y"].to_numpy()
    slope, intercept = np.polyfit(x, y, 1)
    pearson, spearman = stats.pearsonr(x, y)[0], stats.spearmanr(x, y)[0]
    print(
        f"   {name:<4} {x.mean():7.2f} {y.mean():7.2f} {x.var(ddof=1):6.2f} {y.var(ddof=1):6.2f}"
        f" {pearson:8.3f}  y = {intercept:.2f} + {slope:.3f}x {spearman:9.3f}"
    )

# 2. Penguins: the correlation of bill length and depth, overall and within each species
penguins = pl.read_csv("data/penguins.csv").drop_nulls(
    ["bill_length_mm", "bill_depth_mm"]
)


def fit(d: pl.DataFrame) -> tuple[float, float, float]:
    x, y = d["bill_length_mm"].to_numpy(), d["bill_depth_mm"].to_numpy()
    slope, intercept = np.polyfit(x, y, 1)
    return float(np.corrcoef(x, y)[0, 1]), float(slope), float(intercept)


r, b, a = fit(penguins)
print(
    f"2. bill depth against bill length, all {penguins.height} penguins: r {r:+.3f}, depth = {a:.2f} {b:+.3f} x length"
)
for (species,), d in penguins.group_by("species", maintain_order=True):
    r, b, a = fit(d)
    print(
        f"   {species:<10} {d.height:>3} penguins: r {r:+.3f}, depth = {a:.2f} {b:+.3f} x length"
    )

# 3. Correlation matrices: every pair at once, overall and within one species
cols = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
short = ["bill_len", "bill_dep", "flipper", "mass"]
for label, d in [
    ("all penguins", penguins),
    ("Gentoo only", penguins.filter(pl.col("species") == "Gentoo")),
]:
    m = d.select(cols).drop_nulls().corr()
    print(f"3. correlations, {label}:")
    print(
        m.rename(dict(zip(cols, short, strict=True))).insert_column(
            0, pl.Series("", short)
        )
    )

# 4. Rides: a strong relationship, an absent one, and a curved one
rides = pl.read_parquet(
    "data/rides.parquet", columns=["distance_km", "duration_min", "fare_eur", "rating"]
)
km, fare = rides["distance_km"].to_numpy(), rides["fare_eur"].to_numpy()
rated = rides.drop_nulls("rating")
print(
    f"4. distance and fare: Pearson {np.corrcoef(km, fare)[0, 1]:.3f}, Spearman {stats.spearmanr(km, fare)[0]:.3f}"
)
print(
    f"   distance and rating: Pearson {np.corrcoef(rated['distance_km'], rated['rating'])[0, 1]:+.4f}"
)
x = np.linspace(-3, 3, 201)
print(
    f"   y = x squared on -3..3: Pearson {np.corrcoef(x, x**2)[0, 1]:+.3f}, though y is a function of x"
)
```

Output (`python3 ch3_4_relationships.py`):

```text
1. Anscombe's quartet:
   set   mean x  mean y  var x  var y  Pearson              line  Spearman
   I       9.00    7.50  11.00   4.13    0.816  y = 3.00 + 0.500x     0.818
   II      9.00    7.50  11.00   4.13    0.816  y = 3.00 + 0.500x     0.691
   III     9.00    7.50  11.00   4.12    0.816  y = 3.00 + 0.500x     0.991
   IV      9.00    7.50  11.00   4.12    0.817  y = 3.00 + 0.500x     0.500
2. bill depth against bill length, all 342 penguins: r -0.235, depth = 20.89 -0.085 x length
   Adelie     151 penguins: r +0.391, depth = 11.41 +0.179 x length
   Chinstrap   68 penguins: r +0.654, depth = 7.57 +0.222 x length
   Gentoo     123 penguins: r +0.643, depth = 5.25 +0.205 x length
3. correlations, all penguins:
┌──────────┬──────────┬──────────┬─────────┬────────┐
│          ┆ bill_len ┆ bill_dep ┆ flipper ┆ mass   │
│ ---      ┆ ---      ┆ ---      ┆ ---     ┆ ---    │
│ str      ┆ f64      ┆ f64      ┆ f64     ┆ f64    │
╞══════════╪══════════╪══════════╪═════════╪════════╡
│ bill_len ┆ 1.000    ┆ -0.235   ┆ 0.656   ┆ 0.595  │
│ bill_dep ┆ -0.235   ┆ 1.000    ┆ -0.584  ┆ -0.472 │
│ flipper  ┆ 0.656    ┆ -0.584   ┆ 1.000   ┆ 0.871  │
│ mass     ┆ 0.595    ┆ -0.472   ┆ 0.871   ┆ 1.000  │
└──────────┴──────────┴──────────┴─────────┴────────┘
3. correlations, Gentoo only:
┌──────────┬──────────┬──────────┬─────────┬───────┐
│          ┆ bill_len ┆ bill_dep ┆ flipper ┆ mass  │
│ ---      ┆ ---      ┆ ---      ┆ ---     ┆ ---   │
│ str      ┆ f64      ┆ f64      ┆ f64     ┆ f64   │
╞══════════╪══════════╪══════════╪═════════╪═══════╡
│ bill_len ┆ 1.000    ┆ 0.643    ┆ 0.661   ┆ 0.669 │
│ bill_dep ┆ 0.643    ┆ 1.000    ┆ 0.707   ┆ 0.719 │
│ flipper  ┆ 0.661    ┆ 0.707    ┆ 1.000   ┆ 0.703 │
│ mass     ┆ 0.669    ┆ 0.719    ┆ 0.703   ┆ 1.000 │
└──────────┴──────────┴──────────┴─────────┴───────┘
4. distance and fare: Pearson 0.943, Spearman 0.904
   distance and rating: Pearson -0.0015
   y = x squared on -3..3: Pearson -0.000, though y is a function of x
```

**Reading it.**

- **Anscombe's quartet: same numbers, four different stories.** The statistician Francis Anscombe built these four datasets in 1973 to show that summaries are no substitute for plots. All four have the same means, variances, correlation (0.816) and fitted line (y = 3.00 + 0.500x) to two or three decimals. Plotted, they could hardly differ more: set I is a noisy straight line; set II a smooth curve that a straight line describes badly; set III a perfect line with one outlier; set IV a vertical stack of points at x = 8 plus a single point far to the right that creates the whole correlation by itself. Spearman's correlation already hints at the differences (0.991 for the near-perfect ranks of set III, 0.500 for set IV), but only a picture shows them. Exercise L2.4 finds the single points that hold up sets III and IV.
- **The penguins show Simpson's paradox.** Across all 342 penguins, deeper bills go with shorter ones: r = −0.235. Within every species the relationship is the opposite and stronger: r = +0.391 for Adelie, +0.654 for Chinstrap and +0.643 for Gentoo, and the slopes agree, about +0.2 mm of depth per mm of length. The pooled trend comes from comparing species, not individual penguins: Gentoo have long but shallow bills, Adelie short but deep ones. The chart below shows the three upward clouds and the downward line through all of them. A trend that reverses when a third variable is taken into account is called Simpson's paradox, after a 1951 paper by Edward Simpson, and the third variable (species here) is a confounder.
- **Which answer is right depends on the question.** “In a randomly chosen penguin, does a longer bill predict a shallower one?” Yes, weakly, because longer bills are more often Gentoo. “Within a species, do penguins with longer bills have deeper bills?” Yes, clearly. Neither correlation is an error; reporting the first as if it answered the second would be. The same structure appears in medicine, admissions and pricing data whenever groups differ in both variables.
- **A correlation matrix shows every pair, and the same trap in every cell.** Over all penguins, bill depth correlates negatively with everything else. Within Gentoo alone, all six correlations are positive, between 0.643 and 0.719: bigger penguins are bigger in every measurement. Before reading a correlation matrix, ask what groups it mixes.
- **Correlation measures linear association, nothing more.** Distance and fare correlate at 0.943 because the tariff is a straight line in distance. Distance and rating show none (−0.0015), as the generator intended. And y = x² has a Pearson correlation of zero (the printed −0.000 is rounding) although y is completely determined by x: a correlation near zero means no straight-line relationship, not no relationship.

![Within each species longer bills are deeper; pooled together, the trend reverses. data/penguins.csv · the 342 penguins with both bill measurements; lines fitted in the chart from the same points](images/04-2-within-each-species-longer-bills-are.png)

*data/penguins.csv · the 342 penguins with both bill measurements; lines fitted in the chart from the same points*

Each species' line is fitted only across the bill lengths that species has, which is why the three short lines sit inside their clouds while the dashed line runs across all of them. The slopes on the right are recomputed in the chart from the same points as the program's, and agree with its output.

## [L3] Exploring without fooling yourself

Exploration means looking at many things, and among many things some will look remarkable by chance. A test at the 5% level is wrong one time in twenty when there is nothing to find; look at 140 slices of the data and about 7 will pass it. If you then report the slices that passed, with their p-values, as if they had been your hypotheses from the start, you are reporting noise. The statisticians Andrew Gelman and Eric Loken called the many decisions an analyst makes along the way “the garden of forking paths”: even without running many tests deliberately, choosing which comparison to make after seeing the data has the same effect.

The rides are the perfect test bed, because the generator gave every ride the same rating distribution: every pattern in the ratings is noise by construction. The program splits the rated rides at random into an explore half and a confirm half, cuts the explore half into 140 segments (5 cities × 7 weekdays × 4 parts of the day), tests each segment's mean rating against the overall mean, and then looks up the most impressive segments in the confirm half.

```python
"""Chapter 3.4, layer 3: exploring many slices finds patterns that are not there, unless you hold data back."""

import numpy as np
import polars as pl
from scipy import stats

rides = pl.read_parquet(
    "data/rides.parquet", columns=["ride_id", "city", "start", "rating"]
).drop_nulls("rating")
rng = np.random.default_rng(3)
rides = rides.with_columns(
    half=pl.Series(np.where(rng.random(rides.height) < 0.5, "explore", "confirm")),
    weekday=pl.col("start").dt.strftime("%a"),
    part_of_day=pl.when(pl.col("start").dt.hour() < 6)
    .then(pl.lit("night"))
    .when(pl.col("start").dt.hour() < 12)
    .then(pl.lit("morning"))
    .when(pl.col("start").dt.hour() < 18)
    .then(pl.lit("afternoon"))
    .otherwise(pl.lit("evening")),
)
SEGMENT = ["city", "weekday", "part_of_day"]


def segment_tests(df: pl.DataFrame) -> pl.DataFrame:
    """Mean rating of every segment, and a z-test of the difference from the overall mean."""
    overall, sd = df["rating"].mean(), df["rating"].std()
    return (
        df.group_by(SEGMENT)
        .agg(n=pl.len(), mean=pl.col("rating").mean())
        .with_columns(z=(pl.col("mean") - overall) / (sd / pl.col("n").sqrt()))  # type: ignore[operator]
        .with_columns(
            p=pl.col("z").map_batches(
                lambda z: pl.Series(2 * stats.norm.sf(np.abs(z.to_numpy())))
            )
        )
    )


explore = segment_tests(rides.filter(pl.col("half") == "explore"))
confirm = segment_tests(rides.filter(pl.col("half") == "confirm"))
k = explore.height
print(
    f"1. {rides.height:,} rated rides; the generator gave every segment the same rating distribution"
)
print(
    f"   segments (city x weekday x part of day): {k}, about {np.mean(explore['n'].to_numpy()):,.0f} explore rides each"
)
print(
    f"   'significant' at p < 0.05: {(explore['p'] < 0.05).sum()}; expected by chance alone: {0.05 * k:.1f}"
)
print(
    f"   significant after Bonferroni (p < 0.05 / {k} = {0.05 / k:.5f}): {(explore['p'] < 0.05 / k).sum()}"
)

top = (
    explore.sort("z", descending=True)
    .head(5)
    .join(confirm, on=SEGMENT, suffix="_confirm", maintain_order="left")
)
print(
    "2. the five best-rated segments in the explore half, and the same segments in the confirm half:"
)
for row in top.iter_rows(named=True):
    seg = f"{row['city']} {row['weekday']} {row['part_of_day']}"
    print(
        f"   {seg:<26} explore mean {row['mean']:.3f} (z {row['z']:+.2f}, p {row['p']:.4f})"
        f"   confirm mean {row['mean_confirm']:.3f} (z {row['z_confirm']:+.2f})"
    )
both = explore.join(confirm, on=SEGMENT, suffix="_c")
print(
    f"3. correlation of segment z-scores between the two halves: {np.corrcoef(both['z'], both['z_c'])[0, 1]:+.3f}"
)
```

Output (`python3 ch3_4_discipline.py`):

```text
1. 849,792 rated rides; the generator gave every segment the same rating distribution
   segments (city x weekday x part of day): 140, about 3,033 explore rides each
   'significant' at p < 0.05: 5; expected by chance alone: 7.0
   significant after Bonferroni (p < 0.05 / 140 = 0.00036): 0
2. the five best-rated segments in the explore half, and the same segments in the confirm half:
   Valencia Thu morning       explore mean 3.092 (z +2.72, p 0.0064)   confirm mean 3.058 (z +1.66)
   Porto Sat evening          explore mean 3.071 (z +2.53, p 0.0113)   confirm mean 2.988 (z -0.41)
   Lisbon Thu morning         explore mean 3.039 (z +2.08, p 0.0375)   confirm mean 2.986 (z -0.67)
   Porto Thu evening          explore mean 3.052 (z +1.90, p 0.0570)   confirm mean 2.968 (z -1.07)
   Madrid Tue afternoon       explore mean 3.032 (z +1.88, p 0.0598)   confirm mean 2.992 (z -0.37)
3. correlation of segment z-scores between the two halves: -0.061
```

**Reading it.**

- **Five “discoveries” in pure noise.** Five of the 140 segments differ from the overall rating with p below 0.05; about seven were expected by chance alone. Each of them, written up on its own, would read like a finding: “riders in Valencia rate Thursday mornings higher, p = 0.0064”.
- **Correcting for the number of tests removes all of them.** The Bonferroni correction divides the 5% threshold by the number of tests, here to 0.00036, and no segment comes close. Bonferroni is strict (it controls the chance of even one false finding), and gentler corrections exist, such as the Benjamini–Hochberg procedure, which controls the share of false findings among those reported. Any of them is better than none.
- **The confirm half is the honest test.** Four of the five best segments in the explore half fall to or below the overall mean in the confirm half. The top one, Valencia on Thursday mornings, stays slightly high (z = +1.66), which is what chance also produces now and then; a single lucky replication is exactly why the confirm data must be used once, for the hypotheses you chose before looking at it. This pull towards the average when an extreme result is measured again is regression to the mean.
- **Across all 140 segments the two halves do not agree at all.** The correlation between a segment's z-score in one half and in the other is −0.061. If the segments really differed, the halves would agree, and this one number is a useful check on any “segment analysis”: split the data, compute the segment statistics twice, and see whether they correlate.
- **The working rule is to explore on one part and confirm on another.** Look as freely as you like in an exploration sample; write down what you think you found; then test only those hypotheses, once, on data you have not touched. Chapter [3.6](06-splitting-and-validation.md) makes the same idea the basis of every honest model evaluation, where the confirm half is called the test set. Real data will also contain real effects; the discipline does not stop you finding them, it stops you finding the ones that are not there.

## [L3] Summaries in one pass, and in parts

Every summary so far was computed with the whole column in memory. At company scale the data is too large for that, or it is split across many files and machines, or it arrives as a stream that never ends. Two ideas make summaries work there. The first is to compute in one pass, updating a few running numbers as each value arrives and never storing the values. The second is to compute each part separately and merge the parts' summaries, which is how a warehouse or a cluster computes a mean over billions of rows (chapter [3.8](08-data-at-scale.md)).

For counts, sums, minimums and maximums both are obvious. For the variance they are not: the formula from Part I, mean of squares minus square of the mean, is exact on paper and loses all its digits on a computer when the values are large and close together. The safe one-pass method is due to B. P. Welford (1962); Philippe Pébay (2008) extended it to the third and fourth moments, and gave formulas for merging two parts, generalizing a variance merge by Chan, Golub and LeVeque (1979). The Rust crate `rust/ch3_4` implements both, tests them, and summarizes the distance of a million rides from the CSV file in one pass.

```rust
//! Chapter 3.4: summary statistics in one pass, and how to combine partial results.

/// Running moments of a stream of numbers (Welford's method, extended to the third and fourth moments).
#[derive(Debug, Clone, Copy, Default, PartialEq)]
pub struct Moments {
    pub n: u64,
    pub mean: f64,
    m2: f64, // sum of squared deviations from the mean
    m3: f64,
    m4: f64,
    pub min: f64,
    pub max: f64,
}

impl Moments {
    /// Add one value, updating every moment without storing the data.
    pub fn push(&mut self, x: f64) {
        let n1 = self.n as f64;
        self.n += 1;
        let n = self.n as f64;
        let delta = x - self.mean;
        let d_n = delta / n;
        let d_n2 = d_n * d_n;
        let term1 = delta * d_n * n1;
        self.mean += d_n;
        self.m4 +=
            term1 * d_n2 * (n * n - 3.0 * n + 3.0) + 6.0 * d_n2 * self.m2 - 4.0 * d_n * self.m3;
        self.m3 += term1 * d_n * (n - 2.0) - 3.0 * d_n * self.m2;
        self.m2 += term1;
        if self.n == 1 {
            (self.min, self.max) = (x, x);
        } else {
            (self.min, self.max) = (self.min.min(x), self.max.max(x));
        }
    }

    /// Combine the moments of two separate parts into the moments of both together.
    pub fn merge(&self, o: &Moments) -> Moments {
        if self.n == 0 {
            return *o;
        }
        if o.n == 0 {
            return *self;
        }
        let (na, nb) = (self.n as f64, o.n as f64);
        let n = na + nb;
        let d = o.mean - self.mean;
        let (d2, d3, d4) = (d * d, d * d * d, d * d * d * d);
        let m2 = self.m2 + o.m2 + d2 * na * nb / n;
        let m3 = self.m3
            + o.m3
            + d3 * na * nb * (na - nb) / (n * n)
            + 3.0 * d * (na * o.m2 - nb * self.m2) / n;
        let m4 = self.m4
            + o.m4
            + d4 * na * nb * (na * na - na * nb + nb * nb) / (n * n * n)
            + 6.0 * d2 * (na * na * o.m2 + nb * nb * self.m2) / (n * n)
            + 4.0 * d * (na * o.m3 - nb * self.m3) / n;
        Moments {
            n: self.n + o.n,
            mean: self.mean + d * nb / n,
            m2,
            m3,
            m4,
            min: self.min.min(o.min),
            max: self.max.max(o.max),
        }
    }

    /// Sample variance (divides by n - 1).
    pub fn variance(&self) -> f64 {
        self.m2 / (self.n as f64 - 1.0)
    }

    /// Skewness, as scipy.stats.skew computes it by default.
    pub fn skewness(&self) -> f64 {
        (self.n as f64).sqrt() * self.m3 / self.m2.powf(1.5)
    }

    /// Excess kurtosis, as scipy.stats.kurtosis computes it by default.
    pub fn kurtosis(&self) -> f64 {
        self.n as f64 * self.m4 / (self.m2 * self.m2) - 3.0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn two_pass(x: &[f64]) -> (f64, f64, f64, f64) {
        let n = x.len() as f64;
        let mean = x.iter().sum::<f64>() / n;
        let m = |p: i32| x.iter().map(|v| (v - mean).powi(p)).sum::<f64>();
        (
            mean,
            m(2) / (n - 1.0),
            n.sqrt() * m(3) / m(2).powf(1.5),
            n * m(4) / (m(2) * m(2)) - 3.0,
        )
    }

    fn moments(x: &[f64]) -> Moments {
        let mut m = Moments::default();
        x.iter().for_each(|&v| m.push(v));
        m
    }

    #[test]
    fn one_pass_matches_two_passes() {
        let x: Vec<f64> = (0..1000)
            .map(|i| ((i * 37 % 101) as f64).powf(1.3))
            .collect();
        let m = moments(&x);
        let (mean, var, skew, kurt) = two_pass(&x);
        for (a, b) in [
            (m.mean, mean),
            (m.variance(), var),
            (m.skewness(), skew),
            (m.kurtosis(), kurt),
        ] {
            assert!((a - b).abs() < 1e-9 * b.abs().max(1.0), "{a} vs {b}");
        }
    }

    #[test]
    fn merging_parts_equals_one_pass() {
        let x: Vec<f64> = (0..999)
            .map(|i| (i as f64 * 0.37).sin() * 10.0 + i as f64 * 0.01)
            .collect();
        let whole = moments(&x);
        let merged = moments(&x[..123])
            .merge(&moments(&x[123..600]))
            .merge(&moments(&x[600..]));
        assert_eq!(merged.n, whole.n);
        assert!((merged.mean - whole.mean).abs() < 1e-12);
        assert!((merged.variance() / whole.variance() - 1.0).abs() < 1e-12);
        assert!((merged.skewness() - whole.skewness()).abs() < 1e-9);
        assert!((merged.kurtosis() - whole.kurtosis()).abs() < 1e-9);
        assert_eq!((merged.min, merged.max), (whole.min, whole.max));
    }

    #[test]
    fn large_offset_does_not_lose_precision() {
        // The textbook formula sum(x^2)/n - mean^2 fails here; Welford's does not
        let x: Vec<f64> = (0..1000).map(|i| 1e9 + (i % 10) as f64).collect();
        let (_, var, _, _) = two_pass(&x);
        assert!((moments(&x).variance() - var).abs() < 1e-6);
        let n = x.len() as f64;
        let naive =
            (x.iter().map(|v| v * v).sum::<f64>() / n - (x.iter().sum::<f64>() / n).powi(2)) * n
                / (n - 1.0);
        assert!((naive - var).abs() > 1.0, "naive {naive} vs {var}");
    }
}
```

```rust
//! Chapter 3.4: summarize a million rides per city in one pass over the CSV, then combine the parts.

use ch3_4::Moments;
use std::collections::BTreeMap;
use std::error::Error;
use std::time::Instant;

fn main() -> Result<(), Box<dyn Error>> {
    let t0 = Instant::now();
    let mut reader = csv::Reader::from_path("../../python/data/rides.csv")?;
    let headers = reader.headers()?.clone();
    let col = |name: &str| {
        headers
            .iter()
            .position(|h| h == name)
            .ok_or(format!("no column {name}"))
    };
    let (city, km) = (col("city")?, col("distance_km")?);
    let mut by_city: BTreeMap<String, Moments> = BTreeMap::new();
    let mut record = csv::StringRecord::new();
    while reader.read_record(&mut record)? {
        let x: f64 = record[km].parse()?;
        match by_city.get_mut(&record[city]) {
            Some(m) => m.push(x),
            None => {
                let mut m = Moments::default();
                m.push(x);
                by_city.insert(record[city].to_string(), m);
            }
        }
    }
    // The whole dataset's moments, from the five cities' moments alone
    let all = by_city
        .values()
        .fold(Moments::default(), |acc, m| acc.merge(m));
    let elapsed = t0.elapsed().as_secs_f64() * 1e3;

    let mut out = csv::Writer::from_path("../../python/data/stats_rust.csv")?;
    out.write_record([
        "city", "n", "mean", "variance", "skewness", "kurtosis", "min", "max",
    ])?;
    println!(
        "{:<9} {:>7} {:>7} {:>8} {:>6} {:>8} {:>5} {:>6}",
        "city", "n", "mean", "variance", "skew", "kurtosis", "min", "max"
    );
    for (name, m) in by_city.iter().chain([(&"all".to_string(), &all)]) {
        println!(
            "{name:<9} {:>7} {:>7.4} {:>8.4} {:>6.3} {:>8.3} {:>5.2} {:>6.2}",
            m.n,
            m.mean,
            m.variance(),
            m.skewness(),
            m.kurtosis(),
            m.min,
            m.max
        );
        let fields = [
            m.mean,
            m.variance(),
            m.skewness(),
            m.kurtosis(),
            m.min,
            m.max,
        ];
        let mut row = vec![name.clone(), m.n.to_string()];
        row.extend(fields.iter().map(|v| format!("{v:.17e}")));
        out.write_record(&row)?;
    }
    out.flush()?;
    println!(
        "one pass over {} rides, then 5 merges: {elapsed:.0} ms",
        all.n
    );
    Ok(())
}
```

Output (`cargo run --release` in `rust/ch3_4`, the fourth of four runs), then `cargo test --release`:

```text
city            n    mean variance   skew kurtosis   min    max
Lisbon     299855  3.2546   4.5957  2.259   10.221  0.13  44.96
Madrid     349767  3.2540   4.5677  2.256   10.108  0.18  35.45
Porto      150235  3.2558   4.6133  2.304   10.604  0.18  37.83
Seville     99963  3.2642   4.6721  2.336   11.432  0.17  38.57
Valencia   100180  3.2518   4.6478  2.403   12.323  0.23  45.72
all       1000000  3.2553   4.6014  2.287   10.580  0.13  45.72
one pass over 1000000 rides, then 5 merges: 111 ms

test tests::large_offset_does_not_lose_precision ... ok
test tests::merging_parts_equals_one_pass ... ok
test tests::one_pass_matches_two_passes ... ok
```

**Reading it.**

- **The “all” row was never computed from the rides.** It was merged from the five cities' summaries alone, and it matches the one-pass statistics of the distributions layer: mean 3.2553 (printed there as 3.26), skewness 2.287 and kurtosis 10.580 (printed as +2.29 and +10.58). The exercise check program compares every number in this table with NumPy and SciPy computing from the full columns: the largest relative difference is 3.1 × 10⁻¹⁴.
- **Merging is what makes summaries scale.** Each city's summary is seven numbers, whatever the number of rides. Summaries of files, days or machines can be computed where the data lives, sent anywhere, and merged in any order, which is the map-reduce pattern behind distributed query engines. The same works for counts and sums, but not for medians or exact quantiles: those need the data, or an approximate sketch such as the t-digest, which is why large systems often report approximate quantiles.
- **The textbook variance formula fails, and the test proves it.** For 1,000 values near 10⁹ that vary by at most 9, the mean of squares minus the square of the mean is off by more than 1 (the true variance is about 8.3), because both terms are around 10¹⁸ and their difference falls below the precision of a 64-bit float (chapter [1.12](../part-01-mathematical-foundations/12-numerical-computing.md), Numerical computing). Welford's update works with deviations from the running mean, which stay small.
- **One pass over the CSV took 111 to 158 ms** in the three runs after a first run of 490 ms that included reading the file from disk into the operating system's cache. The program parses only the two columns it needs from each record and keeps nothing but five summaries in memory, so the same code would summarize a file far larger than the machine's memory.

## Summary

- Start every dataset the same way: size, types, a few rows, `describe()`, the obvious groups, and a crosstab of the categorical columns. The crosstab shows the design of the data, such as species that were only measured on one island.
- A mean and a standard deviation describe only one-humped, symmetric data. Skewness measures asymmetry and kurtosis heavy tails or flat tops; a histogram shows both at once. A two-humped distribution is usually a mixture of groups, and its mean describes none of them.
- For skewed quantities, report the median as the typical value, and robust spreads such as the IQR; one extreme value can move the mean and the standard deviation a long way and the median and IQR not at all. Logarithms often make right-skewed data symmetric.
- A correlation measures linear association only. Anscombe's quartet has four identical sets of summary numbers and four different pictures; y = x² has zero correlation with x. Plot before you summarize.
- A third variable can reverse a relationship (Simpson's paradox): bill depth falls with bill length across penguins and rises within every species. Ask which groups a correlation mixes before interpreting it.
- Looking at many slices finds patterns in pure noise: 5 of 140 segments were “significant” in data with no effects at all, and none survived a confirm half or a Bonferroni correction. Explore on one part of the data and confirm on another.
- Means, variances, skewness and kurtosis can be computed in one pass and merged across parts with Welford's and Pébay's formulas, which is how they scale to data that does not fit in memory; the textbook variance formula loses all precision for large values.

## Cheat sheet

| Task | Code |
| --- | --- |
| Summary of every column | `df.describe()` |
| Statistics by group | `df.group_by("g").agg(pl.col(c).mean(), pl.col(c).std(), n=pl.len())` |
| Crosstab of two categories | `df.pivot(on="b", index="a", values="b", aggregate_function="len").fill_null(0)` |
| Histogram counts | `np.histogram(x, bins=edges)[0]` |
| Skewness, excess kurtosis | `scipy.stats.skew(x)`, `scipy.stats.kurtosis(x)` |
| Robust spread | `np.subtract(*np.quantile(x, [0.75, 0.25]))` (IQR) |
| Pearson, Spearman | `scipy.stats.pearsonr(x, y)[0]`, `scipy.stats.spearmanr(x, y)[0]` |
| Correlation matrix | `df.select(cols).drop_nulls().corr()` |
| Within-group correlation | loop over `df.group_by("g")` and correlate inside each group |
| z-test of a group mean | `z = (mean_g - mean) / (sd / sqrt(n_g))`, `p = 2 * scipy.stats.norm.sf(abs(z))` |
| Bonferroni threshold | `0.05 / number_of_tests` |
| Explore and confirm halves | `np.where(rng.random(n) < 0.5, "explore", "confirm")` |
| One-pass moments (Rust) | `let mut m = Moments::default(); m.push(x); m.merge(&other)` |

## Exercises

**L1.1.** Summarize the body mass of the Chinstrap penguins (mean, median, standard deviation, IQR). Then compare the mean mass of males and females within each species.

**L1.2.** Which island has the heaviest penguins on average? Is that a fact about the island?

**L2.3.** Compute Pearson's and Spearman's correlation between flipper length and body mass, for all penguins and for each species. What does the comparison show?

**L2.4.** For each of Anscombe's four datasets, find the single point whose removal changes the fitted slope the most.

**L3.5.** Take 100,000 rated rides and split them into two groups at random, 1,000 times. Test the difference in mean rating each time with a t-test. How many tests give p < 0.05, and how are the 1,000 p-values distributed?

**Answer sketches.** The numbers come from `ch3_4_exercise_check.py`, whose output is saved as `ch3_4_exercise_check.out`.

- **L1.1.** Chinstrap mass: mean 3,733.1 g, median 3,700.0 g, standard deviation 384.3 g, IQR 462.5 g. Males are heavier in every species: Adelie 4,043.5 g against 3,368.8 g, Chinstrap 3,939.0 g against 3,527.2 g, Gentoo 5,484.8 g against 4,679.7 g. Sex is a second grouping that the species summary of the first-look layer mixed together.
- **L1.2.** Biscoe, at 4,716.0 g, against 3,712.9 g on Dream and 3,706.4 g on Torgersen. But only Biscoe has Gentoo penguins. Looking at Adelie alone, the one species on all three islands, the means are 3,709.7 g (Biscoe), 3,688.4 g (Dream) and 3,706.4 g (Torgersen): no difference worth the name. The island effect was a species effect, the confounding of the first-look crosstab in numbers.
- **L2.3.** Overall, Pearson 0.871 and Spearman 0.840. Within species, the correlations are much weaker: Adelie 0.468 and 0.475, Chinstrap 0.642 and 0.670, Gentoo 0.703 and 0.717. Here mixing the groups does not reverse the relationship, as with bills, but exaggerates it: part of the overall correlation comes from Gentoo being large in both measurements. Pearson and Spearman agree within each species, so the relationships are close to straight lines.
- **L2.4.** Set I: removing (13, 7.58) moves the slope from 0.500 to 0.592, a modest change, as expected for well-behaved data. Set II: removing (4, 3.10) gives 0.373, because a straight line is the wrong shape for a curve. Set III: removing the outlier (13, 12.74) gives 0.345, the slope of the almost perfect line the other ten points lie on. Set IV: removing (19, 12.50) leaves ten points all at x = 8, so no slope can be fitted at all: the whole relationship rests on one point. Checking how much each point moves a result is called influence analysis, and Part XII returns to it.
- **L3.5.** 47 of the 1,000 tests give p < 0.05 and 8 give p < 0.01, close to the 50 and 10 expected; none gets below 0.00005, the Bonferroni threshold for 1,000 tests. The p-values spread evenly over the interval from 0 to 1: each tenth holds between 83 and 117 of them. When there is no effect, every p-value is equally likely, so p < 0.05 happens 5% of the time by definition. A pile-up of small p-values is the sign of a real effect; a single small p-value among many tests is not.

## Interview questions

**L1. When would you report the median instead of the mean?** When the distribution is skewed or may contain extreme or erroneous values: incomes, prices, durations, distances. The median is the typical value and is robust to a few extremes; the mean is still the right number when totals matter, such as total kilometres or revenue. Reporting both, with the IQR, is often best.

**L1. What does a histogram show that the mean and standard deviation do not?** The shape: whether there is one peak or several, whether one tail is longer than the other, whether there are gaps, spikes at particular values (a placeholder, a rounding habit) or outliers. Two humps usually mean two groups mixed together.

**L2. What is Simpson's paradox? Give an example.** A relationship that holds within every group reverses, or disappears, when the groups are combined, because the groups differ in both variables. In the Palmer penguins, bill depth falls with bill length overall but rises with it within each species, because Gentoo penguins have long, shallow bills. The question being asked decides which relationship is relevant.

**L2. What is the difference between Pearson's and Spearman's correlation?** Pearson's measures how well a straight line fits the values; Spearman's is Pearson's applied to the ranks, so it measures any consistently increasing or decreasing relationship and is less affected by outliers. A large gap between them points to curvature or influential points.

**L2. Does a correlation of zero mean the variables are independent?** No. It means there is no linear relationship. y = x² over a symmetric range has a correlation of zero with x, although y is a function of x. Independence implies zero correlation, not the other way round.

**L3. You analysed 50 customer segments and found three with significantly higher churn. What do you do before reporting it?** Recognize the multiple-comparisons problem: with 50 tests at 5%, about 2.5 false positives are expected. Apply a correction (Bonferroni, or Benjamini–Hochberg to control the false discovery rate), and, better, test the three segments on held-out data or a later period that played no part in finding them. Report how many segments were examined, not just the ones that passed.

**L3. How would you compute the variance of a column spread across a thousand files?** Compute, for each file, the count, mean and sum of squared deviations from that file's mean (Welford's method, in one pass), then merge the files' summaries pairwise with the Chan–Golub–LeVeque formula. Avoid accumulating sums of squares and subtracting the squared mean, which loses precision badly when the values are large compared with their spread. Medians and quantiles cannot be merged exactly this way; use approximate sketches such as the t-digest.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1 | John W. Tukey, *Exploratory Data Analysis* (Addison-Wesley, 1977) | The book that defined the field, still full of practical methods |
| L1 | F. J. Anscombe, “Graphs in Statistical Analysis”, *The American Statistician* 27(1) (1973) | The quartet and the argument for plotting, in five pages |
| L2 | Hadley Wickham, Mine Çetinkaya-Rundel and Garrett Grolemund, *R for Data Science*, 2nd edition, the chapter on exploratory data analysis (free at r4ds.hadley.nz) | A clear workflow for EDA; the ideas carry over from R to Python unchanged |
| L2 | E. H. Simpson, “The Interpretation of Interaction in Contingency Tables”, *Journal of the Royal Statistical Society, Series B* 13(2) (1951) | The paper behind the paradox |
| L3 | Andrew Gelman and Eric Loken, “The Statistical Crisis in Science”, *American Scientist* 102(6) (2014) | The garden of forking paths, and why it fools honest analysts |
| L3 | Yoav Benjamini and Yosef Hochberg, “Controlling the False Discovery Rate”, *Journal of the Royal Statistical Society, Series B* 57(1) (1995) | The standard alternative to Bonferroni when many tests are run |
| L3 | Philippe Pébay, “Formulas for Robust, One-Pass Parallel Computation of Covariances and Arbitrary-Order Statistical Moments”, Sandia report SAND2008-6212 (2008) | The update and merge formulas used in the Rust layer |
| L3 | Ted Dunning and Otmar Ertl, “Computing Extremely Accurate Quantiles Using t-Digests” (arXiv:1902.04023) | How large systems compute approximate quantiles in one pass |

---

[Contents](../README.md) · [Part III](README.md) · [← 3.3 Cleaning data](03-cleaning-data.md) · [3.5 Feature engineering →](05-feature-engineering.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
