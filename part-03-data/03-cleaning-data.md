# 3.3 Cleaning data

[Contents](../README.md) · [Part III](README.md) · [← 3.2 Getting and storing data](02-getting-and-storing-data.md) · [3.4 Exploratory data analysis →](04-exploratory-data-analysis.md) · [Code](code/)

Real data arrives with the same city spelled six ways, the same record sent twice, durations recorded in the wrong unit, and gaps where values should be. Cleaning is the work of finding these problems and deciding what to do about each one, and the decisions matter more than the code: deleting a row, filling a gap or capping a value changes what every later model learns. This chapter treats the four classic problems in turn (inconsistent labels, duplicates, outliers and missing values), and ends by turning the decisions into one cleaning function that reports everything it changed.

Cleaning has a measurement problem: with real data you never learn which of your fixes were right. So the chapter starts by making a dirty copy of 200,000 rides with known problems injected, and keeps an answer key. Every method is then scored against the truth, which is the only honest way to compare cleaning methods, and a habit worth copying whenever you build a cleaning step: inject known errors into clean data and check that the step finds them.

## Level map

| Layer | Level | Read it if |
| --- | --- | --- |
| The dirty rides and their answer key | L2 | Always: the other layers use this data |
| One city, many spellings | L2 | Your categories come from people or from several systems |
| Duplicates | L2 | Records can be sent twice or entered twice |
| Outliers: statistics against knowledge | L2 | You remove or fix extreme values, or have been told to “remove outliers” |
| Why a value is missing | L3 | You fill in missing values, or drop the rows that have them |
| A cleaning pipeline you can run twice | L3 | You own cleaning code that others depend on |

The L2 layers can be read in any order after the first. The two L3 layers assume them.

## Prerequisites

Chapters [3.1](01-what-data-is.md) and [3.2](02-getting-and-storing-data.md): column kinds, text normalization (NFC) and reading CSV files. From Part I: mean, median, standard deviation, quantiles and correlation; from Part II: Polars (chapter [2.4](../part-02-programming-and-tools/04-tabular-data-tools.md)). The missing-values layer fits a logistic regression with scikit-learn, used here as a tool; Part XII explains how it works. The Rust section assumes chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md).

The programs were run with Python 3.15.2, Polars 2.2.0, NumPy 2.5.5 and scikit-learn 1.10.0, and Rust 1.100.1 with the crates csv 1, jiff 1, serde 1, serde\_json 1 and unicode-normalization 0.1, on a Linux machine with 2 cores. Python programs run from the `python` folder, after `make_rides.py` and `get_data.py`, and after `ch3_3_make_dirty.py` has written the dirty data.

## [L2] The dirty rides and their answer key

The program below takes the first 200,000 rides and damages them in the ways real ride data is damaged, each at a realistic rate:

- **Labels:** 8% of cities written another way (Lisboa, LISBON, “Madrid ” with a trailing space, Oporto, two different encodings of València) and 5% of payment methods (Card, CASH, “credit card”).
- **Wrong values:** durations recorded in seconds or in hours instead of minutes, distances recorded in metres, and the placeholder fare 999.99 that the source system writes when the fare is unknown.
- **Missing values,** by three different mechanisms explained in the missing-values layer: distances missing completely at random, durations missing more often for cash rides, and ratings missing more often when the rating would have been low.
- **Duplicates:** 1% of records sent twice, and 0.5% of rides booked a second time a few seconds later under a new id.

Every change is recorded: `dirty_truth.parquet` holds each ride's true values and which errors it received, and `dirty_copies.parquet` says, for each row of the dirty file, which ride it comes from and whether it is a copy. The dirty file itself is a CSV, because that is how such data usually arrives.

```python
"""Chapter 3.3: make a dirty copy of 200,000 rides, with every injected problem recorded.

Real dirty data comes without an answer key. This file has one, saved in dirty_truth.parquet, so that every
cleaning method in the chapter can be scored against what was really done to the data.
"""

import unicodedata

import numpy as np
import polars as pl

rng = np.random.default_rng(7)
N = 200_000
clean = pl.read_parquet("data/rides.parquet", n_rows=N)

# Every ride gets a true rating; the generator's own missing ratings are filled at random
true_rating = clean["rating"].to_numpy().astype(float)
gaps = np.isnan(true_rating)
true_rating[gaps] = rng.integers(1, 6, gaps.sum())
true_rating = true_rating.astype(int)

city = clean["city"].to_list()
payment = clean["payment"].to_list()
distance = clean["distance_km"].to_numpy().copy()
duration = clean["duration_min"].to_numpy().copy()
fare = clean["fare_eur"].to_numpy().copy()

# 1. Labels written in different ways
VARIANTS = {
    "Lisbon": ["Lisboa", "lisbon", "LISBON", " Lisbon", "Lisbon "],
    "Madrid": ["madrid", "MADRID", "Madrid "],
    "Porto": ["Oporto", "porto", "PORTO"],
    "Seville": ["Sevilla", "seville", "SEVILLE"],
    "Valencia": [
        "València",
        unicodedata.normalize("NFD", "València"),
        "valencia",
        "Valencia ",
    ],
}
label_city = rng.random(N) < 0.08
for i in np.flatnonzero(label_city):
    city[i] = rng.choice(VARIANTS[city[i]])
PAY_VARIANTS = {"card": ["Card", "CARD", "credit card"], "cash": ["Cash", "CASH"]}
label_payment = rng.random(N) < 0.05
for i in np.flatnonzero(label_payment):
    payment[i] = rng.choice(PAY_VARIANTS[payment[i]])

# 2. Values that are wrong: a unit error, a GPS glitch, a placeholder fare
unit_duration = rng.random(N) < 0.003  # recorded in seconds instead of minutes
duration[unit_duration] = np.round(duration[unit_duration] * 60)
gps_distance = rng.random(N) < 0.0005  # metres recorded as kilometres
distance[gps_distance] = np.round(distance[gps_distance] * 1000, 2)
sentinel_fare = rng.random(N) < 0.001  # "unknown" written as 999.99
fare[sentinel_fare] = 999.99
# Recorded in hours. A second generator, so that adding this error left every other random draw unchanged
hours_duration = (np.random.default_rng(8).random(N) < 0.002) & ~unit_duration
duration[hours_duration] = np.round(duration[hours_duration] / 60, 3)

# 3. Missing values, by three different mechanisms
miss_distance = rng.random(N) < 0.01  # completely at random
p_duration = np.where(np.array(clean["payment"].to_list()) == "cash", 0.06, 0.005)
miss_duration = rng.random(N) < p_duration  # depends on payment, which is observed
p_rating = np.array([0.0, 0.45, 0.30, 0.15, 0.08, 0.05])[true_rating]
miss_rating = rng.random(N) < p_rating  # depends on the rating itself, which is not
distance[miss_distance & ~gps_distance] = np.nan
duration[miss_duration & ~unit_duration & ~hours_duration] = np.nan
rating = np.where(miss_rating, np.nan, true_rating)

dirty = pl.DataFrame(
    {
        "ride_id": clean["ride_id"],
        "city": city,
        "start": clean["start"],
        "distance_km": distance,
        "duration_min": duration,
        "fare_eur": fare,
        "payment": payment,
        "rating": rating,
    }
).with_columns(pl.col("distance_km", "duration_min", "rating").fill_nan(None))
truth = pl.DataFrame(
    {
        "ride_id": clean["ride_id"],
        "true_city": clean["city"],
        "true_payment": clean["payment"],
        "true_distance_km": clean["distance_km"],
        "true_duration_min": clean["duration_min"],
        "true_fare_eur": clean["fare_eur"],
        "true_rating": true_rating,
        "label_city": label_city,
        "label_payment": label_payment,
        "unit_duration": unit_duration,
        "hours_duration": hours_duration,
        "gps_distance": gps_distance,
        "sentinel_fare": sentinel_fare,
    }
)

# 4. Duplicates: the same record sent twice, and the same ride booked twice a few seconds apart
exact_rows = np.flatnonzero(rng.random(N) < 0.01)
near_rows = np.flatnonzero(rng.random(N) < 0.005)
exact = dirty[exact_rows]
near = dirty[near_rows].with_columns(
    ride_id=pl.Series(np.arange(N, N + near_rows.size)),
    start=pl.col("start")
    + pl.duration(seconds=pl.lit(pl.Series(rng.integers(1, 31, near_rows.size)))),
)
dirty = pl.concat([dirty, exact, near]).with_columns(
    idx=pl.int_range(pl.len()),  # position in the concatenation: originals, then copies
    order=pl.Series(rng.permutation(N + exact_rows.size + near_rows.size)),
)
dirty = dirty.sort("order")  # shuffle, so that copies are not all at the end
kind = (
    ["original"] * N
    + ["exact duplicate"] * exact_rows.size
    + ["near duplicate"] * near_rows.size
)
copies = pl.DataFrame(
    {
        "source_ride_id": np.concatenate([np.arange(N), exact_rows, near_rows]),
        "copy_kind": kind,
    }
)
# For each written row: which ride it copies, and how
dirty_rows = copies[dirty["idx"].to_numpy()]
dirty.drop("idx", "order").write_csv("data/dirty_rides.csv")
truth.write_parquet("data/dirty_truth.parquet")
dirty_rows.write_parquet("data/dirty_copies.parquet")

print(f"dirty_rides.csv: {dirty.height:,} rows from {N:,} rides")
for name, mask in [
    ("city written differently", label_city),
    ("payment written differently", label_payment),
    ("duration in seconds", unit_duration),
    ("duration in hours", hours_duration),
    ("distance in metres", gps_distance),
    ("fare 999.99", sentinel_fare),
]:
    print(f"   {name:<29} {mask.sum():>6,}")
print(f"   distance missing (MCAR)       {(miss_distance & ~gps_distance).sum():>6,}")
print(
    f"   duration missing (MAR)        {(miss_duration & ~unit_duration & ~hours_duration).sum():>6,}"
)
print(f"   rating missing (MNAR)         {miss_rating.sum():>6,}")
print(f"   exact duplicates              {exact_rows.size:>6,}")
print(f"   near duplicates               {near_rows.size:>6,}")
print(
    f"   true mean rating {true_rating.mean():.4f}; mean of the ratings left {np.nanmean(rating):.4f}"
)
```

Output (`python3 ch3_3_make_dirty.py`):

```text
dirty_rides.csv: 203,067 rows from 200,000 rides
   city written differently      15,770
   payment written differently   10,025
   duration in seconds              553
   duration in hours                371
   distance in metres               102
   fare 999.99                      200
   distance missing (MCAR)        2,066
   duration missing (MAR)         3,121
   rating missing (MNAR)         41,151
   exact duplicates               2,037
   near duplicates                1,030
   true mean rating 3.0000; mean of the ratings left 3.2557
```

**Reading it.**

- **These counts are the targets.** Each later layer reports how many of these problems it found, how many rows it flagged that had no problem, and how close its repairs came to the true values. In the language of classification (Part XII), the share of flagged rows that were really wrong is the precision, and the share of wrong rows that were flagged is the recall.
- **The damage is realistic in kind, not in detail.** Real errors are messier: a unit error may affect one app version for three weeks, and a near duplicate may have a slightly different fare. The answer key makes the methods comparable; it does not promise that the same thresholds will work on your data.
- **One error type uses its own random generator.** The hours error was added after the others; drawing it from a second generator left every other random draw, and so every other count, exactly as it was. Random seeds make results reproducible only as long as the sequence of draws does not change.
- **The missing ratings already move the average.** The true mean rating is 3.0000; the mean of the ratings that survived is 3.2557, because low ratings went missing more often. The missing-values layer returns to this.

## [L2] One city, many spellings

A categorical column is only useful if each category is written one way. In practice the same value arrives in several forms: different case, stray spaces, a local name (Lisboa for Lisbon), an old name (Oporto), or the same accented letter encoded two ways (chapter [3.1](01-what-data-is.md)). A model, a `GROUP BY` or a join treats each form as a different category, so “LISBON” gets its own row in every report and its own coefficient in every model.

The fix has two steps, and they should be kept apart. The first normalizes the form of the text without knowing anything about cities: one Unicode form, no spaces at the ends, one case. The second maps the forms that remain to canonical names with a table that a person wrote and can read. Anything the table does not know is reported rather than guessed.

```python
"""Chapter 3.3, layer 2: one city, many spellings: normalizing labels and catching the ones nobody expected."""

import difflib

import polars as pl

raw = pl.read_csv("data/dirty_rides.csv", try_parse_dates=True)
truth = pl.read_parquet("data/dirty_truth.parquet")
copies = pl.read_parquet("data/dirty_copies.parquet")
true_city = copies.join(
    truth,
    left_on="source_ride_id",
    right_on="ride_id",
    how="left",
    maintain_order="left",
)

counts = raw["city"].value_counts().sort("count", descending=True)
print(f"1. city as written: {counts.height} different values")
print("   " + ", ".join(f"{c!r} {n:,}" for c, n in counts.iter_rows()))

# 2. Normalize the form: one Unicode form, no outer spaces, one case
normalized = raw["city"].str.normalize("NFC").str.strip_chars().str.to_lowercase()
print(
    f"2. after NFC, strip and lowercase: {normalized.n_unique()} values: {sorted(normalized.unique())}"
)

# 3. Map known aliases to one canonical name; anything unmapped becomes null and is reported
CANONICAL = {
    "lisbon": "Lisbon", "lisboa": "Lisbon",
    "madrid": "Madrid",
    "porto": "Porto", "oporto": "Porto",
    "seville": "Seville", "sevilla": "Seville",
    "valencia": "Valencia", "valència": "Valencia",
}  # fmt: skip
CITIES = pl.Enum(sorted(set(CANONICAL.values())))
city = normalized.replace_strict(CANONICAL, default=None).cast(CITIES)
unmapped = normalized.filter(city.is_null()).unique().to_list()
print(f"3. mapped to {city.n_unique()} cities; values left unmapped: {unmapped}")
correct = (city.cast(pl.String) == true_city["true_city"]).sum()
print(f"   compared with the answer key: {correct:,} of {raw.height:,} correct")

# 4. The same steps on payment
PAYMENT = {"card": "card", "credit card": "card", "cash": "cash"}
payment = (
    raw["payment"]
    .str.strip_chars()
    .str.to_lowercase()
    .replace_strict(PAYMENT, default=None)
)
print(
    f"4. payment: {raw['payment'].n_unique()} values as written -> {sorted(payment.drop_nulls().unique())}"
)
print(f"   correct: {(payment == true_city['true_payment']).sum():,} of {raw.height:,}")

# 5. Next month's file brings names the table has never seen: suggest, do not guess
new_values = ["Lisbonn", "Sevila", "Coimbra", "MADRID ", "Valenica"]
print("5. new values and the closest known aliases:")
for v in new_values:
    key = v.strip().lower()
    if key in CANONICAL:
        print(f"   {v!r:<11} known: {CANONICAL[key]}")
        continue
    close = difflib.get_close_matches(key, CANONICAL.keys(), n=2, cutoff=0.75)
    ratios = [
        f"{c} ({difflib.SequenceMatcher(None, key, c).ratio():.2f})" for c in close
    ]
    print(f"   {v!r:<11} unknown; suggestions: {ratios or 'none, needs a person'}")
```

Output (`python3 ch3_3_labels.py`):

```text
1. city as written: 23 different values
   'Madrid' 65,609, 'Lisbon' 56,198, 'Porto' 27,937, 'Valencia' 18,784, 'Seville' 18,522, 'MADRID' 1,871, 'madrid' 1,864, 'Madrid ' 1,853, 'Lisbon ' 1,025, 'lisbon' 1,014, 'Lisboa' 973, ' Lisbon' 941, 'LISBON' 911, 'porto' 827, 'Oporto' 788, 'PORTO' 759, 'seville' 548, 'SEVILLE' 544, 'Sevilla' 487, 'valencia' 414, 'València' 409, 'Valencia ' 397, 'València' 392
2. after NFC, strip and lowercase: 9 values: ['lisboa', 'lisbon', 'madrid', 'oporto', 'porto', 'sevilla', 'seville', 'valencia', 'valència']
3. mapped to 5 cities; values left unmapped: []
   compared with the answer key: 203,067 of 203,067 correct
4. payment: 7 values as written -> ['card', 'cash']
   correct: 203,067 of 203,067
5. new values and the closest known aliases:
   'Lisbonn'   unknown; suggestions: ['lisbon (0.92)', 'lisboa (0.77)']
   'Sevila'    unknown; suggestions: ['sevilla (0.92)', 'seville (0.77)']
   'Coimbra'   unknown; suggestions: none, needs a person
   'MADRID '   known: Madrid
   'Valenica'  unknown; suggestions: ['valencia (0.88)', 'valència (0.75)']
```

**Reading it.**

- **Five cities arrived as 23 values.** The last two, both printed as València, look identical and are different strings: one stores è as a single code point, the other as e plus a combining accent. Only normalization can merge them; no amount of looking at the data will.
- **Normalizing the form did most of the work**, from 23 values to 9, with no knowledge of cities. What remains are real differences in name, Lisboa against Lisbon and Oporto against Porto, which only a person (or a reference table such as a list of place names) can resolve. That is what the mapping table is for. It lives in the code, where it is reviewed and versioned with the rest.
- **`replace_strict` with `default=None` makes unknown values visible.** A plain `replace` would pass an unmapped value through unchanged, and it would become a sixth city without anyone noticing. Here an unknown value turns into a null that the next line lists; the pipeline in the last layer goes further and stops. Casting to an `Enum` of the five cities adds the guarantee chapter [3.1](01-what-data-is.md) described: no other value can enter the column.
- **The answer key confirms all 203,067 rows**, for city and for payment. Label cleaning is the one kind of cleaning that can be exactly right, because the true categories are known in advance.
- **Fuzzy matching suggests; a person decides.** Next month's file brings misspellings the table has never seen. `difflib` ranks the known aliases by similarity, from 0 to 1. “Lisbonn” is 0.92 similar to lisbon, which is almost certainly right; but with the cutoff lowered from 0.75 to 0.3 the same method offers lisboa and porto for Coimbra, a different city, and a wrong merge is worse than a missing one, because it silently corrupts two categories. Use similarity to propose additions to the table, and add them only after checking.

## [L2] Duplicates

Duplicates come in two kinds that need different tools. An **exact duplicate** is the same record twice: a file loaded twice, a message delivered twice by a queue that guarantees “at least once”, a retry after a timeout that had in fact succeeded. Every column is equal, so finding it is easy. A **near duplicate** is the same real-world event recorded twice as different records: a rider who taps “book” again because the app seemed slow gets a second ride id and a start time a few seconds later. No single column says the two rows are the same; deciding that they are is a judgement about which differences are small enough to ignore.

Duplicates matter beyond tidiness. They inflate counts and sums, they give some events twice the weight in a model, and, worst of all, a duplicate that lands in both the training and the test set lets a model be tested on an example it has already seen (chapter [3.6](06-splitting-and-validation.md)).

```python
"""Chapter 3.3, layer 2: duplicates: the same record twice, and the same ride recorded twice."""

import polars as pl

copies = pl.read_parquet("data/dirty_copies.parquet")
raw = pl.concat(
    [pl.read_csv("data/dirty_rides.csv", try_parse_dates=True), copies], how="horizontal"
).with_columns(  # labels cleaned as in the previous layer
    pl.col("city").str.normalize("NFC").str.strip_chars().str.to_lowercase()
    .replace({"lisboa": "lisbon", "oporto": "porto", "sevilla": "seville", "valència": "valencia"}),
    pl.col("payment").str.strip_chars().str.to_lowercase().replace({"credit card": "card"}),
)  # fmt: skip
RECORD = [
    "ride_id",
    "city",
    "start",
    "distance_km",
    "duration_min",
    "fare_eur",
    "payment",
    "rating",
]

# 1. Exact duplicates: every column equal
dup = raw.select(RECORD).is_duplicated()
print(f"1. rows that have an identical twin: {dup.sum():,}")
dedup = raw.unique(subset=RECORD, keep="first", maintain_order=True)
repeated = dedup["ride_id"].is_duplicated().sum()
print(
    f"   unique() removed {raw.height - dedup.height:,} rows; ride_ids still repeated: {repeated}"
)
kept_copy = (dedup["copy_kind"] == "exact duplicate").sum()
print(
    f"   pairs where the copy came first and was kept instead of the original: {kept_copy:,}"
)


# 2. Near duplicates: different ids, same ride booked again seconds later
def flag_near(df: pl.DataFrame, keys: list[str], window_s: int) -> pl.Series:
    """True for a row whose previous row with the same keys started at most window_s seconds earlier."""
    gap = df.sort("start").with_columns(
        gap_s=pl.col("start").diff().dt.total_seconds().over(keys, order_by="start")
    )
    flags = gap.select("ride_id", "start", near=pl.col("gap_s") <= window_s)
    joined = df.join(flags, on=["ride_id", "start"], how="left", maintain_order="left")
    return joined["near"].fill_null(False)


actual = dedup["copy_kind"] == "near duplicate"
print(f"2. near duplicates hidden among {dedup.height:,} rows: {actual.sum():,}")
print(
    f"   {'match on':<38} {'window':>6} {'flagged':>8} {'right':>6} {'precision':>9} {'recall':>7}"
)
for keys, window in [
    (["city", "distance_km", "fare_eur", "payment"], 60),
    (["city", "distance_km", "fare_eur", "payment"], 10),
    (["city", "distance_km"], 60),
    (["city"], 60),
]:
    flagged = flag_near(dedup, keys, window)
    n_flagged, right = int(flagged.sum()), int((flagged & actual).sum())
    precision, recall = right / max(n_flagged, 1), right / int(actual.sum())
    print(
        f"   {', '.join(keys):<38} {window:>5}s {n_flagged:>8,} {right:>6,} {precision:>9.3f} {recall:>7.3f}"
    )

# 3. Remove the later booking of each pair and check what is left
clean = dedup.filter(
    ~flag_near(dedup, ["city", "distance_km", "fare_eur", "payment"], 60)
)
rides = clean["source_ride_id"].n_unique()
print(f"3. after both steps: {clean.height:,} rows from {rides:,} distinct rides")
print(f"   near-duplicate rows left: {(clean['copy_kind'] == 'near duplicate').sum()}")
```

Output (`python3 ch3_3_duplicates.py`):

```text
1. rows that have an identical twin: 4,074
   unique() removed 2,037 rows; ride_ids still repeated: 0
   pairs where the copy came first and was kept instead of the original: 1,030
2. near duplicates hidden among 201,030 rows: 1,030
   match on                               window  flagged  right precision  recall
   city, distance_km, fare_eur, payment      60s    1,030  1,030     1.000   1.000
   city, distance_km, fare_eur, payment      10s      338    338     1.000   0.328
   city, distance_km                         60s    1,223  1,030     0.842   1.000
   city                                      60s   64,816  1,030     0.016   1.000
3. after both steps: 200,000 rows from 200,000 distinct rides
   near-duplicate rows left: 0
```

**Reading it.**

- **Exact duplicates: 4,074 rows in 2,037 identical pairs.** `is_duplicated` marks both rows of each pair; `unique` keeps one, removing exactly the 2,037 copies, and afterwards no ride id appears twice. In 1,030 of the pairs the copy happened to come first in the shuffled file and was the one kept, which does not matter because the two rows are identical. (That this number equals the count of near duplicates below is a coincidence.)
- **Check the key, not just the rows.** “No ride id appears twice” is the stronger test: two rows with the same id and different values would survive `unique` and are a worse problem, two versions of one record, which needs a rule about which version wins (usually the latest by an update timestamp).
- **Near duplicates need a definition, and the definition is a trade-off.** Matching city, distance, fare and payment within 60 seconds found all 1,030 rebookings and nothing else. A 10-second window kept the precision but missed two thirds of them, because rebookings came 1 to 30 seconds later. Dropping fare and payment from the key still found them all but also flagged 193 genuine rides; matching on city alone flagged 64,816 rows, almost a third of the data, because in a busy city someone else starts a ride within a minute almost every time. Each extra column in the key makes a false match less likely; a wider window catches slower repeats and more coincidences.
- **Precision and recall are only measurable here because of the answer key.** On real data, estimate them by checking a random sample of flagged pairs by hand, and look at the distribution of gaps between matching rows: true rebookings cluster at a few seconds, coincidences spread evenly. Exercise L2.2 shows the coincidences growing as the window widens.
- **Remove the later row, and keep the decision visible.** The second booking is the duplicate, so the filter keeps the earlier one. After both steps, 200,000 rows remain, one for each original ride. In production, write the removed rows to a separate table with the reason, rather than deleting them: when someone asks why the count changed, the answer is a query away.

## [L2] Outliers: statistics against knowledge

An outlier is a value far from the others. That definition hides the only question that matters: is it wrong, or is it rare? A 999.99 fare is wrong; a 45 km ride to the airport is rare and real. Removing rare-but-real values is not cleaning; it teaches a model that such cases do not exist, and it is the model that will meet them in production.

Three generic rules are taught everywhere, and the program scores each of them against the answer key:

- **z-score:** flag values more than 3 standard deviations from the mean.
- **Interquartile range (IQR):** flag values more than 1.5 times the IQR (the spread of the middle half of the data) below the first quartile or above the third. This is the rule a box plot uses to draw its dots.
- **Median absolute deviation (MAD):** like the z-score, but with the median and the median absolute deviation, which extreme values cannot drag around. The factor 1.4826 makes it comparable to a standard deviation for normal data.

Against them stand rules from knowing what the columns mean: no city ride is 100 km long; no taxi averages under 1 km/h or over 150 km/h for a whole trip; a fare far from the city's own tariff is suspect; and 999.99 is how the source system writes “unknown”.

```python
"""Chapter 3.3, layer 2: outliers: generic statistical rules against rules from knowing what the data means."""

import numpy as np
import polars as pl

copies = pl.read_parquet("data/dirty_copies.parquet")
truth = pl.read_parquet("data/dirty_truth.parquet")
cities = pl.read_csv("data/cities.csv")
canonical = (
    pl.col("city").str.normalize("NFC").str.strip_chars().str.to_lowercase()
    .replace({"lisboa": "lisbon", "oporto": "porto", "sevilla": "seville", "valència": "valencia"})
    .str.to_titlecase()
)  # fmt: skip
df = (
    pl.concat(
        [pl.read_csv("data/dirty_rides.csv", try_parse_dates=True), copies],
        how="horizontal",
    )
    .filter(pl.col("copy_kind") == "original")  # duplicates were the previous layer
    .with_columns(canonical)  # and so were the labels
    .join(truth, on="ride_id", how="left")
    .join(cities, on="city", how="left")
)

# 1. A first look: the largest values give the problems away
print("1. distribution of three columns:")
for col in ["distance_km", "duration_min", "fare_eur"]:
    x = df[col].drop_nulls().to_numpy()
    q = np.quantile(x, [0.5, 0.99, 0.999])
    print(
        f"   {col:<13} median {q[0]:7.2f}  99% {q[1]:7.2f}  99.9% {q[2]:8.2f}  max {x.max():9.2f}"
    )

# What is really wrong, from the answer key: the target every rule is scored against
bad = {
    "distance_km": df["gps_distance"],
    "duration_min": df["unit_duration"] | df["hours_duration"],
    "fare_eur": df["sentinel_fare"],
}


def score(name: str, flags: dict[str, pl.Series]) -> None:
    """Precision and recall of each column's flags against the injected errors."""
    for col, f in flags.items():
        f = f.fill_null(False)
        hit, n = int((f & bad[col]).sum()), int(f.sum())
        precision, recall = hit / max(n, 1), hit / int(bad[col].sum())
        print(
            f"   {name:<16} {col:<13} flagged {n:>6,}  right {hit:>4}  precision {precision:.3f}  recall {recall:.3f}"
        )


# 2. Generic rules: z-score, interquartile range, median absolute deviation
def zscore(s: pl.Series) -> pl.Series:
    return ((s - s.mean()) / s.std()).abs() > 3  # type: ignore[operator]


def iqr(s: pl.Series) -> pl.Series:
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    return (s < q1 - 1.5 * (q3 - q1)) | (s > q3 + 1.5 * (q3 - q1))  # type: ignore[operator]


def mad(s: pl.Series) -> pl.Series:
    med = s.median()
    spread = 1.4826 * (s - med).abs().median()  # type: ignore[operator]
    return ((s - med).abs() / spread) > 3.5  # type: ignore[operator]


print("2. generic rules, scored against the answer key:")
for name, rule in [
    ("z-score > 3", zscore),
    ("1.5 x IQR", iqr),
    ("MAD score > 3.5", mad),
]:
    score(name, {col: rule(df[col]) for col in bad})

# 3. Rules from what the columns mean, applied in order: distance, then duration, then fare
bad_distance = df["distance_km"] > 100  # the longest real ride in the data is 45 km
fixed_km = df.select(
    pl.when(bad_distance)
    .then(pl.col("distance_km") / 1000)
    .otherwise(pl.col("distance_km"))
).to_series()
speed = fixed_km / (df["duration_min"] / 60)  # km/h, using the repaired distance
seconds = speed < 1  # slower than 1 km/h for a whole trip: duration in seconds
hours = speed > 150  # faster than 150 km/h for a whole trip: duration in hours
tariff = df["base_fare_eur"] + df["per_km_eur"] * fixed_km
tariff_raw = df["base_fare_eur"] + df["per_km_eur"] * df["distance_km"]
sentinel = df["fare_eur"] == 999.99  # the source system's way of writing "unknown"
bad_fare = sentinel | ((df["fare_eur"] - tariff).abs() > 25)
print("3. rules from what the columns mean:")
score(
    "domain rules",
    {
        "distance_km": bad_distance,
        "duration_min": seconds | hours,
        "fare_eur": bad_fare,
    },
)
score("tariff, raw km", {"fare_eur": (df["fare_eur"] - tariff_raw).abs() > 25})
blind = bad["duration_min"] & df["distance_km"].is_null()
print(
    f"   duration errors on rides with no distance, so no speed to judge them by: {blind.sum()}"
)

legit_long = df["true_distance_km"] > 20
iqr_long = (iqr(df["distance_km"]).fill_null(False) & legit_long).sum()
rule_long = (bad_distance.fill_null(False) & legit_long).sum()
print(
    f"4. genuine rides over 20 km: {legit_long.sum()}; flagged by 1.5 x IQR {iqr_long}, by distance > 100 km {rule_long}"
)

# 5. Repair what can be repaired, and check the repair against the truth
repaired = df.with_columns(
    distance_km=fixed_km,
    duration_min=pl.when(seconds).then(pl.col("duration_min") / 60)
    .when(hours).then(pl.col("duration_min") * 60)
    .otherwise(pl.col("duration_min")),
    fare_eur=pl.when(bad_fare).then(None).otherwise(pl.col("fare_eur")),
)  # fmt: skip
for col in ["distance_km", "duration_min", "fare_eur"]:
    both = repaired.select(pl.col(col), pl.col(f"true_{col}")).drop_nulls()
    diff = (both[col] - both[f"true_{col}"]).abs()
    small = float(diff.filter(diff <= 0.1).to_numpy().max())
    print(
        f"5. {col:<13} repaired: {(diff > 0.1).sum()} of {both.height:,} still off by over 0.1; others within {small:.3f}"
    )

# 6. Implied speed before any repair, in bands, for the chart
raw_speed = (df["distance_km"] / (df["duration_min"] / 60)).drop_nulls().to_numpy()
bands = [0, 1, 3, 10, 20, 30, 150, 1000, np.inf]
counts = np.histogram(raw_speed, bins=bands)[0]
print("6. rides by implied speed before repair (km/h):")
print(
    "   "
    + ", ".join(
        f"{bands[i]:g}-{bands[i + 1]:g}: {int(c):,}" for i, c in enumerate(counts)
    )
)
```

Output (`python3 ch3_3_outliers.py`):

```text
1. distribution of three columns:
   distance_km   median    2.72  99%   11.17  99.9%    20.35  max   8600.00
   duration_min  median   12.10  99%   41.70  99.9%   870.00  max   2988.00
   fare_eur      median    5.96  99%   14.66  99.9%    44.76  max    999.99
2. generic rules, scored against the answer key:
   z-score > 3      distance_km   flagged    102  right  102  precision 1.000  recall 1.000
   z-score > 3      duration_min  flagged    553  right  553  precision 1.000  recall 0.598
   z-score > 3      fare_eur      flagged    200  right  200  precision 1.000  recall 1.000
   1.5 x IQR        distance_km   flagged  9,249  right  102  precision 0.011  recall 1.000
   1.5 x IQR        duration_min  flagged  9,812  right  553  precision 0.056  recall 0.598
   1.5 x IQR        fare_eur      flagged  8,747  right  200  precision 0.023  recall 1.000
   MAD score > 3.5  distance_km   flagged  6,836  right  102  precision 0.015  recall 1.000
   MAD score > 3.5  duration_min  flagged  7,043  right  553  precision 0.079  recall 0.598
   MAD score > 3.5  fare_eur      flagged  5,864  right  200  precision 0.034  recall 1.000
3. rules from what the columns mean:
   domain rules     distance_km   flagged    102  right  102  precision 1.000  recall 1.000
   domain rules     duration_min  flagged    918  right  918  precision 1.000  recall 0.994
   domain rules     fare_eur      flagged    200  right  200  precision 1.000  recall 1.000
   tariff, raw km   fare_eur      flagged    300  right  198  precision 0.660  recall 0.990
   duration errors on rides with no distance, so no speed to judge them by: 6
4. genuine rides over 20 km: 107; flagged by 1.5 x IQR 107, by distance > 100 km 0
5. distance_km   repaired: 0 of 197,934 still off by over 0.1; others within 0.000
5. duration_min  repaired: 6 of 196,879 still off by over 0.1; others within 0.020
5. fare_eur      repaired: 0 of 199,800 still off by over 0.1; others within 0.000
6. rides by implied speed before repair (km/h):
   0-1: 548, 1-3: 14, 3-10: 28,365, 10-20: 155,989, 20-30: 9,461, 30-150: 0, 150-1000: 315, 1000-inf: 157
```

**Reading it.**

- **The quantiles give the problems away before any rule.** The median ride is 2.72 km and 99.9% are under 20.35 km, yet the maximum is 8,600 km. The 99.9th percentile of duration, 870 minutes, is fourteen hours: one ride in a thousand has a duration far beyond any plausible trip. Looking at a few high quantiles and the maximum of every numeric column is the first thing to do with new data.
- **The z-score did well here, and that is luck.** The injected errors are enormous (a factor of 60 or 1,000), so they sit far beyond 3 standard deviations. But it found only 553 of the 924 duration errors: durations recorded in hours are tiny, around 0.2, and a value near the bottom of the range is never 3 standard deviations from the mean of a skewed column. Errors that make a value too small, or only a little too large, are invisible to it.
- **IQR and MAD drown the errors in genuine rides.** Both flagged 6,000 to 10,000 values per column, of which at most 553 were wrong: a precision of 1% to 8%. Ride distances are skewed to the right, as most amounts and durations are, and these rules assume a symmetric distribution. Exercise L2.3 shows that computing the fences per city does not help. Every one of the 107 genuine rides over 20 km was flagged by the IQR rule; removing them would delete exactly the airport trips a fare model most needs to price correctly.
- **Rules from meaning were nearly perfect, but only in the right order.** The distance rule found all 102 metre errors and no genuine ride. The speed rules found 918 of the 924 duration errors with no false alarms. The fare rule found all 200 placeholders. Run on the raw distances instead, the tariff check also flagged the 102 rides with distances in metres, whose expected fares were enormous: the error in one column showed up as a false alarm in another. Repair the columns that others depend on first.
- **Missing values hide errors.** Six duration errors sit on rides whose distance is missing, so there is no speed to judge them by, and they survive every rule. Combinations of problems in one row are common, and each rule should say what it does when its inputs are missing.
- **Repair when the error is known, remove when it is not.** A duration in seconds divided by 60 is the true duration again; the program's repairs match the answer key to within 0.02 minutes, the rounding of the stored hours. A placeholder fare cannot be repaired, only set to missing. Removing a whole ride because one of its values is wrong throws away the other good values in it.

The chart shows why the speed rule works: real rides form one block between 1 and 30 km/h, and the errors sit far away on both sides, with nothing at all between 30 and 150 km/h. A gap like this in a derived quantity is the best evidence a threshold can have.

![Implied speed separates the recording errors from real rides. ch3_3_outliers.py, item 6 · the 200,000 original rides of dirty_rides.csv, before repair](images/03-1-implied-speed-separates-the-recording-errors.png)

*ch3\_3\_outliers.py, item 6 · the 200,000 original rides of dirty\_rides.csv, before repair*

When a column has no such gap, a threshold is a trade-off between false alarms and misses, and the choice depends on what each costs: a missed error that corrupts a model against a genuine ride that is set aside for a person to check.

## [L3] Why a value is missing

The usual questions about missing values (drop the rows? fill with the mean?) come too early. The first question is why the values are missing, because the answer decides which fixes are safe. The statistician Donald Rubin gave the three answers names in 1976:

| Mechanism | Meaning | In the dirty rides | What is safe |
| --- | --- | --- | --- |
| MCAR, missing completely at random | Whether a value is missing has nothing to do with any value, seen or unseen | Distance: lost by a random 1% of trips | Dropping the rows loses data but adds no bias |
| MAR, missing at random | Whether it is missing depends only on values you can see | Duration: missing for 6% of cash rides and 0.5% of card rides | Filling from the columns it depends on, or modelling with them |
| MNAR, missing not at random | Whether it is missing depends on the missing value itself | Rating: riders who would give a low rating skip it more often | Nothing inside the data fixes it; you need outside information |

The names are confusing (“missing at random” does not mean random), but the distinctions are not. This layer measures each mechanism, compares three ways of filling durations against the true values, and ends with the real gaps in the penguins.

```python
"""Chapter 3.3, layer 3: why a value is missing decides what you may do about it."""

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression  # type: ignore[import-untyped]
from sklearn.model_selection import cross_val_score  # type: ignore[import-untyped]
from sklearn.pipeline import make_pipeline  # type: ignore[import-untyped]
from sklearn.preprocessing import StandardScaler  # type: ignore[import-untyped]

copies = pl.read_parquet("data/dirty_copies.parquet")
truth = pl.read_parquet("data/dirty_truth.parquet")
errors = pl.any_horizontal(
    "unit_duration", "hours_duration", "gps_distance", "sentinel_fare"
)
rides = (
    pl.concat(
        [pl.read_csv("data/dirty_rides.csv", try_parse_dates=True), copies],
        how="horizontal",
    )
    .filter(pl.col("copy_kind") == "original")
    .join(truth, on="ride_id", how="left")
    # the errors of the previous layer, removed with the answer key to isolate this one
    .filter(~errors)
    .with_columns(payment=pl.col("true_payment"), city=pl.col("true_city"))
)
print(f"1. {rides.height:,} rides; missing values:")
for col in ["distance_km", "duration_min", "rating"]:
    print(
        f"   {col:<13} {rides[col].null_count():>6,} ({rides[col].null_count() / rides.height:.1%})"
    )

# 2. Does missingness depend on anything we can see?
rates = rides.group_by("payment").agg(
    pl.col("distance_km", "duration_min", "rating").is_null().mean().round(4),
    n=pl.len(),
)
print("2. share missing, by payment method:")
with pl.Config(tbl_hide_dataframe_shape=True, tbl_hide_column_data_types=True):
    print(rates.sort("payment"))

# 3. The answer key shows what the data cannot: missing ratings depend on the rating itself
by_true = (
    rides.group_by("true_rating")
    .agg(missing=pl.col("rating").is_null().mean().round(3))
    .sort("true_rating")
)
print(f"3. share of ratings missing, by the true rating: {dict(by_true.iter_rows())}")
observed, true_mean = float(rides["rating"].mean()), float(rides["true_rating"].mean())  # type: ignore[arg-type]
hidden = float(rides.filter(pl.col("rating").is_null())["true_rating"].mean())  # type: ignore[arg-type]
print(
    f"   mean of the ratings we have {observed:.4f}; true mean {true_mean:.4f}; true mean of the missing ones {hidden:.4f}"
)
print(
    f"   filling the gaps with the observed mean leaves the mean at {rides['rating'].fill_null(observed).to_numpy().mean():.4f}"
)

# 4. Duration is missing for a reason we can see (payment); compare ways of filling it
missing = rides["duration_min"].is_null()
known = rides.filter(~missing)
slope = {
    c: np.polyfit(g["distance_km"], g["duration_min"], 1)
    for (c,), g in known.drop_nulls("distance_km").group_by("city")
}
fills = {
    "overall mean": rides.select(
        pl.col("duration_min").fill_null(pl.col("duration_min").mean())
    ).to_series(),
    "median by city": rides.select(
        pl.col("duration_min").fill_null(pl.col("duration_min").median().over("city"))
    ).to_series(),
    "line on distance": rides.select(
        pl.col("duration_min").fill_null(
            pl.struct("city", "distance_km").map_elements(
                lambda r: (
                    float(np.polyval(slope[r["city"]], r["distance_km"]))
                    if r["distance_km"] is not None
                    else None
                ),
                return_dtype=pl.Float64,
            )
        )
    ).to_series(),
}
truth_missing = rides.filter(missing)["true_duration_min"].to_numpy()
corr_true = np.corrcoef(rides["true_distance_km"], rides["true_duration_min"])[0, 1]
print(
    f"4. {missing.sum():,} durations filled three ways; true sd {rides['true_duration_min'].std():.2f}, true correlation with distance {corr_true:.3f}"
)
for name, filled in fills.items():
    est = filled.filter(missing).to_numpy()
    ok = ~np.isnan(est)
    rmse = np.sqrt(np.mean((est[ok] - truth_missing[ok]) ** 2))
    both = rides.select(pl.col("distance_km"), d=filled).drop_nulls()
    corr = np.corrcoef(both["distance_km"], both["d"])[0, 1]
    print(
        f"   {name:<17} error (RMSE) {rmse:5.2f} min; filled column sd {filled.std():.2f}, correlation {corr:.3f}; left empty {int((~ok).sum())}"
    )

# 5. Penguins: real data, two kinds of gap
penguins = pl.read_csv("data/penguins.csv")
MEASURES = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
measured = penguins.drop_nulls(MEASURES)
print(
    f"5. penguins: {penguins.height} rows; {penguins.height - measured.height} with no measurements at all, dropped"
)
features = pl.concat(
    [measured.select(MEASURES), measured["species"].to_dummies(drop_first=True)],
    how="horizontal",
)
known_sex = measured["sex"].is_not_null().to_numpy()
X, y = features.to_numpy(), (measured["sex"] == "MALE").fill_null(False).to_numpy()
model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
acc = cross_val_score(model, X[known_sex], y[known_sex], cv=5)
print(
    f"   predicting sex from measurements and species: accuracy {acc.mean():.3f} (5 folds, {acc.min():.3f} to {acc.max():.3f})"
)
model.fit(X[known_sex], y[known_sex])
p_male = model.predict_proba(X[~known_sex])[:, 1]
gaps = (
    measured.filter(~pl.Series(known_sex))
    .select("species", "body_mass_g")
    .with_columns(p_male=np.round(p_male, 3))
)
print(
    f"   the {gaps.height} penguins with no recorded sex: "
    + "; ".join(f"{s} {m} g p(male)={p}" for s, m, p in gaps.iter_rows())
)
```

Output (`python3 ch3_3_missing.py`):

```text
1. 198,774 rides; missing values:
   distance_km    2,058 (1.0%)
   duration_min   3,120 (1.6%)
   rating        40,906 (20.6%)
2. share missing, by payment method:
┌─────────┬─────────────┬──────────────┬────────┬────────┐
│ payment ┆ distance_km ┆ duration_min ┆ rating ┆ n      │
╞═════════╪═════════════╪══════════════╪════════╪════════╡
│ card    ┆ 0.0104      ┆ 0.005        ┆ 0.2057 ┆ 159109 │
│ cash    ┆ 0.0101      ┆ 0.0588       ┆ 0.2064 ┆ 39665  │
└─────────┴─────────────┴──────────────┴────────┴────────┘
3. share of ratings missing, by the true rating: {1: 0.449, 2: 0.298, 3: 0.151, 4: 0.081, 5: 0.05}
   mean of the ratings we have 3.2552; true mean 2.9997; true mean of the missing ones 2.0136
   filling the gaps with the observed mean leaves the mean at 3.2552
4. 3,120 durations filled three ways; true sd 6.94, true correlation with distance 0.931
   overall mean      error (RMSE)  6.88 min; filled column sd 6.88, correlation 0.924; left empty 0
   median by city    error (RMSE)  7.06 min; filled column sd 6.89, correlation 0.923; left empty 0
   line on distance  error (RMSE)  2.52 min; filled column sd 6.93, correlation 0.932; left empty 36
5. penguins: 344 rows; 2 with no measurements at all, dropped
   predicting sex from measurements and species: accuracy 0.901 (5 folds, 0.881 to 0.910)
   the 9 penguins with no recorded sex: Adelie 3475 g p(male)=0.061; Adelie 4250 g p(male)=0.996; Adelie 3300 g p(male)=0.027; Adelie 3700 g p(male)=0.121; Adelie 2975 g p(male)=0.08; Gentoo 4100 g p(male)=0.006; Gentoo 4650 g p(male)=0.075; Gentoo 4725 g p(male)=0.065; Gentoo 4875 g p(male)=0.388
```

**Reading it.**

- **The data can show MAR, but it cannot tell MCAR from MNAR.** Split by payment, durations are missing ten times as often for cash (5.88% against 0.5%): missingness depends on a visible column, the signature of MAR. Distances are missing at the same rate either way, consistent with MCAR. Ratings are also missing at the same rate for both, 20.6%, and look just as random as distances. They are not: the answer key shows 44.9% of would-be 1-star ratings missing against 5% of 5-star ones. No test on the observed data can reveal this, because the evidence is exactly the values that are missing.
- **MNAR biases every summary, and filling does not help.** The ratings we have average 3.2552; the truth is 2.9997, and the riders who said nothing would have averaged 2.0136. Filling the gaps with the observed mean adds 40,906 copies of the biased number and leaves the mean at 3.2552. Any report of “average rating” from this data overstates satisfaction, and a model trained to predict ratings learns from the happier riders only. The fix has to come from outside the data: a follow-up survey of a random sample of non-responders (exercise L3.5), or a change in how ratings are collected.
- **The fact of being missing is information.** Riders who skipped the rating would have given, on average, more than a star less: 2.01 against 3.26. A column that marks which ratings were missing, as the pipeline in the next layer adds, can be a useful feature in its own right; filling the value without keeping that mark throws the information away.
- **Mean filling has an error as large as the spread of the data.** Filling each missing duration with the overall mean gave an error (root mean square error, RMSE) of 6.88 minutes, which is the standard deviation of duration itself: it uses no information about the ride. The median by city did slightly worse, because city explains little about duration and the median of a right-skewed column sits below its mean.
- **Filling from a related column is three times better, and still distorts.** A line fitted to duration against distance in each city cut the error to 2.52 minutes. But all three methods change the data's shape. Mean filling shrinks the spread (6.88 against 6.94) and weakens the correlation with distance (0.924 against 0.931), because the filled values ignore distance. Line filling puts every filled value exactly on the line, so the correlation comes out slightly too strong (0.932). Adding random noise of the size of the line's errors fixes the shape at the cost of a larger error per value; exercise L3.4 measures both. Which matters more depends on the use: a single best guess per ride, or a dataset whose relationships are right.
- **Gaps come in combinations.** 36 rides miss both duration and distance, so the line has nothing to work from. Every filling method needs a rule for when its inputs are missing too.
- **The penguins have two kinds of gap, and they need different treatment.** Two penguins have no measurements at all; they carry no information and are dropped. Nine lack only their sex. A logistic regression on the four measurements and the species predicts sex with 90.1% accuracy in 5-fold cross-validation, and is confident about most of the nine (probability of male under 0.13 or above 0.99). For the 4,875 g Gentoo it says 0.388, which is close to a coin flip. Filling sex with a prediction is reasonable only if the predicted value, or better its probability, is marked as predicted; dropping the nine rows is also defensible with 333 complete ones. Whether the nine are missing at random cannot be known from the data, which is exactly the MNAR problem again.

## [L3] A cleaning pipeline you can run twice

The layers so far explored the problems one at a time. In a project, the decisions become one function that every model and report depends on, and it has to meet a stricter standard than exploratory code:

- **It never changes its input.** The raw file is kept as it arrived, so any cleaning decision can be revisited and rerun.
- **Every rule lives in one place,** with its thresholds as named constants, so that a reviewer can read the decisions without reading the mechanics.
- **It counts what it changes.** A report of every step's changes is how anyone notices that this week's file had ten times the usual number of repaired durations.
- **It stops on the unexpected.** An unmapped label raises an error instead of becoming a new category or a null.
- **It is idempotent:** running it on its own output changes nothing. A function that would “repair” already-repaired durations again would corrupt any data that passes through it twice, which happens sooner or later.

```python
"""Chapter 3.3, layer 3: the cleaning steps as one function that reports what it changed and can run twice."""

import json
from pathlib import Path

import polars as pl

CITY = {
    "lisbon": "Lisbon", "lisboa": "Lisbon", "madrid": "Madrid", "porto": "Porto", "oporto": "Porto",
    "seville": "Seville", "sevilla": "Seville", "valencia": "Valencia", "valència": "Valencia",
}  # fmt: skip
PAYMENT = {"card": "card", "credit card": "card", "cash": "cash"}
CITIES, PAYMENTS = pl.Enum(sorted(set(CITY.values()))), pl.Enum(["card", "cash"])
TARIFFS = pl.read_csv("data/cities.csv").with_columns(pl.col("city").cast(CITIES))
MAX_KM, MIN_KMH, MAX_KMH, FARE_UNKNOWN, MAX_FARE_GAP = 100, 1, 150, 999.99, 25


def clean_rides(raw: pl.DataFrame) -> tuple[pl.DataFrame, dict[str, int]]:
    """Clean raw rides. Never changes `raw`; returns the clean frame and a count of every change."""
    report = {"rows in": raw.height}
    df = raw.with_columns(
        pl.col("city")
        .cast(pl.String)
        .str.normalize("NFC")
        .str.strip_chars()
        .str.to_lowercase(),
        pl.col("payment").cast(pl.String).str.strip_chars().str.to_lowercase(),
    )
    unknown = sorted(set(df["city"].unique()) - set(CITY)) + sorted(
        set(df["payment"].unique()) - set(PAYMENT)
    )
    if unknown:  # a label nobody has mapped yet: stop, rather than guess
        raise ValueError(f"unmapped labels: {unknown}")
    for col, table in [("city", CITY), ("payment", PAYMENT)]:
        rewritten = raw[col].cast(pl.String) != df[col].replace_strict(table)
        report[f"{col} labels rewritten"] = int(rewritten.sum())
    df = df.with_columns(
        pl.col("city").replace_strict(CITY).cast(CITIES),
        pl.col("payment").replace_strict(PAYMENT).cast(PAYMENTS),
    )

    n = df.height
    df = df.unique(maintain_order=True)
    report["exact duplicates removed"] = n - df.height
    keys = ["city", "distance_km", "fare_eur", "payment"]
    gap = pl.col("start").diff().dt.total_seconds().over(keys, order_by="start")
    n = df.height
    df = df.sort("start").filter(gap.is_null() | (gap > 60))
    report["near duplicates removed"] = n - df.height

    gps = pl.col("distance_km") > MAX_KM
    report["distances in metres repaired"] = df.select(gps.sum()).item()
    df = df.with_columns(
        pl.when(gps).then(pl.col("distance_km") / 1000).otherwise(pl.col("distance_km"))
    )
    speed = pl.col("distance_km") / (pl.col("duration_min") / 60)
    report["durations in seconds repaired"] = df.select((speed < MIN_KMH).sum()).item()
    report["durations in hours repaired"] = df.select((speed > MAX_KMH).sum()).item()
    df = df.with_columns(
        pl.when(speed < MIN_KMH).then(pl.col("duration_min") / 60)
        .when(speed > MAX_KMH).then(pl.col("duration_min") * 60)
        .otherwise(pl.col("duration_min"))
    )  # fmt: skip
    tariff = pl.col("base_fare_eur") + pl.col("per_km_eur") * pl.col("distance_km")
    bad_fare = (pl.col("fare_eur") == FARE_UNKNOWN) | (
        (pl.col("fare_eur") - tariff).abs() > MAX_FARE_GAP
    )
    df = df.join(TARIFFS, on="city", how="left")
    report["fares set to missing"] = df.select(bad_fare.sum()).item()
    df = df.with_columns(
        pl.when(bad_fare).then(None).otherwise(pl.col("fare_eur")).alias("fare_eur")
    )
    # Keep the fact that a rating is missing: unhappy riders skip the rating more often
    df = df.drop("country", "base_fare_eur", "per_km_eur").with_columns(
        pl.col("rating").cast(pl.Int8), rating_missing=pl.col("rating").is_null()
    )
    report["rows out"] = df.height
    return df.sort("ride_id"), report


raw = pl.read_csv("data/dirty_rides.csv", try_parse_dates=True)
clean, report = clean_rides(raw)
print("1. cleaning report:")
for step, count in report.items():
    print(f"   {step:<30} {count:>8,}")
clean.write_parquet("data/clean_rides.parquet")
Path("data/clean_report.json").write_text(json.dumps(report, indent=2))

# 2. Running it again on its own output must change nothing
again, report2 = clean_rides(clean.drop("rating_missing"))
changes = {k: v for k, v in report2.items() if k not in ("rows in", "rows out") and v}
print(
    f"2. second run: changes {changes or 'none'}; output identical: {again.equals(clean)}"
)

# 3. Scored against the answer key
truth = pl.read_parquet("data/dirty_truth.parquet")
scored = clean.join(truth, on="ride_id", how="left")
print(
    f"3. {clean.height:,} rows for {truth.height:,} rides; ride_ids unique: {clean['ride_id'].is_unique().all()}"
)
for col in ["city", "payment"]:
    right = (scored[col].cast(pl.String) == scored[f"true_{col}"]).sum()
    print(f"   {col:<13} correct {right:,}")
for col in ["distance_km", "duration_min", "fare_eur"]:
    both = scored.select(pl.col(col), pl.col(f"true_{col}")).drop_nulls()
    off = ((both[col] - both[f"true_{col}"]).abs() > 0.1).sum()
    print(
        f"   {col:<13} missing {scored[col].null_count():>5,}; present and off by over 0.1: {off}"
    )
print(
    f"   rating        missing {scored['rating'].null_count():,}; the cleaning cannot recover these, only mark them"
)
```

Output (`python3 ch3_3_pipeline.py`):

```text
1. cleaning report:
   rows in                         203,067
   city labels rewritten            16,017
   payment labels rewritten         10,187
   exact duplicates removed          2,037
   near duplicates removed           1,030
   distances in metres repaired        102
   durations in seconds repaired       548
   durations in hours repaired         370
   fares set to missing                200
   rows out                        200,000
2. second run: changes none; output identical: True
3. 200,000 rows for 200,000 rides; ride_ids unique: True
   city          correct 200,000
   payment       correct 200,000
   distance_km   missing 2,066; present and off by over 0.1: 0
   duration_min  missing 3,121; present and off by over 0.1: 6
   fare_eur      missing   200; present and off by over 0.1: 0
   rating        missing 41,151; the cleaning cannot recover these, only mark them
```

**Reading it.**

- **The report is the pipeline's most useful output.** It says what happened in numbers a person can check against expectations: about 8% of city labels and 5% of payment labels rewritten, 1.5% of rows removed as duplicates, and well under 1% of values repaired. Saved next to the clean data as `clean_report.json`, it makes the cleaning auditable, and comparing it from week to week is the simplest monitoring there is (chapter [3.8](08-data-at-scale.md) builds on this).
- **The counts differ slightly from the injected ones, for explainable reasons.** 16,017 city labels were rewritten, more than the 15,770 injected, because the duplicates of damaged rows were damaged too and were rewritten before being removed. 370 of the 371 hour errors were repaired; the last sits on a ride with no distance.
- **Idempotence is tested, not assumed.** Run on its own output, the function finds nothing to change and returns an identical frame. The speed rules make this work: a repaired duration gives a plausible speed, so the rule does not fire twice. A rule such as “divide every duration over 300 by 60” would also be wrong the second time it ran on a ride that really took six hours.
- **Against the answer key, the clean data is right wherever it has a value.** One row per ride, every label correct, every distance and fare that is present within 0.1 of the truth, and only the six unreachable durations still wrong. What the cleaning could not do is just as clear: 41,151 ratings are still missing, and no step of cleaning can bring them back; the `rating_missing` column at least keeps the fact.

### The same rules in Rust

A second, independent implementation of the same rules is a strong test of both. If the Python and Rust versions, written separately, produce the same report and the same rows, a misunderstanding in either would have to be made identically in both. This kind of check, comparing two implementations on the same input, is called differential testing. The Rust crate `rust/ch3_3` reads the dirty CSV with the csv and serde crates, applies the rules in the same order, writes its own clean CSV, and compares its report with the one the Python pipeline saved.

```rust
//! Chapter 3.3: the cleaning rules of the Python pipeline, written again in Rust.

use jiff::civil::DateTime;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashMap, HashSet};
use unicode_normalization::UnicodeNormalization;

#[derive(Debug, Clone, Deserialize, Serialize)]
pub struct Ride {
    pub ride_id: i64,
    pub city: String,
    pub start: String,
    pub distance_km: Option<f64>,
    pub duration_min: Option<f64>,
    pub fare_eur: Option<f64>,
    pub payment: String,
    pub rating: Option<f64>,
}

/// City name -> (base fare, price per km).
pub type Tariffs = HashMap<String, (f64, f64)>;
/// Counts of every change, under the same names as the Python report.
pub type Report = BTreeMap<String, u64>;

const MAX_KM: f64 = 100.0;
const MIN_KMH: f64 = 1.0;
const MAX_KMH: f64 = 150.0;
const FARE_UNKNOWN: f64 = 999.99;
const MAX_FARE_GAP: f64 = 25.0;

/// Map a label to its canonical name after NFC, trimming and lower-casing; `None` if nobody mapped it.
pub fn canonical<'a>(label: &str, table: &'a [(&str, &str)]) -> Option<&'a str> {
    let key: String = label.nfc().collect::<String>().trim().to_lowercase();
    table
        .iter()
        .find(|(alias, _)| *alias == key)
        .map(|(_, name)| *name)
}

pub const CITY: [(&str, &str); 9] = [
    ("lisbon", "Lisbon"),
    ("lisboa", "Lisbon"),
    ("madrid", "Madrid"),
    ("porto", "Porto"),
    ("oporto", "Porto"),
    ("seville", "Seville"),
    ("sevilla", "Seville"),
    ("valencia", "Valencia"),
    ("valència", "Valencia"),
];
pub const PAYMENT: [(&str, &str); 3] =
    [("card", "card"), ("credit card", "card"), ("cash", "cash")];

fn add(report: &mut Report, key: &str, n: u64) {
    *report.entry(key.to_string()).or_insert(0) += n;
}

/// Clean rides with the same rules, in the same order, as `clean_rides` in ch3_3_pipeline.py.
pub fn clean(raw: Vec<Ride>, tariffs: &Tariffs) -> Result<(Vec<Ride>, Report), String> {
    let mut report = Report::new();
    add(&mut report, "rows in", raw.len() as u64);
    for key in [
        "city labels rewritten",
        "payment labels rewritten",
        "exact duplicates removed",
        "near duplicates removed",
        "distances in metres repaired",
        "durations in seconds repaired",
        "durations in hours repaired",
        "fares set to missing",
    ] {
        add(&mut report, key, 0);
    }

    // 1. Labels; an unmapped label stops the run
    let mut rows = Vec::with_capacity(raw.len());
    for mut r in raw {
        let city = canonical(&r.city, &CITY).ok_or(format!("unmapped city {:?}", r.city))?;
        let pay =
            canonical(&r.payment, &PAYMENT).ok_or(format!("unmapped payment {:?}", r.payment))?;
        add(
            &mut report,
            "city labels rewritten",
            u64::from(r.city != city),
        );
        add(
            &mut report,
            "payment labels rewritten",
            u64::from(r.payment != pay),
        );
        (r.city, r.payment) = (city.to_string(), pay.to_string());
        rows.push(r);
    }

    // 2. Exact duplicates: keep the first of identical rows
    let mut seen = HashSet::new();
    let n = rows.len();
    rows.retain(|r| seen.insert(format!("{r:?}")));
    add(
        &mut report,
        "exact duplicates removed",
        (n - rows.len()) as u64,
    );

    // 3. Near duplicates: same city, distance, fare and payment, started at most 60 s after the previous one
    let parse = |s: &str| s.parse::<DateTime>().map_err(|e| e.to_string());
    let mut times = Vec::with_capacity(rows.len());
    for r in &rows {
        times.push(parse(&r.start)?);
    }
    let mut order: Vec<usize> = (0..rows.len()).collect();
    order.sort_by_key(|&i| times[i]);
    let mut last: HashMap<String, DateTime> = HashMap::new();
    let mut drop = vec![false; rows.len()];
    for &i in &order {
        let r = &rows[i];
        let key = format!(
            "{}|{:?}|{:?}|{}",
            r.city, r.distance_km, r.fare_eur, r.payment
        );
        if let Some(prev) = last.insert(key, times[i]) {
            drop[i] = times[i].duration_since(prev).as_millis() <= 60_000;
        }
    }
    add(
        &mut report,
        "near duplicates removed",
        drop.iter().filter(|&&d| d).count() as u64,
    );
    let mut kept: Vec<Ride> = rows
        .into_iter()
        .zip(drop)
        .filter(|(_, d)| !d)
        .map(|(r, _)| r)
        .collect();

    // 4. Values: distance first, then duration (from speed), then fare (from the city's tariff)
    for r in &mut kept {
        if let Some(d) = r.distance_km.filter(|&d| d > MAX_KM) {
            r.distance_km = Some(d / 1000.0);
            add(&mut report, "distances in metres repaired", 1);
        }
        if let (Some(d), Some(t)) = (r.distance_km, r.duration_min) {
            let speed = d / (t / 60.0);
            if speed < MIN_KMH {
                r.duration_min = Some(t / 60.0);
                add(&mut report, "durations in seconds repaired", 1);
            } else if speed > MAX_KMH {
                r.duration_min = Some(t * 60.0);
                add(&mut report, "durations in hours repaired", 1);
            }
        }
        if let Some(f) = r.fare_eur {
            let (base, per_km) = tariffs[&r.city];
            let far = r
                .distance_km
                .is_some_and(|d| (f - (base + per_km * d)).abs() > MAX_FARE_GAP);
            if f == FARE_UNKNOWN || far {
                r.fare_eur = None;
                add(&mut report, "fares set to missing", 1);
            }
        }
    }
    kept.sort_by_key(|r| r.ride_id);
    add(&mut report, "rows out", kept.len() as u64);
    Ok((kept, report))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ride(id: i64, city: &str, start: &str, km: f64, min: f64, fare: f64) -> Ride {
        Ride {
            ride_id: id,
            city: city.into(),
            start: start.into(),
            distance_km: Some(km),
            duration_min: Some(min),
            fare_eur: Some(fare),
            payment: "Card".into(),
            rating: None,
        }
    }

    fn tariffs() -> Tariffs {
        HashMap::from([("Lisbon".to_string(), (3.25, 0.95))])
    }

    #[test]
    fn labels_are_normalized_and_unknown_ones_refused() {
        assert_eq!(canonical(" LISBOA ", &CITY), Some("Lisbon"));
        assert_eq!(canonical("Vale\u{300}ncia", &CITY), Some("Valencia"));
        let bad = vec![ride(1, "Coimbra", "2026-01-01T10:00:00", 2.0, 8.0, 5.0)];
        assert!(clean(bad, &tariffs()).is_err());
    }

    #[test]
    fn repairs_and_duplicates() {
        let rows = vec![
            ride(1, "lisbon", "2026-01-01T10:00:00", 2.0, 8.0, 5.15),
            ride(1, "lisbon", "2026-01-01T10:00:00", 2.0, 8.0, 5.15), // exact copy
            ride(2, "Lisboa", "2026-01-01T10:00:20", 2.0, 8.0, 5.15), // booked again 20 s later
            ride(3, "Lisbon", "2026-01-02T10:00:00", 3000.0, 12.0, 6.1), // metres
            ride(4, "Lisbon", "2026-01-03T10:00:00", 3.0, 720.0, 6.1), // seconds
            ride(5, "Lisbon", "2026-01-04T10:00:00", 3.0, 0.2, 999.99), // hours, unknown fare
        ];
        let (out, report) = clean(rows, &tariffs()).unwrap();
        assert_eq!(
            out.iter().map(|r| r.ride_id).collect::<Vec<_>>(),
            vec![1, 3, 4, 5]
        );
        assert_eq!(out[1].distance_km, Some(3.0));
        assert_eq!(out[2].duration_min, Some(12.0));
        assert_eq!(out[3].duration_min, Some(12.0));
        assert_eq!(out[3].fare_eur, None);
        assert_eq!(report["exact duplicates removed"], 1);
        assert_eq!(report["near duplicates removed"], 1);
    }
}
```

```rust
//! Chapter 3.3: clean the dirty rides in Rust and check the report against the Python pipeline's.

use ch3_3::{Report, Ride, Tariffs, clean};
use std::error::Error;
use std::time::Instant;

fn main() -> Result<(), Box<dyn Error>> {
    let t0 = Instant::now();
    let mut tariffs = Tariffs::new();
    for row in csv::Reader::from_path("../../python/data/cities.csv")?.records() {
        let row = row?;
        tariffs.insert(row[0].to_string(), (row[2].parse()?, row[3].parse()?));
    }
    let raw: Vec<Ride> = csv::Reader::from_path("../../python/data/dirty_rides.csv")?
        .deserialize()
        .collect::<Result<_, _>>()?;
    let read = t0.elapsed();
    let (rows, report) = clean(raw, &tariffs)?;
    let cleaned = t0.elapsed() - read;
    let mut w = csv::Writer::from_path("../../python/data/clean_rides_rust.csv")?;
    for r in &rows {
        w.serialize(r)?;
    }
    w.flush()?;

    let python: Report = serde_json::from_str(&std::fs::read_to_string(
        "../../python/data/clean_report.json",
    )?)?;
    println!("{:<30} {:>8} {:>8}", "step", "Rust", "Python");
    for (step, n) in &report {
        let p = python.get(step).copied();
        let mark = if p == Some(*n) { "" } else { "  <- differs" };
        println!(
            "{step:<30} {n:>8} {:>8}{mark}",
            p.map_or("-".to_string(), |v| v.to_string())
        );
    }
    println!("same report as Python: {}", report == python);
    println!(
        "read {:.0} ms, clean {:.0} ms, total with writing {:.0} ms",
        read.as_secs_f64() * 1e3,
        cleaned.as_secs_f64() * 1e3,
        t0.elapsed().as_secs_f64() * 1e3
    );
    Ok(())
}
```

Output (`cargo run --release` in `rust/ch3_3`, after `ch3_3_pipeline.py`; the fourth of four runs), then `cargo test --release`:

```text
step                               Rust   Python
city labels rewritten             16017    16017
distances in metres repaired        102      102
durations in hours repaired         370      370
durations in seconds repaired       548      548
exact duplicates removed           2037     2037
fares set to missing                200      200
near duplicates removed            1030     1030
payment labels rewritten          10187    10187
rows in                          203067   203067
rows out                         200000   200000
same report as Python: true
read 68 ms, clean 618 ms, total with writing 752 ms

test tests::repairs_and_duplicates ... ok
test tests::labels_are_normalized_and_unknown_ones_refused ... ok
```

**Reading it.**

- **The two implementations agree on every count.** The exercise check program goes further and compares the rows: the same 200,000 ride ids, the same labels, the same missing values, and numbers that differ by at most 3.6 × 10⁻¹⁵, the last bit of a floating-point number. Getting there took care over details a single implementation would never expose: both normalize to NFC before lower-casing, both treat a comparison with a missing distance as “no flag”, and both keep the first of two identical rows in file order.
- **The types say what may be missing.** In the `Ride` struct, `distance_km: Option<f64>` declares that a distance can be absent, and the compiler then refuses any arithmetic on it until the code has said what happens when it is. The Python version handles the same cases through Polars' null rules, which are correct here but invisible in the code.
- **The tests pin the rules down on six hand-written rides:** one exact copy, one rebooking 20 seconds later, and one of each value error. They run in milliseconds and would catch a change to any rule's order or threshold.
- **Speed was not the aim, and the timing shows it.** Over four runs the whole program took 740 to 819 ms, of which cleaning was 608 to 654 ms. Most of that goes to formatting each row as text to detect exact duplicates, the simplest correct method rather than the fastest. Chapter [2.10](../part-02-programming-and-tools/10-python-and-rust-together.md) showed how to make such code fast when it needs to be; a cleaning step that runs once a day rarely does.

## Summary

- Score cleaning methods against known errors: inject problems into clean data, keep an answer key, and measure precision (how many flags were right) and recall (how many errors were flagged).
- Labels: normalize the form first (NFC, strip, one case), then map aliases to canonical names with a reviewed table, cast to an `Enum`, and stop on values nobody has mapped. Fuzzy matching proposes additions; a person accepts them.
- Exact duplicates are found by comparing whole rows, and checked by testing that the key is unique. Near duplicates need a definition (which columns, how close in time), and the definition trades false matches against misses.
- Generic outlier rules (z-score, IQR, MAD) assume symmetric data, flag thousands of genuine values in skewed columns, and miss errors that make values too small. Rules from meaning, applied in dependency order, found nearly every injected error with no false alarms. Repair what can be repaired; never delete rare but real values.
- Ask why values are missing before filling them. MCAR is safe to drop, MAR can be filled from the columns it depends on, and MNAR biases every summary and cannot be detected or fixed from the data alone. Mean filling shrinks spread and weakens correlations; regression filling strengthens them unless noise is added. Keep an indicator of what was missing.
- A cleaning function should leave its input untouched, keep its rules in one place, report every change, stop on the unexpected and be idempotent. A second implementation that agrees on every count is strong evidence that both are right.

## Cheat sheet

| Task | Code |
| --- | --- |
| Normalize labels | `pl.col(c).str.normalize("NFC").str.strip_chars().str.to_lowercase()` |
| Map aliases, unknown to null | `.replace_strict(TABLE, default=None).cast(pl.Enum(names))` |
| Stop on unknown labels | `if set(df[c].unique()) - set(TABLE): raise ValueError(...)` |
| Suggest a match | `difflib.get_close_matches(value, TABLE.keys(), n=2, cutoff=0.75)` |
| Exact duplicates | `df.is_duplicated()`, `df.unique(maintain_order=True)` |
| Is the key unique? | `df["ride_id"].is_unique().all()` |
| Gap to previous matching row | `pl.col("start").diff().dt.total_seconds().over(keys, order_by="start")` |
| IQR fences | `q1 - 1.5 * (q3 - q1)`, `q3 + 1.5 * (q3 - q1)` |
| Robust z-score | `abs(x - median) / (1.4826 * median(abs(x - median)))` |
| Derived plausibility check | `speed = distance_km / (duration_min / 60)`; flag `< 1` or `> 150` |
| Missing share by group | `df.group_by(g).agg(pl.col(c).is_null().mean())` |
| Keep the missing mark | `rating_missing=pl.col("rating").is_null()` |
| Regression fill with noise | `np.polyval(coef, x) + rng.normal(0, residual_sd, n)` |
| Idempotence test | `clean(clean(raw)) == clean(raw)` |

## Exercises

**L2.1.** A second penguin dataset writes sex as “MALE”, “f”, “Male”, “female”, “unknown”, “FEMALE” and “M”. Map them to an `Enum` of female and male, with “unknown” becoming null, so that any other value stops the run.

**L2.2.** The near-duplicate rule found no genuine rides with a 60-second window. How many genuine, different rides would it flag with windows of 10 minutes, 1 hour and 1 day?

**L2.3.** Does the IQR rule on fares work better if the fences are computed separately for each city?

**L3.4.** Fill the missing durations with a straight line on distance, and again with the line plus random noise of the size of its errors. Compare the error per value, and the standard deviation and the correlation with distance of the filled column, with the truth.

**L3.5.** Suppose a follow-up survey reaches a random 10% of the riders who gave no rating, and gets their true rating. Use it to estimate the true mean rating.

**L3.6.** Add a check that stops the pipeline if more than 1% of fares had to be set to missing. Does the dirty file pass? Does a file where one fare in 20 is unknown?

**Answer sketches.** The numbers come from `ch3_3_exercise_check.py`, whose output is saved as `ch3_3_exercise_check.out`.

- **L2.1.** Strip and lowercase, then `replace_strict` with a table in which “m” and “male” map to male, “f” and “female” to female, and “unknown” to `None`; cast to `pl.Enum(["female", "male"])`. All seven values map as intended, and a value such as “x” raises `InvalidOperationError`, because `replace_strict` without a default refuses values missing from the table. “Unknown” is a known value meaning missing; “x” is an unknown value. Keeping the two apart is the point.
- **L2.2.** Among the 200,000 genuine rides (duplicates removed), pairs with the same city, distance, fare and payment occur within 10 minutes 5 times, within an hour 33 times and within a day 782 times. Only the 60-second window is free of coincidences, which is why it is right here; with ten times the traffic, coincidences would appear in it too, and the key would need another column.
- **L2.3.** No. Per city, the fences flag 8,846 fares instead of 8,747, still with all 200 placeholders among them and still a precision of 0.023. The problem is not that cities differ, but that fares within each city are skewed: long rides are rare but real, and IQR fences built for symmetric data call them outliers.
- **L3.4.** The line alone gives an error of 2.52 minutes per value; with noise, 3.56 minutes. But the filled column's standard deviation is 6.927 with the line alone and 6.934 with noise, the latter equal to the truth's 6.934; and its correlation with distance is 0.9316 against the truth's 0.9307, which the noisy version matches exactly. Use the plain prediction when each value is a best guess for one ride; use the noisy one, or multiple imputation (several noisy fills whose results are combined), when the dataset's relationships must stay right.
- **L3.5.** The 4,115 surveyed riders have a mean true rating of 2.017. Combining them with the observed ratings, weighted by how many riders each group represents, gives 3.0009, against a true 3.0000; the observed ratings alone gave 3.2552. A small random sample of the missing group is worth more than any amount of modelling on the rest, because it is the only information about the missing values that does not come from the people who answered.
- **L3.6.** In the dirty file 0.10% of fares were set to missing, so the run continues. With one fare in 20 unknown, the share is 5.09% and the check stops the run. Such a check catches problems upstream, such as a payment system that started writing 999.99 for every fare after an update, which no row-level rule would treat as anything but a stream of individually valid repairs.

## Interview questions

**L2. How would you handle a categorical column with inconsistent spellings?** Normalize the form (Unicode form, whitespace, case) to remove differences that carry no meaning, then map the remaining aliases to canonical values with an explicit table that is reviewed like code. Cast to a type that allows only the known values, and make unmapped values fail loudly or be routed for review, rather than becoming new categories. Use similarity measures only to suggest additions to the table.

**L2. What is the difference between exact and near duplicates, and how do you find each?** Exact duplicates are identical rows, found by comparing all columns, and caused by double loading or retried messages. Near duplicates are the same real event recorded twice with small differences, found by matching on a chosen set of columns within a tolerance, such as a time window. The choice of columns and tolerance trades false matches against misses, so it should be checked on a sample by hand.

**L2. Someone asks you to “remove the outliers”. What do you do?** Ask what they are for. First find out whether the extreme values are errors or rare real events: look at them, and check them against what the data means (impossible speeds, negative amounts, placeholder values). Repair or remove errors; keep real values, possibly with a model that handles them, such as a robust loss. Generic rules like 1.5 × IQR flag large numbers of genuine values in skewed data.

**L2. Why can the z-score miss outliers even when they are extreme?** The mean and standard deviation it uses are themselves pulled by the outliers, which can mask them (a robust version uses the median and MAD). And it only sees distance from the mean: an error that makes a value small, inside the bulk of a skewed distribution, is never 3 standard deviations away.

**L3. Explain MCAR, MAR and MNAR, with an example of each.** MCAR: missingness unrelated to any value, such as a sensor that drops random readings; dropping rows is unbiased. MAR: missingness depends on observed values, such as durations missing more often for cash rides; it can be handled by conditioning on those values. MNAR: missingness depends on the missing value itself, such as dissatisfied customers skipping surveys; it biases results and needs outside information or explicit assumptions.

**L3. What are the problems with filling missing values with the mean?** It ignores everything else known about the row, so each filled value has an error as large as the column's spread. It shrinks the variance, weakens correlations with other columns, and, when the data is MNAR, keeps the bias. It also hides which values were filled unless an indicator is kept.

**L3. How do you test a data cleaning pipeline?** Inject known errors into clean data and measure what the pipeline finds and how close its repairs come; test idempotence by running it on its own output; unit-test each rule on small hand-written cases; check invariants on every run (unique keys, value ranges, row counts in and out); and monitor the per-step change counts over time. An independent second implementation that agrees is a strong extra check for critical pipelines.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2 | Hadley Wickham, “Tidy Data”, *Journal of Statistical Software* 59(10) (2014) | What clean data should look like, as a target for cleaning |
| L2 | Christophe Leys and others, “Detecting outliers: Do not use standard deviation around the mean, use absolute deviation around the median”, *Journal of Experimental Social Psychology* 49 (2013) | The case for MAD over the z-score, in four pages |
| L2 | Peter Christen, *Data Matching* (Springer, 2012) | Record linkage and deduplication in depth, beyond exact and near duplicates |
| L3 | Donald B. Rubin, “Inference and Missing Data”, *Biometrika* 63(3) (1976) | The paper that defined the missing-data mechanisms |
| L3 | Stef van Buuren, *Flexible Imputation of Missing Data*, 2nd edition (free at stefvanbuuren.name/fimd) | Multiple imputation in practice, with code and diagnostics |
| L3 | Roderick Little and Donald Rubin, *Statistical Analysis with Missing Data*, 3rd edition (Wiley, 2019) | The standard reference on the theory |
| L3 | Ihab Ilyas and Xu Chu, *Data Cleaning* (ACM Books, 2019) | Error detection and repair as a research field, including rule-based and learned methods |

---

[Contents](../README.md) · [Part III](README.md) · [← 3.2 Getting and storing data](02-getting-and-storing-data.md) · [3.4 Exploratory data analysis →](04-exploratory-data-analysis.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
