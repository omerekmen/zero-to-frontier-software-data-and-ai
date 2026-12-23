# 2.4 Tabular data tools

[Contents](../README.md) · [Part II](README.md) · [← 2.3 NumPy and vectorization](03-numpy-and-vectorization.md) · [2.5 Visualization →](05-visualization.md) · [Code](code/)

Most machine learning data starts life as a table: one row per event, customer or image, one column per measurement. This chapter covers the two DataFrame libraries that handle such tables in Python. pandas is the long-standing standard that nearly every tutorial and codebase uses; Polars is a newer library written in Rust, with a stricter, expression-based API and a query optimizer. The chapter teaches both side by side on one synthetic dataset of a million taxi rides, so that you can read either and choose with numbers in hand.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | DataFrames; Loading and saving; Missing values and types; Reshaping; Joining | Load, clean, reshape and combine tables in pandas or Polars, and choose the right file format |
| L3 | Aggregating; Lazy queries and speed | Build grouped and time-windowed features without leaking information, and make large queries fast |

**Prerequisites.** Chapters [2.2](02-python-for-ml.md) and [2.3](03-numpy-and-vectorization.md); DataFrame columns are NumPy-like arrays, so views, dtypes and vectorization carry over. The leakage discussion uses the train and test split from Part I 1.8.

**The data.** `ch2_4_make_data.py` generates 1,000,000 rides in five cities over 90 days, with distance, duration, fare, payment method and a rating that 15% of riders leave blank, plus a small table of city tariffs. It writes them as CSV and Parquet into a `data/` folder in 3 to 5 seconds; every script in this chapter reads those files, and the seed makes them identical on any machine.

## [L2] DataFrames

A *DataFrame* is a table stored column by column: each column is one typed array, much like a NumPy array, and all columns have the same length. Storing by column means an operation on one column, such as averaging the fares, reads only that column's memory and runs as vectorized code.

The two libraries share that model and differ in style.

|  | pandas | Polars |
| --- | --- | --- |
| Written in | Python, C and Cython on NumPy arrays, with optional Arrow storage | Rust, on Apache Arrow memory |
| Row labels | An index on every table | None; rows are positions |
| Style | Methods and indexing: `df.loc[mask, cols]`, `df["col"]` | Expressions: `pl.col("fare") * 2`, combined in `select`, `filter`, `with_columns` |
| Execution | Eager, one step at a time, mostly one core | Eager or lazy; lazy queries are optimized first, and both modes use all cores |
| Version tested | 3.1.2 | 2.2.0 |

The script below loads the rides with both libraries and runs the same query: Madrid rides over 10 km, with a derived speed, fastest first.

```python
"""Chapter 2.4: the same table steps in pandas and in Polars."""

import pandas as pd
import polars as pl

pd.set_option("display.width", 120)
pl.Config.set_tbl_width_chars(120)

# Load the same file with both libraries
pdf = pd.read_parquet("data/rides.parquet")
plf = pl.read_parquet("data/rides.parquet")
print("1. shape:", pdf.shape, "|", plf.shape)
print("   pandas dtypes:", dict(pdf.dtypes.astype(str)))
print("   Polars schema:", dict(plf.schema))

# Select, filter, derive and sort: long Madrid rides, fastest first
print("2. pandas:")
fast_pd = (
    pdf.loc[
        (pdf["city"] == "Madrid") & (pdf["distance_km"] > 10),
        ["ride_id", "distance_km", "duration_min"],
    ]
    .assign(speed_kmh=lambda d: d["distance_km"] / (d["duration_min"] / 60))
    .sort_values("speed_kmh", ascending=False)
    .head(3)
)
print(fast_pd.to_string(index=False))

print("   Polars:")
fast_pl = (
    plf.filter((pl.col("city") == "Madrid") & (pl.col("distance_km") > 10))
    .select("ride_id", "distance_km", "duration_min")
    .with_columns(speed_kmh=pl.col("distance_km") / (pl.col("duration_min") / 60))
    .sort("speed_kmh", descending=True)
    .head(3)
)
print(fast_pl)

# Summary statistics
print("3. fare_eur, pandas describe():")
print(pdf["fare_eur"].describe().round(2).to_string())
print("   rides per city, Polars:")
print(plf["city"].value_counts().sort("city"))
```

Output:

```text
1. shape: (1000000, 8) | (1000000, 8)
   pandas dtypes: {'ride_id': 'int64', 'city': 'str', 'start': 'datetime64[us]', 'distance_km': 'float64', 'duration_min': 'float64', 'fare_eur': 'float64', 'payment': 'str', 'rating': 'Int64'}
   Polars schema: {'ride_id': Int64, 'city': String, 'start': Datetime(time_unit='us', time_zone=None), 'distance_km': Float64, 'duration_min': Float64, 'fare_eur': Float64, 'payment': String, 'rating': Int64}
2. pandas:
 ride_id  distance_km  duration_min  speed_kmh
  243784        20.13          42.9  28.153846
   86516        22.68          49.3  27.602434
  564585        17.30          37.8  27.460317
   Polars:
shape: (3, 4)
┌─────────┬─────────────┬──────────────┬───────────┐
│ ride_id ┆ distance_km ┆ duration_min ┆ speed_kmh │
│ ---     ┆ ---         ┆ ---          ┆ ---       │
│ i64     ┆ f64         ┆ f64          ┆ f64       │
╞═════════╪═════════════╪══════════════╪═══════════╡
│ 243784  ┆ 20.13       ┆ 42.9         ┆ 28.153846 │
│ 86516   ┆ 22.68       ┆ 49.3         ┆ 27.602434 │
│ 564585  ┆ 17.3        ┆ 37.8         ┆ 27.460317 │
└─────────┴─────────────┴──────────────┴───────────┘
3. fare_eur, pandas describe():
count    1000000.00
mean           6.45
std            2.23
min            2.50
25%            4.97
50%            5.96
75%            7.35
max           46.13
   rides per city, Polars:
shape: (5, 2)
┌──────────┬────────┐
│ city     ┆ count  │
│ ---      ┆ ---    │
│ str      ┆ u32    │
╞══════════╪════════╡
│ Lisbon   ┆ 299855 │
│ Madrid   ┆ 349767 │
│ Porto    ┆ 150235 │
│ Seville  ┆ 99963  │
│ Valencia ┆ 100180 │
└──────────┴────────┘
```

**Reading it.** Both libraries found the same three rides, so the habits transfer; the differences are in style. pandas selects rows and columns in one `.loc[...]` with a boolean mask, adds a column with `assign` and a function of the frame, and keeps an index (dropped here when printing). Polars names each step, `filter`, `select`, `with_columns`, `sort`, and builds new columns from *expressions* such as `pl.col("distance_km") / (pl.col("duration_min") / 60)`, which describe a computation without running it, so the library can plan and parallelize it. The dtype line shows pandas 3.0's defaults: text columns are the new `str` type rather than generic Python objects, timestamps have microsecond resolution, and the rating column uses `Int64`, a capital-I integer type that can hold missing values; the Missing values layer explains why that matters. Polars's schema shows the same information in Arrow's terms.

## [L2] Loading and saving

The file format decides how fast data loads and how much of its meaning survives the trip. CSV is plain text: every program can read it, but numbers must be parsed from characters on every load, and the file records no types at all. *Parquet* is a binary, column-oriented format: each column is stored together, compressed, with its type and statistics in the file, so a reader can load only the columns it needs. This is the generator that wrote both files:

```python
"""Chapter 2.4: generate a synthetic ride-hailing dataset (1 million rides)."""

from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
out = Path("data")
out.mkdir(exist_ok=True)

cities = pd.DataFrame(
    {
        "city": ["Lisbon", "Porto", "Madrid", "Seville", "Valencia"],
        "country": ["Portugal", "Portugal", "Spain", "Spain", "Spain"],
        "base_fare_eur": [3.25, 3.00, 3.50, 2.90, 3.10],
        "per_km_eur": [0.95, 0.90, 1.10, 0.85, 0.92],
    }
)

n = 1_000_000
city = rng.choice(cities["city"].to_numpy(), size=n, p=[0.3, 0.15, 0.35, 0.1, 0.1])
start = pd.Timestamp("2026-01-01") + pd.to_timedelta(
    rng.integers(0, 90 * 86_400, n), unit="s"
)
distance = np.round(rng.lognormal(mean=1.0, sigma=0.6, size=n), 2)
duration = np.round(distance * rng.uniform(2.0, 4.0, n) + rng.uniform(2, 6, n), 1)
lookup = cities.set_index("city")
fare = (
    lookup.loc[city, "base_fare_eur"].to_numpy()
    + lookup.loc[city, "per_km_eur"].to_numpy() * distance
    + rng.normal(0, 0.5, n)
)
payment = rng.choice(["card", "cash"], size=n, p=[0.8, 0.2])
rating = pd.array(rng.integers(1, 6, n), dtype="Int64")
rating[rng.random(n) < 0.15] = pd.NA  # 15% of riders leave no rating

rides = pd.DataFrame(
    {
        "ride_id": np.arange(n),
        "city": city,
        "start": start,
        "distance_km": distance,
        "duration_min": duration,
        "fare_eur": np.round(np.maximum(fare, 2.5), 2),
        "payment": payment,
        "rating": rating,
    }
)

cities.to_csv(out / "cities.csv", index=False)
rides.to_csv(out / "rides.csv", index=False)
rides.to_parquet(out / "rides.parquet", index=False)
for p in sorted(out.iterdir()):
    print(f"{p.name:<14} {p.stat().st_size / 1e6:7.1f} MB")
print(rides.head(3).to_string())
```

Output:

```text
cities.csv         0.0 MB
rides.csv         55.5 MB
rides.parquet     17.1 MB
   ride_id     city               start  distance_km  duration_min  fare_eur payment  rating
0        0   Madrid 2026-02-20 08:28:52         1.17           8.2      4.14    card       4
1        1    Porto 2026-03-04 21:25:50         2.15          10.8      4.65    card       4
2        2  Seville 2026-03-13 06:44:10         1.74           9.0      5.69    card       5
```

The next script reads both files with both libraries:

```python
"""Chapter 2.4: CSV against Parquet, in pandas and in Polars."""

import time
from collections.abc import Callable
from pathlib import Path

import pandas as pd
import polars as pl


def best_s(work: Callable[[], object], repeats: int = 3) -> float:
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        work()
        best = min(best, time.perf_counter() - start)
    return best


csv, parquet = Path("data/rides.csv"), Path("data/rides.parquet")
print(
    f"1. size on disk: CSV {csv.stat().st_size / 1e6:.1f} MB, Parquet {parquet.stat().st_size / 1e6:.1f} MB"
)

print("2. read all 8 columns of 1,000,000 rows (best of 3):")
for name, work in [
    ("pandas read_csv", lambda: pd.read_csv(csv)),
    ("pandas read_parquet", lambda: pd.read_parquet(parquet)),
    ("Polars read_csv", lambda: pl.read_csv(csv)),
    ("Polars read_parquet", lambda: pl.read_parquet(parquet)),
]:
    print(f"   {name:<22} {best_s(work) * 1000:7.0f} ms")

print("3. read 2 columns only:")
cols = ["city", "fare_eur"]
print(
    f"   pandas read_parquet    {best_s(lambda: pd.read_parquet(parquet, columns=cols)) * 1000:7.0f} ms"
)
print(
    f"   Polars read_parquet    {best_s(lambda: pl.read_parquet(parquet, columns=cols)) * 1000:7.0f} ms"
)
print(
    f"   pandas read_csv        {best_s(lambda: pd.read_csv(csv, usecols=cols)) * 1000:7.0f} ms"
)

print("4. what each format remembers about types (pandas):")
from_csv = pd.read_csv(csv, nrows=1000)
from_parquet = pd.read_parquet(parquet)
for col in ["start", "rating"]:
    print(
        f"   {col:<7} CSV -> {from_csv[col].dtype!s:<8} Parquet -> {from_parquet[col].dtype}"
    )
```

Output:

```text
1. size on disk: CSV 55.5 MB, Parquet 17.1 MB
2. read all 8 columns of 1,000,000 rows (best of 3):
   pandas read_csv             97 ms
   pandas read_parquet         57 ms
   Polars read_csv             68 ms
   Polars read_parquet         20 ms
3. read 2 columns only:
   pandas read_parquet         18 ms
   Polars read_parquet          5 ms
   pandas read_csv             71 ms
4. what each format remembers about types (pandas):
   start   CSV -> str      Parquet -> datetime64[us]
   rating  CSV -> float64  Parquet -> Int64
```

**Reading it.** Over four runs pandas took 97 to 108 ms to parse the CSV and 52 to 60 ms to read the Parquet file, about twice as fast, from a file less than a third the size. The gap used to be much wider: with pandas 3.0.5 the same CSV took 651 to 750 ms. pandas 3.1 made its default reader two to three times faster on one thread, and it now splits a large local file across cores ([What's new in 3.1.0](https://pandas.pydata.org/docs/whatsnew/v3.1.0.html)). Polars, whose reader has always worked that way, parsed the CSV in 68 to 93 ms and read the Parquet in 20 to 24 ms. Reading two of the eight columns from Parquet took 18 to 20 ms in pandas and 5 to 6 ms in Polars, since the other columns are never touched. With CSV every line must still be scanned, and `usecols` also sends pandas back to its single-threaded reader, so asking for two columns saved little (71 to 101 ms). Line 4 is the reason to prefer Parquet even when speed does not matter. From CSV, pandas sees the timestamps as plain text and the ratings as `float64`, because a missing value had to become `NaN`; Parquet stored the real types, so the data came back exactly as it was written. Save working data as Parquet, keep CSV for exchanging small files with people and other tools, and when you must read CSV, pass the types explicitly (`dtype=`, `parse_dates=` in pandas, `schema_overrides=` in Polars).

## [L2] Missing values and types

Real tables have holes: a sensor drops out, a form field is optional, a join finds no match. How a library marks a hole decides what your code does with it.

| Marker | Where | Behaves like |
| --- | --- | --- |
| `NaN` | pandas `float64` columns, and the missing marker of pandas 3's `str` columns | A float that is not equal to anything, not even itself |
| `pd.NA` | pandas nullable types: `Int64`, `boolean`, and others with a capital letter | A true “unknown” that propagates through arithmetic |
| `null` | Every Polars column, whatever its type | The Arrow null, tracked in a separate validity bitmap |

A plain NumPy integer array has no way to mark a hole, which is why pandas for years turned any integer column with one missing value into `float64`. The capital-I `Int64` type fixes that with a mask beside the data, and Polars has done it that way from the start.

```python
"""Chapter 2.4: missing values and types in pandas 3 and Polars."""

import numpy as np
import pandas as pd
import polars as pl

# 1. Three kinds of "missing" in pandas, one in Polars
s_float = pd.Series([4.0, np.nan, 5.0])
s_int = pd.Series([4, None, 5], dtype="Int64")
s_str = pd.Series(["card", None, "cash"])
print(
    "1. float:",
    s_float.tolist(),
    s_float.dtype,
    "| Int64:",
    s_int.tolist(),
    s_int.dtype,
)
print(
    "   str:",
    s_str.tolist(),
    s_str.dtype,
    "| object-free strings:",
    s_str.dtype != object,
)
p = pl.Series([4, None, 5])
print("   Polars:", p.to_list(), p.dtype, "| null count", p.null_count())

# 2. Missing values propagate, and many reductions skip them
print(
    "2. pandas mean skips NA:",
    s_int.mean(),
    "| sum:",
    s_int.sum(),
    "| NA + 1 ->",
    (s_int + 1).tolist(),
)
print("   NaN == NaN:", np.nan == np.nan, "| use isna():", s_float.isna().tolist())  # noqa: PLW0177

# 3. On the real data: count, then decide
rides = pd.read_parquet("data/rides.parquet")
missing = rides["rating"].isna()
print(f"3. ratings missing: {missing.sum():,} of {len(rides):,} ({missing.mean():.1%})")
print("   mean rating, missing skipped:", round(rides["rating"].mean(), 4))
print(
    "   missing share by payment:",
    rides.groupby("payment")["rating"]
    .agg(lambda r: round(r.isna().mean(), 4))
    .to_dict(),
)
filled = rides["rating"].fillna(rides["rating"].median())
flag = missing.astype("int8")
print(
    "   after median fill: missing",
    int(filled.isna().sum()),
    "| flag column keeps the information:",
    int(flag.sum()),
)

# 4. Types: memory, and a category for repeated strings
city_str = rides["city"]
city_cat = city_str.astype("category")
print(
    f"4. city as str: {city_str.memory_usage(deep=True) / 1e6:.1f} MB | as category: {city_cat.memory_usage(deep=True) / 1e6:.1f} MB"
)
print(
    "   int64 ids:",
    rides["ride_id"].memory_usage() // 1_000_000,
    "MB | downcast to int32:",
    rides["ride_id"].astype("int32").memory_usage() // 1_000_000,
    "MB",
)

# 5. Copy-on-Write: chained assignment no longer writes through
small = rides.head(5).copy()
small[small["city"] == "Madrid"]["fare_eur"] = 0.0  # modifies a temporary copy only
print("5. after chained assignment:", small["fare_eur"].tolist())
small.loc[small["city"] == "Madrid", "fare_eur"] = 0.0  # the correct form
print("   after .loc assignment:     ", small["fare_eur"].tolist())
```

Output, with the warning that pandas writes for section 5:

```text
1. float: [4.0, nan, 5.0] float64 | Int64: [4, <NA>, 5] Int64
   str: ['card', nan, 'cash'] str | object-free strings: True
   Polars: [4, None, 5] Int64 | null count 1
2. pandas mean skips NA: 4.5 | sum: 9 | NA + 1 -> [5, <NA>, 6]
   NaN == NaN: False | use isna(): [False, True, False]
3. ratings missing: 150,208 of 1,000,000 (15.0%)
   mean rating, missing skipped: 2.9974
   missing share by payment: {'card': 0.1501, 'cash': 0.1508}
   after median fill: missing 0 | flag column keeps the information: 150208
4. city as str: 14.2 MB | as category: 1.0 MB
   int64 ids: 8 MB | downcast to int32: 4 MB
/home/claude/part2/python/ch2_4_missing.py:76: ChainedAssignmentError: A value is being set on a copy of a DataFrame or Series through chained assignment.
Such chained assignment never works to update the original DataFrame or Series, because the intermediate object on which we are setting values always behaves as a copy (due to Copy-on-Write).

Try using '.loc[row_indexer, col_indexer] = value' instead, to perform the assignment in a single step.

See the documentation for a more detailed explanation: https://pandas.pydata.org/pandas-docs/stable/user_guide/copy_on_write.html#chained-assignment
  small[small["city"] == "Madrid"]["fare_eur"] = 0.0  # modifies a temporary copy only
5. after chained assignment: [4.14, 4.65, 5.69, 5.19, 5.06]
   after .loc assignment:      [0.0, 4.65, 5.69, 0.0, 5.06]
```

**Reading it.** Section 2 shows the two behaviours to know: arithmetic with a missing value gives a missing value, while reductions such as `mean` and `sum` skip missing entries by default, so the mean of `[4, NA, 5]` is 4.5, not unknown. Because `NaN` is not equal to itself, test for holes with `isna()`, never with `==`.

Section 3 is the workflow on real data. First count: 150,208 ratings, 15.0%, are missing. Then ask whether the holes are random; here the missing share is the same for card and cash, 15.01% against 15.08%, as it should be in generated data, but in real data a hole that tracks another column is information. If a model needs a value, fill it, for example with the median, and keep a 0/1 flag column so the model can still learn from the fact that the rating was missing. One rule from Part I 1.8 applies to every fill: compute the median on the training rows only, or the test set leaks into the training data.

Section 4 is about memory. Five city names repeated a million times take 14.2 MB as strings and 1.0 MB as a `category`, which stores each name once plus a small integer code per row; Polars has `pl.Categorical` and `pl.Enum` for the same purpose. Section 5 shows pandas 3.0's *Copy-on-Write* rule ([what's new in 3.0](https://pandas.pydata.org/docs/whatsnew/v3.0.0.html)): any indexing result behaves as a copy, so `df[mask]["col"] = value` changes a temporary and is lost, and pandas now warns exactly that. Assign in one step with `df.loc[mask, "col"] = value`.

## [L2] Reshaping

The same numbers can be laid out two ways. A *long* table has one row per observation, with columns that say what was observed: day, city, revenue. A *wide* table spreads one of those columns across the top: one row per day, one column per city. Long tables are what group-by, joins and plotting libraries expect, and what most models consume, so they are the default working shape, often called *tidy* data. Wide tables suit humans comparing cities side by side, and the matrix-like operations of 2.3, such as a correlation between columns.

![Pivot turns rows into columns; unpivot turns them back, losing nothing. The first rows of ch2_4_reshape.py's long and wide tables](images/04-1-pivot-turns-rows-into-columns-unpivot.png)

*The first rows of ch2\_4\_reshape.py's long and wide tables*

```python
"""Chapter 2.4: long and wide tables, in pandas and Polars."""

import polars as pl

rides = pl.read_parquet("data/rides.parquet")

# Long ("tidy") table: one row per day and city
long = (
    rides.filter(pl.col("city").is_in(["Lisbon", "Madrid", "Porto"]))
    .with_columns(day=pl.col("start").dt.date())
    .group_by("day", "city")
    .agg(revenue=pl.col("fare_eur").sum().round(0))
    .sort("day", "city")
)
print("1. long:", long.shape)
print(long.head(6))

# Wide table: one row per day, one column per city
wide = long.pivot(on="city", index="day", values="revenue").sort("day")
print("2. wide:", wide.shape)
print(wide.head(2))

# Back to long: unpivot (Polars) / melt (pandas)
back = wide.unpivot(index="day", variable_name="city", value_name="revenue").sort(
    "day", "city"
)
print("3. unpivot gives back the long table:", back.equals(long.select(back.columns)))

# The same pair of operations in pandas
long_pd = long.to_pandas()
wide_pd = long_pd.pivot(index="day", columns="city", values="revenue")
back_pd = wide_pd.reset_index().melt(
    id_vars="day", var_name="city", value_name="revenue"
)
print("4. pandas pivot shape", wide_pd.shape, "| melt shape", back_pd.shape)
print("   wide is handy for comparing cities day by day; correlation of daily revenue:")
print(wide_pd.corr().round(3).to_string())
print("5. pandas types after the round trip:", dict(back_pd.dtypes.astype(str)))
```

The last lines of the output (the first two tables are drawn above):

```text
3. unpivot gives back the long table: True
4. pandas pivot shape (90, 3) | melt shape (270, 3)
   wide is handy for comparing cities day by day; correlation of daily revenue:
city    Lisbon  Madrid  Porto
city                         
Lisbon   1.000   0.106  0.064
Madrid   0.106   1.000 -0.071
Porto    0.064  -0.071  1.000
5. pandas types after the round trip: {'day': 'datetime64[ms]', 'city': 'str', 'revenue': 'float64'}
```

**Reading it.** Pivoting and unpivoting are inverses: the round trip gave back exactly the long table, 270 rows from 90 days of three cities. A pivot needs each (day, city) pair to appear at most once; if pairs repeat, pandas `pivot` refuses and you need `pivot_table` with an aggregation such as `sum`. The correlation matrix is the kind of question wide tables answer in one line, and its near-zero values are what generated data should show: the cities' daily revenues move independently. Two details are worth noticing. Polars renamed `melt` to `unpivot`, and Polars 2.0 removed the old name entirely ([upgrade guide](https://docs.pola.rs/releases/upgrade/2/)), so older Polars tutorials break. And moving data between libraries can change types: the Polars `date` column arrived in pandas as `datetime64[ms]`, so check dtypes after every conversion.

## [L2] Joining

A *join* combines two tables by matching values in a key column, here attaching each city's tariff to its rides. The join type decides what happens to rows without a match.

| Type | Keeps | pandas | Polars |
| --- | --- | --- | --- |
| Inner | Only rows whose key appears in both tables | `merge(how="inner")` | `join(how="inner")` |
| Left | Every left row; missing values where the right has no match | `merge(how="left")` | `join(how="left")` |
| Full (outer) | Every row from both sides | `merge(how="outer")` | `join(how="full")` |
| Semi | Left rows that have a match, without adding columns | `left[left.key.isin(right.key)]` | `join(how="semi")` |
| Anti | Left rows that have no match | `left[~left.key.isin(right.key)]` | `join(how="anti")` |

The most important property of a join is how its row count changes. When each key appears once on the right side, a left join keeps exactly the left table's rows. When a key appears twice, every matching left row is duplicated, silently.

```python
"""Chapter 2.4: joins, the row counts they produce, and the duplicate-key trap."""

from typing import Literal

import pandas as pd
import polars as pl

rides = pl.read_parquet("data/rides.parquet")
cities = pl.read_csv("data/cities.csv")

# 1. Join types on a small example: one ride is in a city with no tariff
left = pl.DataFrame(
    {"ride_id": [1, 2, 3, 4], "city": ["Lisbon", "Madrid", "Faro", "Madrid"]}
)
right = cities.select("city", "base_fare_eur")
hows: list[Literal["inner", "left", "full", "semi", "anti"]] = [
    "inner",
    "left",
    "full",
    "semi",
    "anti",
]
for how in hows:
    out = left.join(right, on="city", how=how, coalesce=True if how == "full" else None)
    print(
        f"1. {how:<5} join: {out.height} rows, cities {sorted(out['city'].drop_nulls().to_list())}"
    )

# 2. Many rides to one city: attach tariffs and check the fares
joined = rides.join(cities, on="city", how="left", validate="m:1")
expected = pl.col("base_fare_eur") + pl.col("per_km_eur") * pl.col("distance_km")
residual = joined.select(pl.col("fare_eur") - expected).to_series().to_numpy()
print(f"2. joined {joined.height:,} rows x {joined.width} columns")
print(
    f"   fare minus tariff: mean {residual.mean():.3f}, std {residual.std(ddof=1):.3f} euros"
)

# 3. The trap: a duplicated key on the 'one' side multiplies rows silently
dup = pl.concat([cities, cities.filter(pl.col("city") == "Madrid")])
exploded = rides.join(dup, on="city", how="left")
print(
    f"3. with Madrid listed twice: {exploded.height:,} rows instead of {rides.height:,}"
)
try:
    rides.join(dup, on="city", how="left", validate="m:1")
except pl.exceptions.ComputeError as err:
    print("   Polars validate='m:1':", str(err).splitlines()[0])
try:
    rides.to_pandas().merge(
        dup.to_pandas(), on="city", how="left", validate="many_to_one"
    )
except pd.errors.MergeError as err:
    print("   pandas validate='many_to_one':", str(err).splitlines()[0])

# 4. Same join in pandas, with an indicator column for unmatched rows
m = left.to_pandas().merge(right.to_pandas(), on="city", how="left", indicator=True)
print("4. pandas left merge with indicator:")
print(m.to_string(index=False))
```

Output:

```text
1. inner join: 3 rows, cities ['Lisbon', 'Madrid', 'Madrid']
1. left  join: 4 rows, cities ['Faro', 'Lisbon', 'Madrid', 'Madrid']
1. full  join: 7 rows, cities ['Faro', 'Lisbon', 'Madrid', 'Madrid', 'Porto', 'Seville', 'Valencia']
1. semi  join: 3 rows, cities ['Lisbon', 'Madrid', 'Madrid']
1. anti  join: 1 rows, cities ['Faro']
2. joined 1,000,000 rows x 11 columns
   fare minus tariff: mean 0.000, std 0.500 euros
3. with Madrid listed twice: 1,349,767 rows instead of 1,000,000
   Polars validate='m:1': join keys did not fulfill m:1 validation
   pandas validate='many_to_one': Merge keys are not unique in right dataset; not a many-to-one merge
4. pandas left merge with indicator:
 ride_id   city  base_fare_eur    _merge
       1 Lisbon           3.25      both
       2 Madrid           3.50      both
       3   Faro            NaN left_only
       4 Madrid           3.50      both
```

**Reading it.** The small example shows every join type at once. The inner join dropped the Faro ride, which has no tariff; the left join kept it with a missing fare; the full join also added the three cities nobody rode in; the semi and anti joins split the rides into those with and without a tariff, the cleanest way to find unmatched keys. On the full data, the tariffs explain the fares exactly up to the noise the generator added: the residual has mean 0.000 and standard deviation 0.500 euros, which is the kind of sanity check worth running after every join.

Section 3 is the bug that corrupts real pipelines. One duplicated row in the city table turned a million rides into 1,349,767, every Madrid ride now counted twice, with no error; every total and every model trained on the result would be wrong. Both libraries can check the expected shape of a join and fail loudly instead: `validate="m:1"` in Polars and `validate="many_to_one"` in pandas assert that each key appears at most once on the right. Use it on every join whose shape you know, and compare row counts before and after. pandas's `indicator=True` adds a `_merge` column that labels each row `both`, `left_only` or `right_only`, which makes unmatched rows easy to count.

## [L3] Aggregating

Most features for a model are aggregates: the average fare in a city, a rider's number of trips last week, how a value compares with its group. Three operations produce them.

- **Group-by aggregation** collapses each group to one row: `group_by("city").agg(...)` in Polars, `groupby("city").agg(...)` with named aggregations in pandas.
- **Window functions** compute a group statistic but keep every row, so each ride can be compared with its city: `expr.over("city")` in Polars, `groupby(...).transform(...)` in pandas.
- **Time windows** group by calendar intervals: `group_by_dynamic("start", every="1w")` in Polars, `resample("W")` in pandas.

Aggregates are also where *leakage* most often enters a model: a feature computed with information the model will not have when it makes real predictions. Section 4 of the script shows the classic case, *target encoding*, which replaces a category with the average target value of that category.

```python
"""Chapter 2.4: group-by, window features, and target encoding without leakage."""

import numpy as np
import polars as pl

rides = pl.read_parquet("data/rides.parquet")
pdf = rides.to_pandas()

# 1. One summary row per city, in both libraries
summary_pl = (
    rides.group_by("city")
    .agg(
        rides=pl.len(),
        mean_fare=pl.col("fare_eur").mean().round(2),
        median_km=pl.col("distance_km").median(),
        cash_share=(pl.col("payment") == "cash").mean().round(3),
    )
    .sort("city")
)
summary_pd = (
    pdf.groupby("city")
    .agg(
        rides=("ride_id", "size"),
        mean_fare=("fare_eur", "mean"),
        median_km=("distance_km", "median"),
        cash_share=("payment", lambda p: (p == "cash").mean()),
    )
    .round({"mean_fare": 2, "cash_share": 3})
)
print("1. per-city summary (Polars):")
print(summary_pl)
same = np.allclose(
    summary_pl["mean_fare"].to_numpy(), summary_pd["mean_fare"].to_numpy()
)
print("   pandas gives the same means:", same)

# 2. Window features: compare each ride with its own city, without collapsing rows
with_rel = rides.with_columns(
    fare_vs_city=(pl.col("fare_eur") / pl.col("fare_eur").mean().over("city")).round(3),
    city_rank=pl.col("fare_eur").rank("ordinal", descending=True).over("city"),
)
print("2. first rows with window features:")
print(
    with_rel.select("ride_id", "city", "fare_eur", "fare_vs_city", "city_rank").head(3)
)

# 3. Time windows: weekly revenue per city
weekly = (
    rides.sort("start")
    .group_by_dynamic("start", every="1w", group_by="city")
    .agg(revenue=pl.col("fare_eur").sum().round(0))
    .filter(pl.col("city") == "Lisbon")
    .head(3)
)
print("3. weekly revenue, Lisbon:")
print(weekly)

# 4. Target encoding a high-cardinality key, with and without leakage
rng = np.random.default_rng(7)
data = rides.select("start", "fare_eur").with_columns(
    zone=pl.Series(rng.integers(0, 200_000, rides.height))  # random: no real effect
)
cutoff = pl.datetime(2026, 3, 1)  # train on January and February, test on March
train = data.filter(pl.col("start") < cutoff)
test = data.filter(pl.col("start") >= cutoff)


def r2(pred: np.ndarray, truth: np.ndarray) -> float:
    return float(1 - ((truth - pred) ** 2).sum() / ((truth - truth.mean()) ** 2).sum())


leaky = data.group_by("zone").agg(enc=pl.col("fare_eur").mean())
honest = train.group_by("zone").agg(enc=pl.col("fare_eur").mean())
g = float(train["fare_eur"].to_numpy().mean())
m = 20  # pull zones with few rides towards the global mean
smoothed = train.group_by("zone").agg(
    enc=(pl.col("fare_eur").sum() + m * g) / (pl.len() + m)
)
truth = test["fare_eur"].to_numpy()
for name, means in [
    ("leaky (all rows)", leaky),
    ("honest (train only)", honest),
    ("honest and smoothed", smoothed),
]:
    pred = test.join(means, on="zone", how="left")["enc"].fill_null(g).to_numpy()
    print(f"4. zone encoding, {name:<20} test R^2 = {r2(pred, truth):+.3f}")
print(f"   train rows {train.height:,}, test rows {test.height:,}, zones 200,000")
```

Output:

```text
1. per-city summary (Polars):
shape: (5, 5)
┌──────────┬────────┬───────────┬───────────┬────────────┐
│ city     ┆ rides  ┆ mean_fare ┆ median_km ┆ cash_share │
│ ---      ┆ ---    ┆ ---       ┆ ---       ┆ ---        │
│ str      ┆ u32    ┆ f64       ┆ f64       ┆ f64        │
╞══════════╪════════╪═══════════╪═══════════╪════════════╡
│ Lisbon   ┆ 299855 ┆ 6.34      ┆ 2.72      ┆ 0.201      │
│ Madrid   ┆ 349767 ┆ 7.08      ┆ 2.72      ┆ 0.2        │
│ Porto    ┆ 150235 ┆ 5.93      ┆ 2.72      ┆ 0.2        │
│ Seville  ┆ 99963  ┆ 5.67      ┆ 2.72      ┆ 0.199      │
│ Valencia ┆ 100180 ┆ 6.09      ┆ 2.72      ┆ 0.2        │
└──────────┴────────┴───────────┴───────────┴────────────┘
   pandas gives the same means: True
2. first rows with window features:
shape: (3, 5)
┌─────────┬─────────┬──────────┬──────────────┬───────────┐
│ ride_id ┆ city    ┆ fare_eur ┆ fare_vs_city ┆ city_rank │
│ ---     ┆ ---     ┆ ---      ┆ ---          ┆ ---       │
│ i64     ┆ str     ┆ f64      ┆ f64          ┆ u32       │
╞═════════╪═════════╪══════════╪══════════════╪═══════════╡
│ 0       ┆ Madrid  ┆ 4.14     ┆ 0.585        ┆ 341027    │
│ 1       ┆ Porto   ┆ 4.65     ┆ 0.784        ┆ 110927    │
│ 2       ┆ Seville ┆ 5.69     ┆ 1.003        ┆ 39206     │
└─────────┴─────────┴──────────┴──────────────┴───────────┘
3. weekly revenue, Lisbon:
shape: (3, 3)
┌────────┬─────────────────────┬──────────┐
│ city   ┆ start               ┆ revenue  │
│ ---    ┆ ---                 ┆ ---      │
│ str    ┆ datetime[μs]        ┆ f64      │
╞════════╪═════════════════════╪══════════╡
│ Lisbon ┆ 2025-12-29 00:00:00 ┆ 83306.0  │
│ Lisbon ┆ 2026-01-05 00:00:00 ┆ 147737.0 │
│ Lisbon ┆ 2026-01-12 00:00:00 ┆ 147939.0 │
└────────┴─────────────────────┴──────────┘
4. zone encoding, leaky (all rows)     test R^2 = +0.200
4. zone encoding, honest (train only)  test R^2 = -0.385
4. zone encoding, honest and smoothed  test R^2 = -0.005
   train rows 655,613, test rows 344,387, zones 200,000
```

**Reading it.** Section 1 recovers what the generator built in: Madrid has the highest mean fare, 7.08 euros, because it has the highest tariff, while every city has the same median distance, 2.72 km, and a cash share near 20%, because distances and payments were drawn the same way everywhere. pandas and Polars agree on the means. Section 2 keeps all million rows and adds two columns computed within each ride's city; ride 0 cost 0.585 times the Madrid average. Section 3 shows a detail of calendar windows: weeks start on Monday, so the first window begins on 29 December 2025 and holds only the four days of January in the data, which is why its revenue is about half the others. Drop or flag partial windows before using them as features.

Section 4 is the important one. Each ride gets a random zone out of 200,000, about 5 rides per zone, and the zone has no effect on the fare at all. Encoding the zone with the mean fare computed over *all* rows, test rows included, scored R² = +0.200 on the March test set: an apparently useful feature made of pure leakage, because each test ride's own fare is part of its zone's average. Computing the means on the training months only gives the honest answer, R² = −0.385, worse than predicting the overall mean, because averages of a handful of rides are mostly noise. Smoothing each zone's mean towards the global mean with a prior weight of 20 rides brings it to −0.005, correctly saying the feature carries nothing. The rules: compute every aggregate feature from training rows only, split by time when the data has a time order, and smooth or regularize encodings of categories with few rows. Part XII returns to target encoding with cross-fitting.

## [L3] Lazy queries and speed

Everything so far ran *eagerly*: each line did its work at once and handed a finished table to the next. Polars can also run *lazily*. `pl.scan_parquet` and `pl.scan_csv` (or `.lazy()` on a frame you already have) return a `LazyFrame`, which only records the steps you ask for. Nothing is read or computed until `collect()`. Then an optimizer rewrites the whole query before running it. Its two most useful rewrites:

- **Projection pushdown** reads only the columns the query uses.
- **Predicate pushdown** applies filters while reading, so rows that fail never become part of a table.

`explain()` prints the plan the optimizer chose, which is how you check that it did what you hoped. Since Polars 2.0, `collect()` uses the *streaming* engine by default: it processes the data in batches, so a query over a file larger than memory can still run. One consequence matters for correctness: without an explicit `sort`, the order of the output rows is not guaranteed, so sort whenever order matters.

pandas has no lazy mode. You do the pushdown by hand, for example by passing `columns=` to `read_parquet`. The script asks one question seven ways and times each: ride count and mean fare per city, for card rides over 5 km in March.

```python
"""Chapter 2.4: lazy queries, the plan Polars builds, and how long each approach takes."""

import csv
import time
from collections.abc import Callable

import pandas as pd
import polars as pl

PARQUET = "data/rides.parquet"
CSV = "data/rides.csv"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
COLUMNS = ["city", "start", "distance_km", "fare_eur", "payment"]

# The question: ride count and mean fare per city, card rides over 5 km in March
WANTED = (
    (pl.col("payment") == "card")
    & (pl.col("distance_km") > 5)
    & (pl.col("start").dt.month() == 3)
)
AGGS = {"rides": pl.len(), "mean_fare": pl.col("fare_eur").mean().round(2)}


def pandas_query(df: pd.DataFrame) -> pd.DataFrame:
    q = df[(df.payment == "card") & (df.distance_km > 5) & (df.start.dt.month == 3)]
    return q.groupby("city").agg(
        rides=("fare_eur", "size"), mean_fare=("fare_eur", "mean")
    )


def polars_lazy(frame: pl.LazyFrame) -> pl.DataFrame:
    return frame.filter(WANTED).group_by("city").agg(**AGGS).sort("city").collect()


def polars_eager(df: pl.DataFrame) -> pl.DataFrame:
    return df.filter(WANTED).group_by("city").agg(**AGGS).sort("city")


# 1. Nothing runs until collect(): first look at the plan the optimizer made
query = pl.scan_parquet(PARQUET).filter(WANTED).group_by("city").agg(**AGGS)
print("1. optimized plan:")
print(query.explain())
print("2. result:")
print(query.sort("city").collect())

# 3. The same question, seven ways
cases: list[tuple[str, Callable[[], pd.DataFrame | pl.DataFrame]]] = [
    ("pandas, CSV", lambda: pandas_query(pd.read_csv(CSV, parse_dates=["start"]))),
    (
        "pandas, CSV, pyarrow engine",
        lambda: pandas_query(pd.read_csv(CSV, parse_dates=["start"], engine="pyarrow")),
    ),
    ("pandas, Parquet", lambda: pandas_query(pd.read_parquet(PARQUET))),
    (
        "pandas, Parquet, 5 columns",
        lambda: pandas_query(pd.read_parquet(PARQUET, columns=COLUMNS)),
    ),
    ("Polars eager, Parquet", lambda: polars_eager(pl.read_parquet(PARQUET))),
    (
        "Polars lazy, CSV, date format",
        lambda: polars_lazy(
            pl.scan_csv(CSV).with_columns(pl.col("start").str.to_datetime(DATE_FORMAT))
        ),
    ),
    ("Polars lazy, Parquet", lambda: polars_lazy(pl.scan_parquet(PARQUET))),
]
counts = {int(fn()["rides"].sum()) for _, fn in cases}
print("3. every approach counts the same rides:", counts)


def best_ms(fn: Callable[[], object], repeat: int = 5) -> float:
    times = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return 1000 * min(times)


print("4. best of 5 runs, ms:")
rows = []
for name, fn in cases:
    ms = best_ms(fn)
    rows.append((name, round(ms, 1)))
    print(f"   {name:<30} {ms:8.1f}")
with open("ch2_4_lazy.csv", "w", newline="") as f:
    csv.writer(f).writerows([("approach", "ms"), *rows])

# 5. Date parsing dominates CSV reads when the format must be guessed
guess = best_ms(lambda: pl.read_csv(CSV, try_parse_dates=True))
given = best_ms(
    lambda: pl.read_csv(CSV).with_columns(pl.col("start").str.to_datetime(DATE_FORMAT))
)
print(f"5. Polars CSV read, date format guessed {guess:.0f} ms, given {given:.0f} ms")
```

Output (run 4 of 4):

```text
1. optimized plan:
AGGREGATE[maintain_order: false]
  [len().alias("rides"), col("fare_eur").mean().round().alias("mean_fare")] BY [col("city")]
  FROM
  simple π 2/2 ["city", "fare_eur"]
    Parquet SCAN [data/rides.parquet]
    PROJECT 5/8 COLUMNS
    SELECTION: ((col("distance_km") > 5.0) & (col("payment") == "card")) & (col("start").dt.month() == 3)
    ESTIMATED ROWS: 1000000
2. result:
shape: (5, 3)
┌──────────┬───────┬───────────┐
│ city     ┆ rides ┆ mean_fare │
│ ---      ┆ ---   ┆ ---       │
│ str      ┆ u32   ┆ f64       │
╞══════════╪═══════╪═══════════╡
│ Lisbon   ┆ 12849 ┆ 10.04     │
│ Madrid   ┆ 14978 ┆ 11.34     │
│ Porto    ┆ 6334  ┆ 9.44      │
│ Seville  ┆ 4274  ┆ 8.99      │
│ Valencia ┆ 4315  ┆ 9.67      │
└──────────┴───────┴───────────┘
3. every approach counts the same rides: {42750}
4. best of 5 runs, ms:
   pandas, CSV                       190.9
   pandas, CSV, pyarrow engine       163.2
   pandas, Parquet                    83.3
   pandas, Parquet, 5 columns         67.4
   Polars eager, Parquet              29.9
   Polars lazy, CSV, date format      54.6
   Polars lazy, Parquet               19.6
5. Polars CSV read, date format guessed 376 ms, given 103 ms
```

![Reading less and planning the query: the same answer 10 times faster. ch2_4_lazy.csv · run 4 of 4 of ch2_4_lazy.py, best of 5 timings per approach, two-core Xeon VM](images/04-2-reading-less-and-planning-the-query.png)

*ch2\_4\_lazy.csv · run 4 of 4 of ch2\_4\_lazy.py, best of 5 timings per approach, two-core Xeon VM*

**Reading it.** Read a plan from the bottom up. The Parquet scan reads 5 of the file's 8 columns (`PROJECT 5/8 COLUMNS`), and the whole filter sits inside the scan (`SELECTION`), so rows outside March are dropped while the file is read. Only `city` and `fare_eur` travel upward (`π 2/2`) to the aggregation. Both pushdowns happened without being asked for. Before any timing, section 3 checks that all seven versions found the same 42,750 rides: a fast wrong answer is worth nothing.

The timings below are ranges over four runs. The default pandas CSV reader took 189 to 232 ms: `parse_dates` is one of the options that keep pandas 3.1 on its single-threaded reader. The pyarrow engine cut that to 161 to 195 ms, and Parquet to 81 to 90 ms, or 63 to 71 ms when only five columns are read. Polars took 29 to 31 ms eagerly on Parquet and 19 to 21 ms lazily: 9 to 12 times faster than where we started, for the same answer. With pandas 3.0.5, whose CSV reader was slower, the same steps gained 40 to 48 times. Section 5 shows a cost that hides inside CSV reads. Making Polars guess the date format took 365 to 389 ms, against 103 to 118 ms with the format given, so one column's parsing was most of the work. State formats and types when you read text files.

The order of the gains is the lesson: file format first, then reading less, then the library. These are warm runs on a two-core machine: the file sat in the operating system's cache, so disk speed is not measured. On more cores, Polars, which runs multi-threaded by default, usually pulls further ahead. Measure on your own machine and data before you rewrite a pipeline for speed.

## Summary

- A data frame is a table of named, typed columns. pandas and Polars both store each column as one array, so whole-column operations are fast and row-by-row Python loops are slow.
- pandas 3.0 changed defaults that older tutorials rely on. Strings get their own `str` dtype, datetimes default to microseconds, and Copy-on-Write means chained assignment never changes the original. Use `.loc[rows, column] = value`.
- Store data in Parquet rather than CSV. On the million-ride table, Parquet took less than a third of the space and kept the column types. pandas read it about twice as fast as CSV, and Polars 3 to 4 times as fast.
- Missing values have three spellings: `NaN` for floats, `pd.NA` for pandas nullable types, and `null` in Polars. Count them before modeling, check whether they are missing at random, and keep a flag column when you fill them.
- Long tables (one row per observation) are best for storing and grouping; wide tables are best for comparing side by side. `pivot` and `unpivot` (pandas: `melt`) convert between them losslessly.
- Every join has an expected row count. Check it with `validate="m:1"` (pandas: `validate="many_to_one"`) and compare counts before and after. One duplicated key silently added 349,767 rows.
- Group-by collapses groups, window functions (`over`, `transform`) keep every row, and time windows group by the calendar.
- Build aggregate features from training rows only, split by time when the data has a time order, and smooth encodings of rare categories. A leaky encoding of a meaningless key scored R² = +0.20; the honest one scored about zero.
- Lazy Polars queries are optimized before they run: only the needed columns are read, and filters are applied during the scan. Format first, reading less second, library third: the same query ran 9 to 12 times faster.

## Cheat sheet

| Task | pandas 3.0 | Polars 2.x |
| --- | --- | --- |
| Read a file | `pd.read_parquet(path, columns=[…])` | `pl.read_parquet(path)`, lazily `pl.scan_parquet(path)` |
| Faster CSV | `pd.read_csv(path, engine="pyarrow")` | `pl.scan_csv(path)` plus explicit date formats |
| Write | `df.to_parquet(path)` | `df.write_parquet(path)`, lazily `lf.sink_parquet(path)` |
| Look | `df.head()`, `df.dtypes`, `df.describe()` | `df.head()`, `df.schema`, `df.describe()` |
| Pick columns | `df[["a", "b"]]` | `df.select("a", "b")` |
| Filter rows | `df[df.a > 5]`, `df.query("a > 5")` | `df.filter(pl.col("a") > 5)` |
| New column | `df.assign(c=pd.col("a") * 2)` | `df.with_columns(c=pl.col("a") * 2)` |
| Set values | `df.loc[df.a > 5, "b"] = 0` | `df.with_columns(b=pl.when(pl.col("a") > 5).then(0).otherwise(pl.col("b")))` |
| Missing values | `isna()`, `fillna()`, `dropna()` | `is_null()`, `fill_null()`, `drop_nulls()` |
| Group and aggregate | `df.groupby("g").agg(n=("x", "size"), m=("x", "mean"))` | `df.group_by("g").agg(n=pl.len(), m=pl.col("x").mean())` |
| Group value on every row | `df.groupby("g").x.transform("mean")` | `pl.col("x").mean().over("g")` |
| Calendar windows | `df.resample("W", on="t")` | `df.group_by_dynamic("t", every="1w")` |
| Long to wide | `df.pivot(index=…, columns=…, values=…)` | `df.pivot(on=…, index=…, values=…)` |
| Wide to long | `df.melt(id_vars=…)` | `df.unpivot(index=…)` |
| Join safely | `a.merge(b, on="k", how="left", validate="many_to_one")` | `a.join(b, on="k", how="left", validate="m:1")` |
| Unmatched keys | `merge(…, indicator=True)` | `a.join(b, on="k", how="anti")` |
| See the plan | (no lazy mode) | `lf.explain()` |
| Convert | `pl.from_pandas(df)` | `df.to_pandas()` |

## Exercises

All exercises use the ride data made by `ch2_4_make_data.py`. The answer sketches cite `ch2_4_exercise_check.py`, whose saved output is `ch2_4_exercise_check.out`.

**L2.**

1. In both pandas and Polars, find the city with the most cash rides longer than 10 km, and check that the two libraries agree.
2. Compute the share of missing ratings in each city. Is a rating more likely to be missing in some cities than others?
3. A colleague wrote `df[df["rating"] == 1]["fare_eur"] = 0.0` to set the fare of every one-star ride to zero. In pandas 3 nothing changes. Explain why, and fix it.
4. A promotions table has two rows for Lisbon (10% and 15% off) and one for Madrid. Before running anything, predict how many rows a left join of the rides onto it will have. Then fix the table so that the join keeps exactly 1,000,000 rows.

**L3.**

5. Build daily revenue per city as a long table, pivot it wide, find Madrid's best day, and show that `unpivot` gives back the long table.
6. Build a feature for each city and day: the mean daily revenue of that city over the previous seven days, using nothing from the day itself. Check one value by hand.
7. Write a lazy query that counts weekend rides per city, and use `explain()` to show that the filter is applied inside the scan.
8. Measure how much memory the ride table takes in pandas compared with its CSV size, and measure the default CSV reader's speed. At that speed, how long would a 50 GB CSV take, and what would you do instead?

**Answer sketches.**

1. Filter on both conditions, group by city, count and sort descending. Both libraries give Madrid, with 1,019 rides (check line 1).
2. `pl.col("rating").is_null().mean()` per city gives between 14.88% and 15.13% (check line 2). With about 100,000 rides in the smallest cities, the standard error of a share near 15% is about 0.11 percentage points, so these differences are noise: missingness does not depend on city here.
3. `df[mask]` returns a new frame, which under Copy-on-Write behaves as a copy. The assignment changes that temporary, and pandas warns with `ChainedAssignmentError`. Do it in one step: `df.loc[df["rating"] == 1, "fare_eur"] = 0.0`. In the first six rides, the one-star ride's fare becomes 0.0 (check line 3).
4. Every Lisbon ride matches two rows, so the join has 1,000,000 + 299,855 = 1,299,855 rows (check line 4). First decide the business rule, for example that the larger discount applies. Then reduce the table to one row per city with `group_by("city").agg(pl.col("discount").max())`, and join with `validate="m:1"`: 1,000,000 rows.
5. Group by day and city and sum, then `pivot(on="city", index="day", values="revenue")`. Madrid's best day was 7 March 2026, with 28,545 euros, and the round trip compares equal (check line 5).
6. Sort by city and day, then `pl.col("revenue").shift(1).rolling_mean(7).over("city")`. The `shift(1)` keeps the day's own revenue out of its feature. For Lisbon on 10 January 2026 the feature is 20,926, the mean of 3 to 9 January computed by hand (check line 6). The row-based window assumes no missing days; with gaps, use a window by time, such as `rolling_mean_by("day", "7d")` on the shifted values.
7. Filter with `pl.col("start").dt.weekday() >= 6` (Polars counts Monday as 1 and Sunday as 7). The plan shows `SELECTION: (col("start").dt.weekday() >= 6)` inside the Parquet scan (check line 7).
8. `memory_usage(deep=True)` gives 75 MB for a 55.5 MB CSV, 1.4 times as much. pandas 3.1's default reader managed 438 to 599 MB/s over four runs, so reading 50 GB would take one or two minutes, but the result would need far more memory than most laptops have (check line 8). Instead, convert the file once to Parquet with a streaming scan (`pl.scan_csv(path).sink_parquet(out)`). Then query it lazily, reading only the columns you need.

## Interview questions

**L2. Why is looping over the rows of a data frame slow, and what do you do instead?** Each row access creates Python objects and runs interpreted code. Column operations run compiled loops over contiguous arrays. Express the work as column expressions, group-bys or window functions.

**L2. What is the difference between `NaN`, `pd.NA` and Polars `null`?** `NaN` is a floating-point value meaning "not a number", so an integer column with a `NaN` becomes float. `pd.NA` is the missing marker of pandas's nullable types, such as `Int64`, which keep integers integer. Polars stores missing values as `null` in every type, using a separate validity mask, and treats `NaN` as an ordinary float value.

**L2. Why is Parquet usually better than CSV for analytics data?** It stores columns together, compressed and typed, so files are smaller, types survive the round trip, and a reader can skip the columns, and often the row groups, that a query does not need. CSV has to be parsed in full, and its types guessed again on every read.

**L2. How do you check that a join did what you expected?** Know the expected shape (one-to-one, many-to-one) and assert it with `validate`. Compare row counts before and after. Count the unmatched keys with an anti join or `indicator=True`.

**L3. What is chained assignment, and why does it never work in pandas 3?** Two indexing steps followed by an assignment, as in `df[mask]["col"] = value`. The first step returns a new object; under Copy-on-Write that object behaves as a copy, so the assignment never reaches `df`. Use one `.loc[mask, "col"] = value`.

**L3. What is target leakage, and how do you prevent it in feature engineering?** Information the model will not have at prediction time that reaches its features, such as a category's mean target computed over rows that include the test set. Compute every aggregate from training rows only, respect time order with time-based splits and shifted windows, and smooth or cross-fit target encodings.

**L3. What does a lazy query engine optimize, and how do you see it?** It rewrites the whole query before running it: it reads only the needed columns (projection pushdown), filters while reading (predicate pushdown), loads only a needed slice, and reuses shared parts of the plan. `explain()` prints the plan it chose.

**L3. You have a 200 GB CSV and a laptop with 16 GB of memory. How do you compute per-group statistics?** Never load it whole. Stream it: a lazy Polars scan with `group_by` runs in batches, and Polars 2 streams by default. Better, convert it once to Parquet, partitioned by a column you often filter on, and query that. A database engine such as DuckDB is another good option.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2 | [What's new in pandas 3.0.0](https://pandas.pydata.org/docs/whatsnew/v3.0.0.html) | The changes that break older tutorials: the `str` dtype, Copy-on-Write and `pd.col`. |
| L2 | [pandas migration guides](https://pandas.pydata.org/docs/user_guide/migration.html) | How to fix chained assignment and string-dtype checks when moving code to pandas 3. |
| L2 | [Python for Data Analysis, 3rd edition](https://wesmckinney.com/book/), Wes McKinney | The pandas book by pandas's creator, free to read online. Written for pandas 2.0, so read it with the 3.0 notes beside it. |
| L2 | [Polars user guide: Lazy](https://docs.pola.rs/user-guide/lazy/) | The lazy API, query plans, execution, and sources and sinks. |
| L3 | [Polars user guide: Optimizations](https://docs.pola.rs/user-guide/lazy/optimizations/) | The full list of rewrites the optimizer makes. |
| L3 | [Tidy Data](https://www.jstatsoft.org/article/view/v059i10), Hadley Wickham, Journal of Statistical Software 59 (2014) | The paper behind long-format data and the pivot section. |
| L3 | [Apache Parquet documentation](https://parquet.apache.org/docs/) | How the format stores metadata, encodings and compression, and why it reads fast. |
| L3 | [Leakage in data mining: formulation, detection, and avoidance](https://doi.org/10.1145/2382577.2382579), Kaufman, Rosset, Perlich and Stitelman, ACM TKDD (2012) | The standard reference on leakage, with real competition cases. |

---

[Contents](../README.md) · [Part II](README.md) · [← 2.3 NumPy and vectorization](03-numpy-and-vectorization.md) · [2.5 Visualization →](05-visualization.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
