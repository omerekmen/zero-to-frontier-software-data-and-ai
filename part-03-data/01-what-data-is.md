# 3.1 What data is

[Contents](../README.md) · [Part III](README.md) · [3.2 Getting and storing data →](02-getting-and-storing-data.md) · [Code](code/)

A model never sees a ride, a penguin or a photograph. It sees numbers, and someone decided how each thing became numbers. This chapter is about that decision. It starts with the columns of a table and the question that comes before any statistic: what kind of thing does this column hold, and which calculations mean something for that kind? It then takes the data that does not arrive as a table (images, sound, text, time series and graphs) and shows the array each one becomes. It ends with two practical matters that decide whether a dataset fits on a machine and whether two pieces of text are equal: how many bytes each choice of storage type costs, and how text is stored.

## Level map

| Layer | Level | Read it if |
| --- | --- | --- |
| What kind of thing a column holds | L1 | You have never worked with data, or you have computed averages without asking whether they meant anything |
| Data that is not a table | L2 | You know tables and want to see how images, sound, text, time series and graphs become arrays |
| What data costs in bytes | L2 | Your data is large enough that memory or loading time matters, or you choose column types |
| Text is harder than it looks | L2 | You compare, clean or count text, in any language |

An L1 reader can read the first layer, the summary and the L1 exercises and move on to chapter [3.2](02-getting-and-storing-data.md). The L2 layers are independent of each other and can be read in any order.

## Prerequisites

From Part II: reading files and selecting columns with Polars (chapter [2.4](../part-02-programming-and-tools/04-tabular-data-tools.md)) and NumPy arrays (chapter [2.3](../part-02-programming-and-tools/03-numpy-and-vectorization.md)). The time series section uses correlation (Part I, statistics). The Rust section assumes chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md).

The programs were run with Python 3.15.2, Polars 2.2.0, NumPy 2.5.5, scikit-learn 1.10.0 and NetworkX 3.7, and Rust 1.100.1 with the crates unicode-normalization 0.1.26 and unicode-segmentation 1.14.0, on a Linux machine with 2 cores. Every Python program is run from the `python` folder of the code for this part, after `make_rides.py` and `get_data.py` have written the files in `data` (see the Datasets section of the Overview tab).

## [L1] What kind of thing a column holds

Most data in companies arrives as a table. Each row describes one thing (a ride, a penguin, a customer) and each column records one property of it. Data in this shape is called structured or tabular data, and it is what chapters [3.2](02-getting-and-storing-data.md) to [3.6](06-splitting-and-validation.md) mostly work with.

Every column has two descriptions, and only one of them is in the file. The file records how the values are stored: as whole numbers, as decimal numbers or as text. It does not record what the values mean. The number 3 in a column of ratings, the number 3 in a column of distances and the number 3 in a column of customer ids look identical to a computer, but adding, averaging or comparing them means something different in each case, or nothing at all. Deciding what kind of thing a column holds is a judgement that a person makes, and most of the mistakes in this part start with getting it wrong.

The classic way to describe the kinds comes from the psychologist S. S. Stevens, who in 1946 sorted measurements into four levels. Each level allows everything the level above it allows, plus more:

| Level | What the values tell you | Calculations that mean something | Examples in this part |
| --- | --- | --- | --- |
| Nominal | Which group a thing belongs to; no order | Count each value, find the most common, test whether two values are equal | City, payment method, penguin species, island, sex |
| Ordinal | Order, but not how far apart the values are | All of the above, plus sort, median, percentiles | Rating 1 to 5, clothing sizes S, M, L |
| Interval | Equal steps, but zero is an arbitrary point | All of the above, plus differences and the mean | Dates and times, temperature in °C |
| Ratio | Equal steps and a true zero, meaning none of the quantity | All of the above, plus ratios such as “twice as far” | Distance, duration, fare, body mass, counts |

Nominal and ordinal columns are together called categorical; interval and ratio columns are numeric. A numeric column is continuous when any value in a range is possible (a distance) and discrete when only separate values are possible (a count of passengers). A fifth kind sits outside the table: an identifier, such as a ride id, which only names a row. An identifier is stored as a number, but it is not a measurement, and it should never be given to a model as one.

Stevens' levels are a guide, not a law. Statisticians have criticised treating them as rules that forbid calculations, and in practice people average ratings all the time, sometimes usefully. What the levels give you is the question to ask before each calculation: does this operation assume something about the values that is not true?

The program below describes every column of the rides and of the penguins, records the kind of each one by hand, and then tries calculations that do and do not make sense.

```python
"""Chapter 3.1, layer 1: what kind of thing each column holds, and why the kind matters."""

import numpy as np
import polars as pl

rides = pl.read_csv("data/rides.csv", try_parse_dates=True)
penguins = pl.read_csv("data/penguins.csv")

# The kind of each column is a judgement about what the values mean; the file does not record it.
KIND = {
    "ride_id": "identifier",
    "city": "categorical, nominal",
    "start": "date and time (interval)",
    "distance_km": "numeric, continuous (ratio)",
    "duration_min": "numeric, continuous (ratio)",
    "fare_eur": "numeric, continuous (ratio)",
    "payment": "categorical, nominal (two values)",
    "rating": "categorical, ordinal",
    "species": "categorical, nominal",
    "island": "categorical, nominal",
    "bill_length_mm": "numeric, continuous (ratio)",
    "bill_depth_mm": "numeric, continuous (ratio)",
    "flipper_length_mm": "numeric, continuous (ratio)",
    "body_mass_g": "numeric, continuous (ratio)",
    "sex": "categorical, nominal (two values)",
}


def describe(name: str, df: pl.DataFrame) -> None:
    print(f"{name}: {df.height:,} rows, {df.width} columns")
    print(f"   {'column':<18} {'stored as':<14} {'distinct':>9} {'missing':>8}  kind")
    for col in df.columns:
        s = df[col]
        stored = type(s.dtype).__name__  # Datetime rather than its full parameters
        distinct = s.drop_nulls().n_unique()
        print(
            f"   {col:<18} {stored:<14} {distinct:>9,} {s.null_count():>8,}  {KIND[col]}"
        )


describe("1. rides", rides)
describe("2. penguins", penguins)

# 3. What each kind allows
print("3. operations that do and do not make sense:")
print(
    f"   mean ride_id = {np.mean(rides['ride_id'].to_numpy())}: computable, meaningless"
)
r = rides["rating"].drop_nulls().to_numpy()
counts = np.bincount(r)[1:].tolist()
print(
    f"   rating: mean {r.mean():.4f}, median {np.median(r)}; counts of 1 to 5: {counts}"
)
gap = rides["start"].max() - rides["start"].min()  # type: ignore[operator]
print(f"   start: a difference is a duration ({gap}); 'twice as late' has no meaning")
km = rides["distance_km"].to_numpy()
p90, p50 = np.quantile(km, [0.9, 0.5])
print(
    f"   distance_km: ratios mean something: the 90th percentile ({p90:.2f} km) is {p90 / p50:.2f} times the median ({p50:.2f} km)"
)
islands = penguins["island"].unique(maintain_order=True).to_list()
codes = {name: i for i, name in enumerate(islands)}  # what a categorical type stores
print(f"   island as codes in order of first appearance: {codes}")
print("   a model reading the codes as numbers would treat Dream as 'twice' Biscoe")
MEASUREMENTS = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
no_measurements = penguins.filter(pl.all_horizontal(pl.col(MEASUREMENTS).is_null()))
only_sex = penguins.filter(
    pl.col("sex").is_null() & pl.all_horizontal(pl.col(MEASUREMENTS).is_not_null())
)
print(
    f"4. penguins with a missing value: {penguins.height - penguins.drop_nulls().height}"
)
print(
    f"   every measurement missing: {no_measurements.height}; only sex missing: {only_sex.height}"
)
```

Output (`python3 ch3_1_columns.py`):

```text
1. rides: 1,000,000 rows, 8 columns
   column             stored as       distinct  missing  kind
   ride_id            Int64          1,000,000        0  identifier
   city               String                 5        0  categorical, nominal
   start              Datetime         938,121        0  date and time (interval)
   distance_km        Float64            2,301        0  numeric, continuous (ratio)
   duration_min       Float64              895        0  numeric, continuous (ratio)
   fare_eur           Float64            2,411        0  numeric, continuous (ratio)
   payment            String                 2        0  categorical, nominal (two values)
   rating             Int64                  5  150,208  categorical, ordinal
2. penguins: 344 rows, 7 columns
   column             stored as       distinct  missing  kind
   species            String                 3        0  categorical, nominal
   island             String                 3        0  categorical, nominal
   bill_length_mm     Float64              164        2  numeric, continuous (ratio)
   bill_depth_mm      Float64               80        2  numeric, continuous (ratio)
   flipper_length_mm  Int64                 55        2  numeric, continuous (ratio)
   body_mass_g        Int64                 94        2  numeric, continuous (ratio)
   sex                String                 2       11  categorical, nominal (two values)
3. operations that do and do not make sense:
   mean ride_id = 499999.5: computable, meaningless
   rating: mean 2.9974, median 3.0; counts of 1 to 5: [170379, 169916, 170601, 169287, 169609]
   start: a difference is a duration (89 days, 23:59:37); 'twice as late' has no meaning
   distance_km: ratios mean something: the 90th percentile (5.86 km) is 2.15 times the median (2.72 km)
   island as codes in order of first appearance: {'Torgersen': 0, 'Biscoe': 1, 'Dream': 2}
   a model reading the codes as numbers would treat Dream as 'twice' Biscoe
4. penguins with a missing value: 11
   every measurement missing: 2; only sex missing: 9
```

**Reading it.**

- **The stored type and the kind disagree in four places.** `ride_id` and `rating` are stored as `Int64`, the same as a count would be, although one is an identifier and the other is ordinal. `flipper_length_mm` and `body_mass_g` are also `Int64`, but they are continuous measurements that happen to have been recorded in whole millimetres and grams. The stored type is a fact about the file; the kind column on the right is a decision, and the program had to be told it.
- **The distinct counts are a quick test of kind.** A column with 5 distinct values in a million rows (`city`) is almost certainly categorical; one with a distinct value for every row (`ride_id`) is almost certainly an identifier. `distance_km` has only 2,301 distinct values because the distances are rounded to 0.01 km: every continuous measurement is recorded at some resolution.
- **The mean of the ride ids is 499,999.5**, a number that describes nothing, because the ids are labels. Nothing in the computer stops you computing it.
- **The ratings average 2.9974** and their median is 3. The median only uses the order of the values, so it is safe for an ordinal column. The mean assumes the step from 1 to 2 is the same size as the step from 4 to 5, which nobody asked the passengers. The counts show that the ratings in this generated data are spread almost evenly over 1 to 5.
- **Times allow differences but not ratios.** The gap between the first and last ride is 89 days, 23 hours, 59 minutes and 37 seconds, a meaningful quantity. Saying that one ride started twice as late as another depends on where you put zero, so it means nothing.
- **Distances allow ratios.** A 90th percentile 2.15 times the median is a true statement about trip lengths, because a distance of 0 km means no distance at all.
- **Categories stored as codes look like numbers.** A categorical type stores each island as a small integer: Torgersen 0, Biscoe 1, Dream 2, in order of first appearance. The codes are an efficient way to store the names, but a model that reads them as numbers learns that Dream is twice Biscoe and that Biscoe lies between the other two. Chapter [3.5](05-feature-engineering.md) shows the encodings that avoid this.
- **Missing values have a pattern.** Of the 11 penguins with a missing value, 2 are missing every measurement and 9 are missing only the sex. Why a value is missing matters more than how many are missing, and chapter [3.3](03-cleaning-data.md) is about exactly that.

## [L2] Data that is not a table

Images, sound, free text, time series and networks do not arrive with columns that each mean one thing, which is why they are often called unstructured data. To a computer they are not unstructured at all: each is stored as numbers. What is missing is the decision about which numbers a model should look at, and that decision is part of the modelling. This layer turns one example of each kind into an array and looks at what the array keeps and what it throws away.

| Kind | Becomes | Shape in this layer | What the shape keeps or loses |
| --- | --- | --- | --- |
| Image | A grid of brightness values, one per pixel (and per colour channel) | 8 × 8 per digit | Keeps which pixels are neighbours, if the model uses the grid |
| Sound | Air pressure measured at a fixed rate | 8,000 samples per second | Keeps time order; the pitch is hidden until you transform it |
| Text | Nothing, until you choose: here, a count of each word | One count per word in the vocabulary | Loses word order |
| Time series | Values in time order at fixed steps | 144 months | Order is part of the data; shuffling destroys it |
| Graph | Nodes and the edges between them | 34 × 34 matrix, or 78 pairs | Keeps who is connected to whom |

```python
"""Chapter 3.1, layer 2: images, sound, text, time series and graphs, each turned into an array of numbers."""

import wave
from collections import Counter
from pathlib import Path

import networkx as nx
import numpy as np
import polars as pl
from sklearn.datasets import load_digits  # type: ignore[import-untyped]

# 1. An image is a grid of numbers: one per pixel, here 8 by 8 grey levels from 0 to 16
digits = load_digits()
images, labels = digits.images, digits.target
print(
    f"1. digits: array {images.shape}, {images.dtype}, values {images.min():.0f} to {images.max():.0f}"
)
print(
    f"   the first image is labelled {labels[0]}; its pixels (. is 0, + is 1 to 8, # is 9 or more):"
)
for row in images[0]:
    print("      " + "".join("#" if v >= 9 else "+" if v >= 1 else "." for v in row))
print(
    f"   as one row of features for a model: {images[0].reshape(-1).shape[0]} numbers"
)

# 2. Sound is a sequence of pressure samples; here one second of a 440 Hz tone at 8000 samples a second
RATE, FREQ, SECONDS = 8000, 440.0, 1.0
t = np.arange(int(RATE * SECONDS)) / RATE
samples = (0.5 * np.sin(2 * np.pi * FREQ * t) * 32767).astype(np.int16)
path = Path("data/tone.wav")
with wave.open(str(path), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)  # bytes per sample: 16-bit
    w.setframerate(RATE)
    w.writeframes(samples.tobytes())
with wave.open(str(path), "rb") as r:
    back = np.frombuffer(r.readframes(r.getnframes()), dtype=np.int16)
    rate = r.getframerate()
spectrum = np.abs(np.fft.rfft(back))
freqs = np.fft.rfftfreq(back.size, d=1 / rate)
print(
    f"2. tone.wav: {path.stat().st_size:,} bytes = 44-byte header + {back.size:,} samples x 2 bytes"
)
print(f"   array {back.shape}, {back.dtype}, first five samples {back[:5].tolist()}")
print(f"   strongest frequency in the spectrum: {freqs[spectrum.argmax()]:.0f} Hz")

# 3. Text becomes numbers only through a choice; the simplest is counting words (a bag of words)
docs = ["the dog bit the man", "the man bit the dog", "the man fed the dog twice"]
vocab = sorted({word for doc in docs for word in doc.split()})
counts = np.array([[Counter(doc.split())[word] for word in vocab] for doc in docs])
print(f"3. vocabulary {vocab}")
for doc, row in zip(docs, counts, strict=True):
    print(f"   {doc!r:<29} -> {row.tolist()}")
print(
    f"   first two sentences give the same vector: {bool((counts[0] == counts[1]).all())}"
)


# 4. A time series is a sequence where order is part of the data
def autocorr(x: np.ndarray, lag: int) -> float:
    """Correlation of a series with itself shifted by `lag` steps."""
    return float(np.corrcoef(x[:-lag], x[lag:])[0, 1])


flights = pl.read_csv("data/flights.csv")
passengers = flights["passengers"].to_numpy().astype(float)
# Month-to-month growth: the log makes it a percentage-like change and removes the upward trend
change = np.diff(np.log(passengers))
# Rows are the years 1949 to 1960, columns the months January to December
grid = passengers.reshape(12, 12)
busiest = Counter(flights["month"].to_numpy()[:12][grid.argmax(axis=1)])
print(
    f"4. flights: {passengers.size} months, {passengers[0]:.0f} to {passengers[-1]:.0f} thousand passengers"
)
print(f"   busiest month of each of the 12 years: {dict(busiest)}")
print(
    f"   autocorrelation of monthly growth: lag 1 {autocorr(change, 1):+.2f}, lag 6 {autocorr(change, 6):+.2f}, lag 12 {autocorr(change, 12):+.2f}"
)
rides = pl.read_parquet("data/rides.parquet", columns=["start"])
per_hour = (
    rides.group_by(pl.col("start").dt.truncate("1h"))
    .len()
    .sort("start")["len"]
    .to_numpy()
    .astype(float)
)
print(
    f"   rides per hour: {per_hour.size:,} hours, mean {per_hour.mean():.1f}, sd {per_hour.std():.1f}"
)
print(
    f"   autocorrelation of rides per hour: lag 1 {autocorr(per_hour, 1):+.2f}, lag 24 {autocorr(per_hour, 24):+.2f}, lag 168 {autocorr(per_hour, 168):+.2f}"
)

# 5. A graph is nodes and the edges between them; as numbers, an adjacency matrix or a list of edges
g = nx.karate_club_graph()
n = g.number_of_nodes()
adj = np.zeros((n, n), dtype=np.int8)
for u, v in g.edges:  # each friendship sets two cells, one for each direction
    adj[u, v] = adj[v, u] = 1
degree = adj.sum(axis=1)
print(
    f"5. karate club: {g.number_of_nodes()} members, {g.number_of_edges()} friendships"
)
print(
    f"   adjacency matrix {adj.shape}, symmetric: {bool((adj == adj.T).all())}, cells that are 1: {adj.mean():.1%}"
)
top = np.argsort(-degree)[:2]
print(
    f"   most connected members: {top.tolist()} with {degree[top].tolist()} friends; median {np.median(degree):.0f}"
)
print(
    f"   stored as a matrix: {adj.size:,} cells; as an edge list: {2 * g.number_of_edges()} numbers"
)
```

Output (`python3 ch3_1_arrays.py`):

```text
1. digits: array (1797, 8, 8), float64, values 0 to 16
   the first image is labelled 0; its pixels (. is 0, + is 1 to 8, # is 9 or more):
      ..+##+..
      ..####+.
      .+#+.#+.
      .+#..++.
      .++..#+.
      .+#.+#+.
      .+#+##..
      ..+##...
   as one row of features for a model: 64 numbers
2. tone.wav: 16,044 bytes = 44-byte header + 8,000 samples x 2 bytes
   array (8000,), int16, first five samples [0, 5549, 10443, 14101, 16093]
   strongest frequency in the spectrum: 440 Hz
3. vocabulary ['bit', 'dog', 'fed', 'man', 'the', 'twice']
   'the dog bit the man'         -> [1, 1, 0, 1, 2, 0]
   'the man bit the dog'         -> [1, 1, 0, 1, 2, 0]
   'the man fed the dog twice'   -> [0, 1, 1, 1, 2, 1]
   first two sentences give the same vector: True
4. flights: 144 months, 112 to 432 thousand passengers
   busiest month of each of the 12 years: {'July': 7, 'August': 5}
   autocorrelation of monthly growth: lag 1 +0.20, lag 6 +0.03, lag 12 +0.91
   rides per hour: 2,160 hours, mean 463.0, sd 21.6
   autocorrelation of rides per hour: lag 1 +0.02, lag 24 +0.04, lag 168 +0.02
5. karate club: 34 members, 78 friendships
   adjacency matrix (34, 34), symmetric: True, cells that are 1: 13.5%
   most connected members: [33, 0] with [17, 16] friends; median 3
   stored as a matrix: 1,156 cells; as an edge list: 156 numbers
```

**Reading it.**

- **An image is an array of 64 numbers per digit.** The 1,797 images are stored as a three-dimensional array, 1,797 × 8 × 8, of grey levels from 0 to 16 (scikit-learn keeps them as decimal numbers although every value is a whole number). The text picture of the first image is recognisably a 0. To give it to a model that expects one row per example, the grid is flattened into 64 numbers. Flattening throws away which pixels were neighbours, and a model then has to learn that pixel 9 sits under pixel 1; the convolutional networks of later parts keep the grid instead.
- **Sound is a long list of small integers.** The file is 16,044 bytes: a 44-byte header that says how to read the rest, then 8,000 samples of 2 bytes each. A 16-bit sample lies between −32,768 and 32,767, and the tone was written at half of full volume, so the samples swing between about −16,383 and 16,383. Nothing in the samples says “440 Hz” directly; the Fourier transform, the standard tool of signal processing, turns the 8,000 samples into the strength of each frequency, and its peak is at 440 Hz. Whether a model sees raw samples or a spectrum is a choice of representation, and it decides what is easy to learn.
- **Counting words throws away their order.** “The dog bit the man” and “the man bit the dog” get the same vector, although they describe different events. This representation, the bag of words, is still useful for questions where order matters little, such as which topic a document is about. A real vocabulary has tens of thousands of words and each document uses a few hundred of them, so almost every count is 0; such data is called sparse, and it is stored by listing only the non-zero entries.
- **In a time series the order is the data.** The passenger numbers grow from 112 to 432 thousand, and the busiest month of each year was July (7 years) or August (5 years). Autocorrelation measures how much a series resembles itself shifted by a number of steps. The program measures it on the month-to-month growth rather than on the raw numbers, because a series that rises steadily resembles itself at every shift and hides everything else. The growth at lag 12 has an autocorrelation of +0.91: each month grows much as the same month did a year before. That is the yearly pattern, and a model that shuffled the months would never see it.
- **The generated rides have no rhythm, and the numbers show it.** The 2,160 hours average 463 rides with a standard deviation of 21.6, which is almost exactly √463 ≈ 21.5, the spread expected when events arrive purely at random. The autocorrelations at one hour, one day (24) and one week (168) are all near zero, because the generator draws start times evenly over the 90 days. Real taxi data has strong daily and weekly patterns. This is a limit of generated data worth remembering: it contains only the patterns someone put in it. The passenger series is used for time-based splits in chapter [3.6](06-splitting-and-validation.md) for exactly this reason.
- **A graph becomes a matrix or a list.** The adjacency matrix has a 1 where two members are friends; it is symmetric because friendship goes both ways, and only 13.5% of its cells are 1. Members 33 and 0, with 17 and 16 friends, are the two figures around whom the club split in Zachary's study (the NetworkX data labels them “Officer” and “Mr. Hi”); the median member has 3 friends. The matrix needs 1,156 cells, the list of edges 156 numbers. For a social network with millions of members only the list, or a sparse matrix, fits in memory.

![Airline passengers rose almost fourfold from 1949 to 1960, with a peak every summer. flights.csv from seaborn-data (Box and Jenkins, Series G) · 144 months, January 1949 to December 1960](images/01-1-airline-passengers-rose-almost-fourfold-from.png)

*flights.csv from seaborn-data (Box and Jenkins, Series G) · 144 months, January 1949 to December 1960*

The chart shows something the autocorrelation only implies: the summer peaks grow with the level of the series. In 1949 the busiest month was 44 thousand passengers above the quietest; in 1960 the gap was 232 thousand. A pattern whose size grows in proportion to the level is called multiplicative, and it is why the program took logarithms before measuring growth: on a log scale the yearly swings are about the same size every year.

## [L2] What data costs in bytes

Every value takes space twice: once in the file on disk and once in memory while a program works on it, and the two can differ by a large factor. The storage type of each column decides most of the memory cost. Polars reads whole numbers as `Int64` and decimals as `Float64` unless told otherwise, which is safe and often four to eight times larger than needed. Choosing smaller types is one of the cheapest ways to make a dataset fit on a machine, and one of the easiest ways to damage it without noticing. The program below measures both sides on the rides.

```python
"""Chapter 3.1, layer 2: what data costs in bytes, and how the storage type changes the cost."""

import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import polars as pl

MB = 1_000_000


def timed(f: Callable[[], object], runs: int = 4) -> tuple[float, float]:
    """Fastest and slowest wall time of `runs` calls, in seconds."""
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        f()
        times.append(time.perf_counter() - t0)
    return min(times), max(times)


# 1. The same million rides on disk and in memory
csv, parquet = Path("data/rides.csv"), Path("data/rides.parquet")
rides = pl.read_csv(csv, try_parse_dates=True)
print("1. one million rides:")
print(
    f"   CSV file      {csv.stat().st_size / MB:6.1f} MB   text, one character per digit"
)
print(
    f"   Parquet file  {parquet.stat().st_size / MB:6.1f} MB   binary columns, compressed"
)
print(
    f"   in memory     {rides.estimated_size() / MB:6.1f} MB   Polars, as read from the CSV"
)
lo, hi = timed(lambda: pl.read_csv(csv, try_parse_dates=True))
print(f"   read CSV      {lo * 1000:4.0f} to {hi * 1000:4.0f} ms (4 runs)")
lo, hi = timed(lambda: pl.read_parquet(parquet))
print(f"   read Parquet  {lo * 1000:4.0f} to {hi * 1000:4.0f} ms (4 runs)")

# 2. Where the memory goes, column by column, and a smaller type for each column
smaller = rides.with_columns(
    pl.col("ride_id").cast(pl.UInt32),  # ids up to 4.29 billion
    pl.col("city").cast(pl.Enum(sorted(rides["city"].unique()))),  # five known values
    pl.col("distance_km", "duration_min", "fare_eur").cast(pl.Float32),
    pl.col("payment").cast(pl.Enum(["card", "cash"])),
    pl.col("rating").cast(pl.Int8),  # 1 to 5, or missing
)
print("2. bytes per column, as read and after choosing a smaller type:")
print(f"   {'column':<13} {'as read':<10} {'MB':>6}   {'smaller':<10} {'MB':>6}")
for col in rides.columns:
    a, b = rides[col], smaller[col]
    print(
        f"   {col:<13} {type(a.dtype).__name__:<10} {a.estimated_size() / MB:6.1f}   "
        f"{type(b.dtype).__name__:<10} {b.estimated_size() / MB:6.1f}"
    )
print(
    f"   {'total':<13} {'':<10} {rides.estimated_size() / MB:6.1f}   {'':<10} {smaller.estimated_size() / MB:6.1f}"
)

# 3. What each smaller type costs in accuracy, or does not
fare64 = rides["fare_eur"].to_numpy()
fare32 = smaller["fare_eur"].to_numpy()
print("3. what the smaller types lose:")
print(
    f"   largest fare change from float64 to float32: {np.abs(fare64 - fare32.astype(np.float64)).max():.2e} euros"
)
same = (rides["city"] == smaller["city"].cast(pl.String)).all()
print(f"   city as Enum gives back the same strings: {same}")
print(f"   rating as Int8 keeps the {smaller['rating'].null_count():,} missing values")

# 4. Where a smaller type does break things
seconds = rides["start"].dt.epoch("s").to_numpy()
as32 = seconds.astype(np.float32)
print("4. where it breaks:")
print(f"   start as whole seconds: {np.unique(seconds).size:,} distinct values")
print(
    f"   the same seconds as float32: {np.unique(as32).size:,} distinct values, steps of {np.spacing(as32[0]):.0f} s"
)
small = np.array([100, 120], dtype=np.int8)
print(
    f"   int8 [100, 120] + [100, 120] = {(small + small).tolist()}, because int8 stops at 127"
)
```

Output (`python3 ch3_1_memory.py`, the fourth of four runs):

```text
1. one million rides:
   CSV file        55.5 MB   text, one character per digit
   Parquet file    17.1 MB   binary columns, compressed
   in memory       58.3 MB   Polars, as read from the CSV
   read CSV       372 to  382 ms (4 runs)
   read Parquet    21 to   28 ms (4 runs)
2. bytes per column, as read and after choosing a smaller type:
   column        as read        MB   smaller        MB
   ride_id       Int64         8.0   UInt32        4.0
   city          String        6.2   Enum          1.0
   start         Datetime      8.0   Datetime      8.0
   distance_km   Float64       8.0   Float32       4.0
   duration_min  Float64       8.0   Float32       4.0
   fare_eur      Float64       8.0   Float32       4.0
   payment       String        4.0   Enum          1.0
   rating        Int64         8.1   Int8          1.1
   total                      58.3                27.1
3. what the smaller types lose:
   largest fare change from float64 to float32: 1.83e-06 euros
   city as Enum gives back the same strings: True
   rating as Int8 keeps the 150,208 missing values
4. where it breaks:
   start as whole seconds: 938,121 distinct values
   the same seconds as float32: 60,751 distinct values, steps of 128 s
   int8 [100, 120] + [100, 120] = [-56, -16], because int8 stops at 127
```

**Reading it.**

- **The Parquet file is a third of the CSV, and reads about 15 to 20 times faster.** A CSV stores every value as text: the fare 12.34 is five characters, and reading it back means turning characters into numbers and guessing each column's type, row by row. Parquet stores each column as binary values of a known type, compressed, so reading is mostly copying. Over four runs of the program, each reading four times, one CSV read took 372 to 494 ms and one Parquet read 19 to 28 ms. Chapter [3.2](02-getting-and-storing-data.md) looks at the formats in detail.
- **Each column costs its type's width times a million.** An `Int64` or `Float64` is 8 bytes, so each numeric column is 8.0 MB. Polars' estimate for a short text column is about one byte per character: the city names average 6.15 characters and take 6.2 MB, and `card` and `cash` take exactly 4.0 MB. The 0.1 MB extra on `rating` is the record of which values are missing: one bit per row, 125,000 bytes for a million rows.
- **Choosing types halves the memory, from 58.3 MB to 27.1 MB.** The ids fit in 4 bytes because there are fewer than 4.29 billion of them. A column with a few known values becomes an `Enum`: each value is stored as a 1-byte code plus one shared list of names, so `city` drops from 6.2 MB to 1.0 MB. An `Enum` also checks the data: casting a value that is not in its list, such as a payment method `crypto`, fails with an error instead of passing silently. `rating` fits in `Int8`, one byte, and keeps its missing values. `start` stays 8 bytes here; exercise L2.6 shows how to store it in 4.
- **`Float32` keeps about seven significant digits, which is plenty for fares.** The largest change in any fare is 0.0000018 euros, far below a cent.
- **The same type breaks a large number.** Start times as seconds since 1970 are about 1.77 billion. A `Float32` can only represent numbers of that size in steps of 128 seconds, so 938,121 different start times collapse into 60,751. Nothing warns you: the values are simply rounded. Before narrowing a numeric column, check its largest value against what the narrower type can hold exactly.
- **Small integer types overflow silently.** An `int8` holds −128 to 127, so 100 + 100 in NumPy gives −56: the result wraps around, with no warning. NumPy checks for overflow only in arithmetic on single numbers, never on arrays, not even inside `np.errstate(over="raise")`. Polars wraps the same way when it adds two `Int8` columns, although its `sum()` widens the result to `Int64` and gets 220. Narrow types are for storing values, not for arithmetic on them; convert back to a wide type before computing sums and products.

## [L2] Text is harder than it looks

Text seems the simplest kind of data, and it causes a remarkable share of data bugs: names that do not match, duplicates that are not caught, counts that are off by one in some languages and not others. The cause is that the thing a reader calls a character and the thing a computer stores are different.

Unicode gives every character of every writing system a number, its code point, written U+ followed by hexadecimal digits: `e` is U+0065 and `é` is U+00E9. A file does not store code points directly; it stores bytes, and an encoding says how code points become bytes. The encoding used almost everywhere is UTF-8, which spends 1 byte on each of the 128 ASCII characters (unaccented English letters, digits, common punctuation) and 2 to 4 bytes on everything else. Python's `len()` counts code points; the size on disk counts bytes; a reader counts neither.

```python
"""Chapter 3.1, layer 2: text is a sequence of code points stored as bytes, and the two do not line up."""

import unicodedata

# 1. Characters, code points and bytes
SAMPLES = [
    ("cafe", "cafe"),
    ("café", "café"),
    ("euro sign", "€"),
    ("thumbs up", "👍"),
    # man, zero-width joiner, woman, joiner, girl: shown as one picture
    ("family", "👨\N{ZERO WIDTH JOINER}👩\N{ZERO WIDTH JOINER}👧"),
]
print(f"1. {'text':<10} {'code points':>11} {'UTF-8 bytes':>11}   code points")
for label, text in SAMPLES:
    points = " ".join(f"U+{ord(c):04X}" for c in text)
    print(f"   {label:<10} {len(text):>11} {len(text.encode()):>11}   {points}")
print(f"   the bytes of 'café': {list('café'.encode())}")

# 2. The same word written two ways
nfc = unicodedata.normalize("NFC", "café")  # é as one code point
nfd = unicodedata.normalize("NFD", "café")  # e followed by a combining accent
print(
    f"2. composed {len(nfc)} code points, decomposed {len(nfd)}; they print alike: {nfc} {nfd}"
)
print(
    f"   equal as Python strings: {nfc == nfd}; equal after NFC on both: {unicodedata.normalize('NFC', nfd) == nfc}"
)

# 3. Changing case is a language question, not a character question
print(
    f"3. 'İstanbul'.lower() has {len('İstanbul'.lower())} code points, not 8: {[f'U+{ord(c):04X}' for c in 'İstanbul'.lower()[:2]]}"
)
print(
    f"   'I'.lower() = {'I'.lower()!r}; in Turkish the lower case of I is 'ı' (U+0131)"
)
print(
    f"   'Straße'.upper() = {'Straße'.upper()!r}; 'Straße'.casefold() = {'Straße'.casefold()!r}"
)

# 4. Text that looks the same and is not
plain, nbsp = "10 km", "10\N{NO-BREAK SPACE}km"  # the second is U+00A0
print(f"4. {plain!r} == {nbsp!r}: {plain == nbsp}")
print(
    f"   bytes written as UTF-8 and read as Latin-1: {'café'.encode().decode('latin-1')!r}"
)
print(f"   sorted by code point: {sorted(['zebra', 'apple', 'Apple', 'éclair'])}")
```

Output (`python3 ch3_1_text.py`):

```text
1. text       code points UTF-8 bytes   code points
   cafe                 4           4   U+0063 U+0061 U+0066 U+0065
   café                 4           5   U+0063 U+0061 U+0066 U+00E9
   euro sign            1           3   U+20AC
   thumbs up            1           4   U+1F44D
   family               5          18   U+1F468 U+200D U+1F469 U+200D U+1F467
   the bytes of 'café': [99, 97, 102, 195, 169]
2. composed 4 code points, decomposed 5; they print alike: café café
   equal as Python strings: False; equal after NFC on both: True
3. 'İstanbul'.lower() has 9 code points, not 8: ['U+0069', 'U+0307']
   'I'.lower() = 'i'; in Turkish the lower case of I is 'ı' (U+0131)
   'Straße'.upper() = 'STRASSE'; 'Straße'.casefold() = 'strasse'
4. '10 km' == '10\xa0km': False
   bytes written as UTF-8 and read as Latin-1: 'cafÃ©'
   sorted by code point: ['Apple', 'apple', 'zebra', 'éclair']
```

**Reading it.**

- **Code points, bytes and visible characters are three different counts.** “cafe” is 4 of everything. “Café” is 4 code points but 5 bytes, because UTF-8 stores é as the two bytes 195 and 169. The euro sign takes 3 bytes and the thumbs-up 4. The family is one picture on screen, but it is 5 code points (three people joined by two invisible zero-width joiners) and 18 bytes. A database column limited to 10 characters, a tweet limit, or a truncation to the first 100 characters gives different answers depending on which count it uses, and cutting text in the middle of a character or a joined sequence produces garbage.
- **The same word can be stored two ways.** é can be one code point (U+00E9, the composed form, called NFC) or an `e` followed by a combining accent (U+0301, the decomposed form, NFD). They print identically and compare unequal. Text typed on different systems or copied from different sources mixes the two, which is how “Renée” ends up as two different customers. The fix is to normalize: convert all text to one form, usually NFC, before comparing, joining or deduplicating.
- **Changing case depends on the language.** Python's `lower()` follows Unicode's default rules, which belong to no language. The Turkish capital İ (I with a dot) becomes `i` plus a combining dot above, so “İstanbul” lowercased has 9 code points, and a plain capital I always becomes `i`, although in Turkish its lower case is the dotless ı. Code that lowercases names to match them is wrong for Turkish names unless it uses a library with language-specific rules, such as ICU. For comparing without regard to case, `casefold()` is more thorough than `lower()`: it maps the German ß to `ss`, so “Straße” and “STRASSE” match.
- **Invisible differences break equality.** A no-break space (U+00A0) looks exactly like a space and is common in text copied from web pages and spreadsheets, so “10 km” from one source does not equal “10 km” from another. Python's `repr` shows it as `\xa0`, which is one reason to print suspicious strings with `!r`.
- **Bytes read with the wrong encoding become mojibake.** The two UTF-8 bytes of é, read as Latin-1, an older encoding with one byte per character, become the two characters Ã©. When you see Ã followed by another character in a dataset, a UTF-8 file was read as Latin-1 (or Windows-1252) somewhere along the way. Always state the encoding when reading text files.
- **Sorting by code point is not alphabetical order.** All capital letters come before all lower-case ones, and accented letters come after z, so “éclair” sorts after “zebra”. Alphabetical order depends on the language, and getting it right needs a collation library, again such as ICU.

## [L2] The same bytes in Rust

Rust makes the difference between bytes and characters impossible to ignore. A Rust `str` is always valid UTF-8; `len()` returns its length in bytes, `chars()` walks its code points, and slicing takes byte positions. The first program counts the three lengths, adding the one Python's standard library does not give: graphemes, the units a reader sees as single characters, from the unicode-segmentation crate.

```rust
//! Chapter 3.1: what "length" means for a string, in bytes, code points and visible characters.

use unicode_normalization::UnicodeNormalization;
use unicode_segmentation::UnicodeSegmentation;

fn main() {
    let samples = [
        ("cafe", "cafe"),
        ("café", "café"),
        ("euro sign", "€"),
        ("thumbs up", "👍"),
        ("family", "👨\u{200d}👩\u{200d}👧"),
    ];
    println!(
        "1. {:<10} {:>6} {:>12} {:>10}",
        "text", "bytes", "code points", "graphemes"
    );
    for (label, s) in samples {
        // len() counts bytes; chars() walks code points; graphemes() groups what a reader sees as one character
        println!(
            "   {:<10} {:>6} {:>12} {:>10}",
            label,
            s.len(),
            s.chars().count(),
            s.graphemes(true).count()
        );
    }

    let nfc: String = "café".nfc().collect();
    let nfd: String = "café".nfd().collect();
    println!(
        "2. NFC {} bytes, NFD {} bytes; equal: {}; equal after NFC: {}",
        nfc.len(),
        nfd.len(),
        nfc == nfd,
        nfd.nfc().collect::<String>() == nfc
    );
    let lower = "İstanbul".to_lowercase();
    println!(
        "3. \"İstanbul\".to_lowercase() has {} code points; the first two are {:?}",
        lower.chars().count(),
        lower
            .chars()
            .take(2)
            .map(|c| format!("U+{:04X}", c as u32))
            .collect::<Vec<_>>()
    );
    // Slicing a str takes byte positions; a position inside a character is an error, not a wrong answer
    let word = "café";
    println!(
        "4. \"café\".get(0..4) = {:?}, .get(0..5) = {:?}",
        word.get(0..4),
        word.get(0..5)
    );
}
```

Output (`cargo run --release --bin text` in `rust/ch3_1`):

```text
1. text        bytes  code points  graphemes
   cafe            4            4          4
   café            5            4          4
   euro sign       3            1          1
   thumbs up       4            1          1
   family         18            5          1
2. NFC 5 bytes, NFD 6 bytes; equal: false; equal after NFC: true
3. "İstanbul".to_lowercase() has 9 code points; the first two are ["U+0069", "U+0307"]
4. "café".get(0..4) = None, .get(0..5) = Some("café")
```

The second program reads the WAV file written in the previous layer without any audio library. The parsing lives in a small library, `src/lib.rs`, so that it can be tested on files built in memory; the program in `src/bin/wav.rs` only prints.

```rust
//! Chapter 3.1: a small WAV reader, kept in a library so that it can be tested.

/// The parts of a WAV file this chapter uses.
#[derive(Debug, PartialEq)]
pub struct Wav {
    pub format: u16,
    pub channels: u16,
    pub rate: u32,
    pub bits: u16,
    pub samples: Vec<i16>,
}

fn u16_at(b: &[u8], i: usize) -> u16 {
    u16::from_le_bytes([b[i], b[i + 1]])
}

fn u32_at(b: &[u8], i: usize) -> u32 {
    u32::from_le_bytes([b[i], b[i + 1], b[i + 2], b[i + 3]])
}

/// Parse a 16-bit mono PCM WAV file. A WAV file is a list of chunks: four letters, a length, then the content.
pub fn parse_wav(bytes: &[u8]) -> Result<Wav, String> {
    if bytes.len() < 12 || &bytes[0..4] != b"RIFF" || &bytes[8..12] != b"WAVE" {
        return Err("not a RIFF/WAVE file".into());
    }
    let (mut i, mut fmt, mut data) = (12, None, None);
    while i + 8 <= bytes.len() {
        let (id, len) = (&bytes[i..i + 4], u32_at(bytes, i + 4) as usize);
        let body = &bytes[i + 8..(i + 8 + len).min(bytes.len())];
        match id {
            b"fmt " => fmt = Some(body),
            b"data" => data = Some(body),
            _ => {}
        }
        i += 8 + len + len % 2; // chunks are padded to an even length
    }
    let fmt = fmt.filter(|f| f.len() >= 16).ok_or("no fmt chunk")?;
    let data = data.ok_or("no data chunk")?;
    let wav = Wav {
        format: u16_at(fmt, 0),
        channels: u16_at(fmt, 2),
        rate: u32_at(fmt, 4),
        bits: u16_at(fmt, 14),
        samples: data
            .as_chunks::<2>()
            .0
            .iter()
            .map(|&c| i16::from_le_bytes(c))
            .collect(),
    };
    if wav.format != 1 || wav.channels != 1 || wav.bits != 16 {
        return Err("this reader handles 16-bit mono PCM only".into());
    }
    Ok(wav)
}

/// Number of times consecutive samples change sign. A sine wave changes sign twice per cycle.
pub fn sign_changes(samples: &[i16]) -> usize {
    samples
        .windows(2)
        .filter(|w| (w[0] < 0) != (w[1] < 0))
        .count()
}

/// Root mean square: the typical size of a sample, ignoring its sign.
pub fn rms(samples: &[i16]) -> f64 {
    (samples.iter().map(|&s| f64::from(s).powi(2)).sum::<f64>() / samples.len() as f64).sqrt()
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Build a minimal WAV file in memory: RIFF header, fmt chunk, data chunk.
    fn wav_bytes(samples: &[i16], bits: u16) -> Vec<u8> {
        let data: Vec<u8> = samples.iter().flat_map(|s| s.to_le_bytes()).collect();
        let mut b = Vec::new();
        b.extend_from_slice(b"RIFF");
        b.extend_from_slice(&(36 + data.len() as u32).to_le_bytes());
        b.extend_from_slice(b"WAVEfmt ");
        b.extend_from_slice(&16u32.to_le_bytes());
        for v in [1u16, 1] {
            b.extend_from_slice(&v.to_le_bytes()); // PCM, mono
        }
        b.extend_from_slice(&8000u32.to_le_bytes());
        b.extend_from_slice(&16000u32.to_le_bytes()); // bytes per second
        b.extend_from_slice(&2u16.to_le_bytes()); // bytes per frame
        b.extend_from_slice(&bits.to_le_bytes());
        b.extend_from_slice(b"data");
        b.extend_from_slice(&(data.len() as u32).to_le_bytes());
        b.extend_from_slice(&data);
        b
    }

    #[test]
    fn reads_back_what_was_written() {
        let wav = parse_wav(&wav_bytes(&[0, 1000, -1000, 32767], 16)).unwrap();
        assert_eq!((wav.rate, wav.samples), (8000, vec![0, 1000, -1000, 32767]));
    }

    #[test]
    fn refuses_what_it_cannot_read() {
        assert!(parse_wav(b"not a wav file at all").is_err());
        assert!(parse_wav(&wav_bytes(&[0, 1], 8)).is_err());
    }

    #[test]
    fn counts_sign_changes_and_rms() {
        assert_eq!(sign_changes(&[1, -1, 1, -1]), 3);
        assert_eq!(sign_changes(&[0, 5, 9]), 0);
        assert!((rms(&[3, -4, 3, -4]) - 3.535_533_9).abs() < 1e-6);
    }
}
```

```rust
//! Chapter 3.1: read a WAV file byte by byte, then describe the sound from its samples.

use ch3_1::{parse_wav, rms, sign_changes};
use std::{env, error::Error, fs};

fn main() -> Result<(), Box<dyn Error>> {
    let path = env::args()
        .nth(1)
        .unwrap_or_else(|| "../../python/data/tone.wav".into());
    let bytes = fs::read(&path)?;
    let wav = parse_wav(&bytes)?;
    println!("1. {path}: {} bytes", bytes.len());
    println!(
        "   format {} (1 = PCM), {} channel, {} samples/s, {} bits a sample",
        wav.format, wav.channels, wav.rate, wav.bits
    );
    let seconds = wav.samples.len() as f64 / f64::from(wav.rate);
    let peak = wav
        .samples
        .iter()
        .map(|s| s.unsigned_abs())
        .max()
        .unwrap_or(0);
    let crossings = sign_changes(&wav.samples);
    println!(
        "2. {} samples = {seconds} s; peak {peak}, RMS {:.0}",
        wav.samples.len(),
        rms(&wav.samples)
    );
    println!(
        "   {crossings} sign changes, so about {:.0} cycles a second",
        crossings as f64 / 2.0 / seconds
    );
    Ok(())
}
```

Output (`cargo run --release --bin wav`, then `cargo test --release`):

```text
1. ../../python/data/tone.wav: 16044 bytes
   format 1 (1 = PCM), 1 channel, 8000 samples/s, 16 bits a sample
2. 8000 samples = 1 s; peak 16383, RMS 11584
   879 sign changes, so about 440 cycles a second

test tests::counts_sign_changes_and_rms ... ok
test tests::reads_back_what_was_written ... ok
test tests::refuses_what_it_cannot_read ... ok
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

**Reading it.**

- **Graphemes are the count a reader expects.** The family is 18 bytes, 5 code points and 1 grapheme. When a product limits names or messages to a number of characters, graphemes are usually what the limit should count, and only a library that implements Unicode's segmentation rules can count them.
- **Rust refuses to cut a character in half.** `"café".get(0..4)` asks for the first four bytes, which would end in the middle of é, so it returns `None`; `get(0..5)` returns the whole word. Indexing with `&word[0..4]` instead of `get` would stop the program with an error. Python indexes by code point and has no such check: the first four code points of the decomposed “café” are “cafe”, returned without complaint and without its accent.
- **Normalization and case behave as in Python.** NFC “café” is 5 bytes and NFD 6, and they compare equal only after both are normalized. Rust's `to_lowercase()` follows the same Unicode default rules as Python's `lower()`, with the same 9 code points for “İstanbul”.
- **A file format is a contract about bytes.** The WAV reader checks the letters RIFF and WAVE, then walks the chunks: four letters naming the chunk, four bytes giving its length, then its content. The ` fmt  ` chunk says the samples are PCM (plain numbers), one channel, 8,000 a second and 16 bits each, which is everything needed to read the `data` chunk as little-endian 16-bit integers. Every audio library does this for you, but when a file will not load, knowing that it is a header plus numbers is what lets you find out why.
- **Simple statistics describe the sound.** The peak is 16,383, half of the largest 16-bit value, as written. The RMS is 11,584, which is the peak divided by √2, as it should be for a sine wave. 879 sign changes in one second means about 440 cycles: the pitch recovered without a Fourier transform, which works for a single clean tone and fails for real sound with many frequencies at once.
- **The tests build their own files.** `wav_bytes` writes a valid header around four samples, so the tests check reading without needing any file on disk, and they check that a non-WAV file and an 8-bit file are refused rather than misread.

## Summary

- A model only ever sees numbers, and someone chose how each thing became numbers. That choice is part of the model.
- Every column has a stored type, which the file records, and a kind, which a person decides: identifier, nominal, ordinal, interval or ratio. The kind decides which calculations mean something. The mean of an identifier is meaningless, the median of a rating is safe, and only ratio data supports “twice as much”.
- Categories stored as integer codes look like numbers to a model. Missing values come with a pattern, and the pattern matters more than the count.
- Images become grids of pixel values, sound becomes samples at a fixed rate, time series keep their order, and graphs become an adjacency matrix or a list of edges. Text becomes numbers only through a choice, and the simplest choice, counting words, throws away their order.
- Generated data contains only the patterns someone put into it: the rides have no daily or weekly rhythm, while the real passenger series has a strong yearly one.
- Parquet stores the rides in a third of the space of the CSV and reads about 15 to 20 times faster. Choosing column types halves the memory, but a narrower type can silently round large numbers (`Float32` start times in steps of 128 seconds) or wrap around (`int8` 100 + 100 = −56).
- Text has three lengths: bytes, code points and graphemes. Normalize to NFC before comparing, use `casefold()` for case-insensitive matching, remember that case rules depend on the language, and always state the encoding when reading a file.

## Cheat sheet

| Task | Python | Rust |
| --- | --- | --- |
| Distinct and missing values per column | `df[col].n_unique()`, `df.null_count()` |  |
| Memory used by a table | `df.estimated_size()` |  |
| Column with a fixed set of values | `pl.col(c).cast(pl.Enum(["card", "cash"]))` |  |
| Narrower numeric types | `.cast(pl.UInt32)`, `.cast(pl.Int8)`, `.cast(pl.Float32)` |  |
| Gap between neighbouring float32 values at x | `np.spacing(np.float32(x))` |  |
| Images to one row each | `images.reshape(len(images), -1)` |  |
| Read a 16-bit WAV file | `wave.open(path, "rb")`, `np.frombuffer(r.readframes(n), np.int16)` | `parse_wav(&fs::read(path)?)` (this chapter) |
| Strongest frequency | `np.fft.rfftfreq(n, 1 / rate)[np.abs(np.fft.rfft(x)).argmax()]` |  |
| Autocorrelation at lag k | `np.corrcoef(x[:-k], x[k:])[0, 1]` |  |
| Bag of words | `Counter(doc.split())` |  |
| Lengths of a string | `len(s)`, `len(s.encode())` | `s.chars().count()`, `s.len()`, `s.graphemes(true).count()` |
| Normalize text | `unicodedata.normalize("NFC", s)` | `s.nfc().collect::<String>()` |
| Compare ignoring case | `a.casefold() == b.casefold()` |  |
| Read a text file | `open(path, encoding="utf-8")` | `fs::read_to_string(path)?` (refuses invalid UTF-8) |

## Exercises

**L1.1.** The passenger file has three columns: `year`, `month` and `passengers`. Give the kind of each. What goes wrong if you sort the rows by `month` as it is stored?

**L1.2.** Which of these make sense? (a) The mean of the island codes 0, 1 and 2. (b) The median rating. (c) “Gentoo penguins are on average 1.37 times as heavy as Adelie penguins.” (d) The mean start time of the rides.

**L1.3.** Count the missing values in each column of the penguins, and the rows with no missing value at all.

**L2.4.** Compute the mean image of each digit class, 0 to 9. Which two classes have the most similar mean images (smallest Euclidean distance between the 8 × 8 grids), and which two the least similar?

**L2.5.** Synthesize half a second at 8,000 samples per second of a 440 Hz tone at amplitude 0.4 plus a 660 Hz tone at amplitude 0.2. Find the two strongest frequencies in the spectrum, and the ratio of their heights.

**L2.6.** The `start` column takes 8 bytes per ride. Store it in 4 bytes without losing any information, and prove that nothing was lost.

**L2.7.** Write `same_text(a, b)` that treats “Café”, a decomposed “café” and “CAFÉ” as equal, and “Straße” and “STRASSE” as equal, but “cafe” and “café” as different.

**Answer sketches.** The numbers come from `ch3_1_exercise_check.py`, whose output is saved as `ch3_1_exercise_check.out`.

- **L1.1.** `year` (12 distinct values) is interval: differences between years mean something, but year 0 is not “no time”. `month` (12 values, stored as text) is ordinal, and also cyclic: December is followed by January. `passengers` (118 distinct values) is ratio and discrete: a count, here in thousands. Sorted as text, the months come out April, August, December, and so on, alphabetically; store them as numbers 1 to 12 or as an `Enum` in calendar order.
- **L1.2.** (a) No: island is nominal and the codes are arbitrary. (b) Yes: the median needs only order. (c) Yes: body mass is ratio data, and the check program finds means of 5,076 g for Gentoo and 3,701 g for Adelie, a ratio of 1.37. (d) Yes, perhaps surprisingly: interval data allows means, and the mean start time is 2026-02-15 00:43, the middle of the 90 days, as expected for evenly spread starts. What interval data forbids is ratios of times.
- **L1.3.** Two missing values in each of the four measurements, 11 in `sex`, none in `species` or `island`; 333 of the 344 rows are complete.
- **L2.4.** The mean images of 1 and 8 are closest (distance 21.0), and those of 6 and 7 farthest apart (43.5). Both are mostly vertical strokes through the middle of the grid, which is also why these averages alone would make a poor classifier.
- **L2.5.** Half a second gives 4,000 samples and frequency bins 2 Hz apart, so both tones fall exactly on a bin: the two largest peaks are at 440 and 660 Hz, with heights in the ratio 2.00, the same as the amplitudes.
- **L2.6.** Store the number of seconds since 2026-01-01 00:00 as `UInt32`. The largest offset is 7,775,984 seconds, far below the limit of 4,294,967,295 (which would last 136 years). The column shrinks from 8.0 MB to 4.0 MB. Adding the offsets back to the origin restores every start time exactly; this works because no start time has a fraction of a second, which the check program also confirms (0 such rows).
- **L2.7.** Normalize both strings to NFC, then `casefold()` both: `unicodedata.normalize("NFC", a).casefold() == unicodedata.normalize("NFC", b).casefold()`. All four test pairs give the expected answer. Normalizing alone fails on case; `casefold()` alone fails on the decomposed form; and removing accents to make “cafe” equal “café” is a different decision, sometimes wanted in search, never in deduplicating names.

## Interview questions

**L1. What is the difference between nominal and ordinal data?** Both are categories. Ordinal categories have an order (ratings, sizes S, M, L) and nominal ones do not (cities, colours). With ordinal data you can sort and take a median; with nominal data you can only count and compare for equality. Neither tells you how far apart two values are.

**L1. Zip codes are stored as integers. What kind of data is this, and what can go wrong?** They are nominal: labels for areas, whatever their digits. Treated as numbers, they can be averaged or fed to a model that learns that 90210 is “more” than 10001, and storing them as integers drops leading zeros, so 02134 becomes 2134 and no longer matches. Store them as text or as a category.

**L1. Why can you average temperatures in °C but not say that 20 °C is twice as warm as 10 °C?** Celsius is an interval scale: equal steps, so differences and means mean something, but 0 °C is an arbitrary point, not “no heat”. In kelvin, a ratio scale, the two temperatures are 293.15 K and 283.15 K, a ratio of about 1.04.

**L2. How does an image become input to a model?** As an array of pixel values: height × width, times three for colour. For a classical model each image is flattened into one row, which loses which pixels are neighbours; convolutional networks keep the grid. Values are usually scaled to a small range, such as 0 to 1, first.

**L2. What does a bag-of-words representation lose?** Word order, and with it much of the meaning: “the dog bit the man” and “the man bit the dog” get the same vector. It also treats every word as unrelated to every other, so “good” and “great” are as different as “good” and “table”. It remains a strong baseline for topic classification.

**L2. You need to work with a 10 GB CSV on a machine with 16 GB of memory. What do you do?** Read only the columns needed; give each column the narrowest safe type (categories as `Enum` or `Categorical`, smaller integers and floats where the range allows); convert the file once to Parquet; and use a lazy, streaming query (Polars `scan_csv` or `scan_parquet`) so that filtering and aggregation happen before the data is loaded in full. Measure memory after each step rather than guessing.

**L2. When is it unsafe to convert a column from float64 to float32?** When its values need more than about seven significant digits. Large numbers are the usual trap: timestamps in seconds since 1970 become steps of 128 seconds, and integer ids above 16,777,216 (2^24) can no longer all be told apart. Long sums of float32 values also lose accuracy, so convert back before aggregating.

**L2. Two customer names look identical but do not match in a join. What could cause it?** Different Unicode forms (a composed é against e plus a combining accent), invisible characters such as no-break spaces or trailing spaces, case differences, or text decoded with the wrong encoding. Print both with `repr()` and compare their code points, then normalize to NFC, trim and casefold before joining.

**L2. Why does `len("👨‍👩‍👧")` return 5 in Python, and how would you count what a user sees?** Python counts code points, and the family emoji is three people joined by two zero-width joiners. What a user sees as one character is a grapheme cluster, defined in Unicode Standard Annex #29; counting graphemes needs a library that implements those rules, such as the unicode-segmentation crate in Rust.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1 | S. S. Stevens, “On the Theory of Scales of Measurement”, *Science* 103 (1946), 677–680 | The four levels of measurement in the four pages that introduced them |
| L1 | Joel Spolsky, “The Absolute Minimum Every Software Developer Absolutely, Positively Must Know About Unicode and Character Sets (No Excuses!)”, Joel on Software (2003) | A short, readable introduction to code points and encodings |
| L2 | Python documentation, “Unicode HOWTO” | Python's own guide to `str`, `bytes`, encodings and normalization |
| L2 | Unicode Standard Annex #15, “Unicode Normalization Forms” | The definitions of NFC, NFD and their compatibility variants |
| L2 | Unicode Standard Annex #29, “Unicode Text Segmentation” | The rules for graphemes, words and sentences that the unicode-segmentation crate implements |
| L2 | Polars user guide, “Data types and structures” | Every Polars type, including `Enum` and `Categorical` |
| L2 | Apache Parquet documentation (parquet.apache.org) | How the columnar format stores and compresses data; chapter [3.2](02-getting-and-storing-data.md) builds on it |
| L2 | Rob J. Hyndman and George Athanasopoulos, *Forecasting: Principles and Practice*, 3rd edition, chapter 2 (free at otexts.com/fpp3) | Time series plots and autocorrelation, on seasonal data like the passenger series |
| L2 | scikit-learn user guide, “Feature extraction”, section on text | Bag of words with `CountVectorizer`, and the sparse matrices that store it |

---

[Contents](../README.md) · [Part III](README.md) · [3.2 Getting and storing data →](02-getting-and-storing-data.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
