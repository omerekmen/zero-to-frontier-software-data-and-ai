# 3.2 Getting and storing data

[Contents](../README.md) · [Part III](README.md) · [← 3.1 What data is](01-what-data-is.md) · [3.3 Cleaning data →](03-cleaning-data.md) · [Code](code/)

Before data can be cleaned, explored or modelled, it has to be got: read from a file someone exported, queried from a database, or fetched from a service over the web. Each route has its own ways of going wrong quietly, so that the data arrives looking complete while being subtly different from what was sent. This chapter takes the three routes in turn. It starts with files, which are where most data arrives; then SQL, the language that most stored data is asked questions in, run here with DuckDB directly on the rides files; then web APIs. It ends with how data is laid out in storage, because the layout decides how much of it every later query has to read.

## Level map

| Layer | Level | Read it if |
| --- | --- | --- |
| Reading files correctly | L1 | You load CSV or JSON files and want them to arrive as they were sent |
| SQL: asking questions of tables | L1 | You have never written SQL, or only copied it |
| SQL: NULLs, joins and window functions | L2 | You write SQL and want the three things that most often make it silently wrong, and the tool that replaces most loops |
| Getting data from web APIs | L2 | You fetch data from services and need caching, paging and retries |
| How storage layout decides what a query reads | L3 | You decide how data is stored for a team: file layout, partitions, which database |
| Reading Parquet from Rust | L3 | You build tools that read data files directly |

An L1 reader can read the first two layers, the summary and the L1 exercises. The two L3 layers belong together.

## Prerequisites

Chapter [3.1](01-what-data-is.md), for column kinds and for why Parquet is smaller than CSV. From Part II: Polars (chapter [2.4](../part-02-programming-and-tools/04-tabular-data-tools.md)) and, for the API layer, Python functions and exceptions (chapters [2.1](../part-02-programming-and-tools/01-programming-from-zero.md) and [2.2](../part-02-programming-and-tools/02-python-for-ml.md)). The Rust layer assumes chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md) and uses the Arrow arrays met in chapter [2.10](../part-02-programming-and-tools/10-python-and-rust-together.md), through the arrow crate and its sister crate, parquet.

The programs were run with Python 3.15.2, Polars 2.2.0, DuckDB 2.0.1, PyArrow 26.0.1 and the standard library's `sqlite3`, and Rust 1.100.1 with the arrow and parquet crates 60.2.0, on a Linux machine with 2 cores. Python programs run from the `python` folder after `make_rides.py` has written the rides (Overview tab, Datasets). Timings are given as the fastest to the slowest of four runs of each program, each run timing every operation four times; they depend on the machine, so compare them with each other rather than with your own.

## [L1] Reading files correctly

Three file formats carry most of the data a data scientist receives:

- **CSV** (comma-separated values) is plain text, one row per line, with the values separated by a delimiter. Every program can write it, which is why it is everywhere. It records no types, no encoding and not even its delimiter, and each program that writes one makes its own choices.
- **JSON** is text too, but it can nest: a value can be a list, or a record with fields of its own. Web APIs speak JSON. A file with one JSON record per line is called JSON Lines (or NDJSON) and is common for logs and exports.
- **Parquet** is a binary format that stores data column by column, with the type of every column written into the file. Chapter [3.1](01-what-data-is.md) showed it is smaller and faster to read; this layer shows that it also keeps what the other two lose.

The program below writes a small CSV the way many European systems export one, then shows what goes wrong when it is read with the defaults and what it takes to read it correctly. It then reads nested JSON, and finally sends the same five rides through each format to see which types come back.

```python
"""Chapter 3.2, layer 1: reading files correctly: a messy CSV, nested JSON, and what each format keeps."""

import io
from pathlib import Path

import polars as pl

# 1. A CSV as many real systems export it: semicolons, decimal commas, Windows-1252 text, quotes inside fields
MESSY = (
    '"id";"city";"date";"fare";"note"\r\n'
    '1;"Málaga";"03/02/2026";"12,50";"ok"\r\n'
    '2;"Porto";"04/02/2026";"8,20";"said ""thanks"""\r\n'
    '3;"A Coruña";"05/02/2026";"NA";"line one\r\nline two"\r\n'
    '4;"Sevilla";"06/02/2026";"1.204,75";"price; with a semicolon"\r\n'
    '5;"Lisboa";"-";"9,90";""\r\n'
)
path = Path("data/messy.csv")
path.write_bytes(MESSY.encode("cp1252"))
raw = path.read_bytes()
print(
    f"1. messy.csv: {len(raw)} bytes; byte for 'á' is {raw[raw.index(b'M') + 1]} (UTF-8 would use 2 bytes)"
)
for label, kwargs in [
    ("defaults", {}),
    ("encoding='utf8-lossy'", {"encoding": "utf8-lossy"}),
]:
    try:
        pl.read_csv(path, **kwargs)  # type: ignore[arg-type]
    except pl.exceptions.ComputeError as e:
        print(f"   read_csv with {label}: {type(e).__name__}: {str(e).splitlines()[0]}")

# A CSV file does not record its encoding; this one was written as Windows-1252
text = raw.decode("cp1252")
good = pl.read_csv(
    io.StringIO(text),
    separator=";",
    null_values=["NA", "-", ""],
    # parse fares by hand: '1.204,75' has a thousands separator as well as a decimal comma
    schema_overrides={"fare": pl.String},
).with_columns(
    pl.col("date").str.to_date("%d/%m/%Y"),
    pl.col("fare")
    .str.replace_all(".", "", literal=True)
    .str.replace(",", ".")
    .cast(pl.Float64),
)
print(f"2. read correctly: {good.height} rows, schema {dict(good.schema)}")
with pl.Config(tbl_rows=10, fmt_str_lengths=30, tbl_hide_dataframe_shape=True):
    print(good)

# 3. JSON keeps nesting that a table has to flatten
records = [
    {"ride": 1, "driver": {"id": "d7", "years": 4}, "stops": ["Rossio", "Baixa"]},
    {"ride": 2, "driver": {"id": "d2", "years": 11}, "stops": ["Ribeira"]},
    {
        "ride": 3,
        "driver": {"id": "d7", "years": 4},
        "stops": ["Trindade", "Bolhão", "Campanhã", "Aliados"],
    },
]
nested = pl.DataFrame(records)
nested.write_ndjson("data/rides_sample.jsonl")
back = pl.read_ndjson("data/rides_sample.jsonl")
print(f"3. JSON Lines read back: {dict(back.schema)}")
flat = back.unnest("driver").explode("stops")
print(
    f"   unnest driver, explode stops: {back.height} rows -> {flat.height} rows, columns {flat.columns}"
)

# 4. What survives a round trip through each format
sample = (
    pl.read_parquet("data/rides.parquet", n_rows=5)
    .select("ride_id", "city", "start", "fare_eur", "rating")
    .with_columns(
        pl.col("city").cast(
            pl.Enum(["Lisbon", "Madrid", "Porto", "Seville", "Valencia"])
        ),
        pl.col("rating").cast(pl.Int8),
    )
)
sample.write_csv("data/sample.csv")
sample.write_parquet("data/sample.parquet")
sample.write_ndjson("data/sample.jsonl")
print("4. types after a round trip:")
print(
    f"   {'column':<9} {'written':<10} {'CSV':<10} {'JSON Lines':<10} {'Parquet':<10}"
)
csv_back = pl.read_csv("data/sample.csv")
json_back = pl.read_ndjson("data/sample.jsonl")
pq_back = pl.read_parquet("data/sample.parquet")
for col in sample.columns:
    names = [
        type(df[col].dtype).__name__ for df in (sample, csv_back, json_back, pq_back)
    ]
    print(f"   {col:<9} " + " ".join(f"{n:<10}" for n in names))

# 5. The same million rides in three formats
rides = pl.read_parquet("data/rides.parquet")
rides.write_ndjson("data/rides.jsonl")
print("5. the same million rides on disk:")
for name in ("rides.csv", "rides.jsonl", "rides.parquet"):
    print(f"   {name:<14} {Path('data', name).stat().st_size / 1e6:6.1f} MB")
with Path("data/rides.jsonl").open() as f:
    print(f"   first JSON line: {f.readline().strip()}")
Path("data/rides.jsonl").unlink()  # 150 MB of repeated keys; not needed again
```

Output (`python3 ch3_2_files.py`):

```text
1. messy.csv: 263 bytes; byte for 'á' is 225 (UTF-8 would use 2 bytes)
   read_csv with defaults: ComputeError: invalid utf-8 sequence
   read_csv with encoding='utf8-lossy': ComputeError: found more fields than defined in 'Schema'
2. read correctly: 5 rows, schema {'id': Int64, 'city': String, 'date': Date, 'fare': Float64, 'note': String}
┌─────┬──────────┬────────────┬─────────┬─────────────────────────┐
│ id  ┆ city     ┆ date       ┆ fare    ┆ note                    │
│ --- ┆ ---      ┆ ---        ┆ ---     ┆ ---                     │
│ i64 ┆ str      ┆ date       ┆ f64     ┆ str                     │
╞═════╪══════════╪════════════╪═════════╪═════════════════════════╡
│ 1   ┆ Málaga   ┆ 2026-02-03 ┆ 12.5    ┆ ok                      │
│ 2   ┆ Porto    ┆ 2026-02-04 ┆ 8.2     ┆ said "thanks"           │
│ 3   ┆ A Coruña ┆ 2026-02-05 ┆ null    ┆ line one               │
│     ┆          ┆            ┆         ┆ line two                │
│ 4   ┆ Sevilla  ┆ 2026-02-06 ┆ 1204.75 ┆ price; with a semicolon │
│ 5   ┆ Lisboa   ┆ null       ┆ 9.9     ┆ null                    │
└─────┴──────────┴────────────┴─────────┴─────────────────────────┘
3. JSON Lines read back: {'ride': Int64, 'driver': Struct({'id': String, 'years': Int64}), 'stops': List(String)}
   unnest driver, explode stops: 3 rows -> 7 rows, columns ['ride', 'id', 'years', 'stops']
4. types after a round trip:
   column    written    CSV        JSON Lines Parquet
   ride_id   Int64      Int64      Int64      Int64
   city      Enum       String     String     Enum
   start     Datetime   String     String     Datetime
   fare_eur  Float64    Float64    Float64    Float64
   rating    Int8       Int64      Int64      Int8
5. the same million rides on disk:
   rides.csv        55.5 MB
   rides.jsonl     148.1 MB
   rides.parquet    17.1 MB
   first JSON line: {"ride_id":0,"city":"Madrid","start":"2026-02-20 08:28:52","distance_km":1.17,"duration_min":8.2,"fare_eur":4.14,"payment":"card","rating":4}
```

**Reading it.**

- **The defaults fail twice, and loudly, which is the good case.** Windows-1252 stores á as the single byte 225, which is not valid UTF-8, so Polars refuses the file. Told to replace bad bytes, it gets further and then finds more fields than the header promised: with the default comma as delimiter, “12,50” is two fields. The dangerous case is a file that reads without error and is still wrong, for example a comma-delimited file whose decimal commas happen to split every row the same way.
- **Reading correctly takes five decisions** that the file does not record: the encoding (Windows-1252), the delimiter (semicolon), the markers for missing values (`NA`, `-` and empty), the date format (day first: 03/02/2026 is 3 February, not 2 March), and the number format (a comma for decimals and a dot for thousands, so “1.204,75” is 1,204.75). Each has to be found by looking at the raw file, and ideally confirmed with whoever produced it.
- **Quoting carries the rest.** A field in double quotes may contain the delimiter (“price; with a semicolon”), a line break (the note of ride 3, whose Windows line ending is kept as data) and the quote character itself, written twice (`""thanks""` becomes `"thanks"`). This is why a CSV cannot be split safely with `line.split(";")`: use a real CSV reader.
- **JSON nests, and a table has to flatten it.** Polars reads the driver as a `Struct`, a record inside the row, and the stops as a `List`. `unnest` turns the struct's fields into columns; `explode` gives each stop its own row, so 3 rides become 7 rows, one per stop, with the ride and driver repeated. Which of the two shapes is right depends on the question: counting rides needs one row per ride, counting stops one row per stop.
- **Only Parquet brings the types back.** After a round trip through CSV or JSON Lines, the city `Enum` comes back as plain text, the start time as a string, and the 1-byte rating as an 8-byte integer. Every program that reads those files has to rebuild the types, and every one of them can do it differently. Parquet stores the schema with the data, so all five columns come back as written.
- **JSON Lines repeats every field name on every row.** The same million rides take 148.1 MB as JSON Lines, 55.5 MB as CSV and 17.1 MB as Parquet. JSON is the right format for nested records travelling between programs and the wrong one for storing large tables.

## [L1] SQL: asking questions of tables

SQL (Structured Query Language) is the language in which most stored data is queried, from a phone's contact list to a company's data warehouse. It was standardized in the 1980s and has outlived almost every other technology in this guide, so it is worth learning properly once. A query describes the result you want, not the steps to compute it; the database decides how.

This chapter runs SQL with DuckDB, a database that runs inside the Python process, needs no server, and can query Parquet and CSV files directly. Every query here would run, with small changes, on PostgreSQL, SQLite, BigQuery or Snowflake. A query is built from clauses, always written in this order:

| Clause | What it does | Example |
| --- | --- | --- |
| `SELECT` | Which columns to return, including computed ones | `SELECT city, avg(fare_eur) AS mean_fare` |
| `FROM` | Which table, file or join of tables | `FROM rides` |
| `WHERE` | Which rows to keep, before grouping | `WHERE payment = 'cash'` |
| `GROUP BY` | Which rows to combine into one | `GROUP BY city` |
| `HAVING` | Which groups to keep, after grouping | `HAVING count(*) > 120000` |
| `ORDER BY` | How to sort the result | `ORDER BY rides DESC` |
| `LIMIT` | How many rows to return | `LIMIT 3` |

The database does not evaluate them in that order. It starts with `FROM` and `WHERE`, then groups, then filters groups with `HAVING`, and only then computes the `SELECT` list, sorts and cuts. This explains a classic error: a column alias defined in `SELECT` cannot be used in `WHERE` in standard SQL, because `WHERE` runs first.

```python
"""Chapter 3.2, layer 1: SQL from the first SELECT to a join, run by DuckDB directly on the files."""

import duckdb
import polars as pl

con = duckdb.connect()  # an in-memory database; the data stays in the files
con.sql("CREATE VIEW rides AS SELECT * FROM 'data/rides.parquet'")
con.sql("CREATE VIEW cities AS SELECT * FROM 'data/cities.csv'")


def show(title: str, query: str) -> None:
    print(f"-- {title}")
    print(query.strip())
    print(con.sql(query))


show(
    "1. choose columns and rows",
    """
SELECT ride_id, city, start, fare_eur
FROM rides
ORDER BY ride_id
LIMIT 3
""",
)
show(
    "2. filter with WHERE",
    """
SELECT count(*) AS long_cash_rides_in_porto
FROM rides
WHERE city = 'Porto' AND payment = 'cash' AND distance_km > 10
""",
)
show(
    "3. one row per group with GROUP BY",
    """
SELECT city,
       count(*)                AS rides,
       round(avg(fare_eur), 2) AS mean_fare,
       round(sum(fare_eur))    AS revenue
FROM rides
GROUP BY city
ORDER BY rides DESC
""",
)
show(
    "4. combine tables with JOIN, then keep groups with HAVING",
    """
SELECT r.city, c.country,
       count(*) AS rides,
       round(avg(r.fare_eur - (c.base_fare_eur + c.per_km_eur * r.distance_km)), 3) AS mean_gap,
       round(stddev(r.fare_eur - (c.base_fare_eur + c.per_km_eur * r.distance_km)), 3) AS sd_gap
FROM rides AS r
JOIN cities AS c ON r.city = c.city
GROUP BY r.city, c.country
HAVING count(*) > 120000
ORDER BY rides DESC
""",
)

# 5. The same question in SQL and in Polars gives the same answer
sql_answer = con.sql(
    "SELECT city, avg(fare_eur) AS m FROM rides GROUP BY city ORDER BY city"
).pl()
polars_answer = (
    pl.scan_parquet("data/rides.parquet")
    .group_by("city")
    .agg(m=pl.col("fare_eur").mean())
    .sort("city")
    .collect()
)
same_cities = sql_answer["city"].equals(polars_answer["city"])
gap = (sql_answer["m"] - polars_answer["m"]).abs().max()
print(
    f"-- 5. SQL and Polars: same cities {same_cities}, largest difference in the means {gap:.1e}"
)
```

Output (`python3 ch3_2_sql_basics.py`; the program prints each query again above its result, shortened here to “(query as above)” for queries 3 and 4):

```text
-- 1. choose columns and rows
SELECT ride_id, city, start, fare_eur
FROM rides
ORDER BY ride_id
LIMIT 3
┌─────────┬─────────┬─────────────────────┬──────────┐
│ ride_id │  city   │        start        │ fare_eur │
│  int64  │ varchar │      timestamp      │  double  │
├─────────┼─────────┼─────────────────────┼──────────┤
│       0 │ Madrid  │ 2026-02-20 08:28:52 │     4.14 │
│       1 │ Porto   │ 2026-03-04 21:25:50 │     4.65 │
│       2 │ Seville │ 2026-03-13 06:44:10 │     5.69 │
└─────────┴─────────┴─────────────────────┴──────────┘

-- 2. filter with WHERE
SELECT count(*) AS long_cash_rides_in_porto
FROM rides
WHERE city = 'Porto' AND payment = 'cash' AND distance_km > 10
┌──────────────────────────┐
│ long_cash_rides_in_porto │
│          int64           │
├──────────────────────────┤
│                      443 │
└──────────────────────────┘

-- 3. one row per group with GROUP BY
(query as above)
┌──────────┬────────┬───────────┬───────────┐
│   city   │ rides  │ mean_fare │  revenue  │
│ varchar  │ int64  │  double   │  double   │
├──────────┼────────┼───────────┼───────────┤
│ Madrid   │ 349767 │      7.08 │ 2476633.0 │
│ Lisbon   │ 299855 │      6.34 │ 1901663.0 │
│ Porto    │ 150235 │      5.93 │  890924.0 │
│ Valencia │ 100180 │      6.09 │  610419.0 │
│ Seville  │  99963 │      5.67 │  567059.0 │
└──────────┴────────┴───────────┴───────────┘

-- 4. combine tables with JOIN, then keep groups with HAVING
(query as above)
┌─────────┬──────────┬────────┬──────────┬────────┐
│  city   │ country  │ rides  │ mean_gap │ sd_gap │
│ varchar │ varchar  │ int64  │  double  │ double │
├─────────┼──────────┼────────┼──────────┼────────┤
│ Madrid  │ Spain    │ 349767 │    0.001 │    0.5 │
│ Lisbon  │ Portugal │ 299855 │      0.0 │    0.5 │
│ Porto   │ Portugal │ 150235 │     -0.0 │    0.5 │
└─────────┴──────────┴────────┴──────────┴────────┘

-- 5. SQL and Polars: same cities True, largest difference in the means 7.3e-14
```

**Reading it.**

- **DuckDB queried the files where they lie.** The two `CREATE VIEW` statements give names to a Parquet file and a CSV file; nothing is imported or copied. DuckDB read the types from the Parquet file and inferred them from the CSV, and the result tables print each column's SQL type under its name (`varchar` is SQL's name for text, `double` for a 64-bit float).
- **`ORDER BY` is the only guarantee of order.** Without it, a database may return rows in any order and change that order between runs. Query 1 sorts by `ride_id` so that “the first three” means something.
- **`WHERE` keeps rows before anything is computed.** Of 150,235 Porto rides, 443 were longer than 10 km and paid in cash.
- **`GROUP BY` turns many rows into one per group**, and every column in the `SELECT` list must then be either a grouping column or an aggregate such as `count`, `avg` or `sum`. Madrid has the most rides and the highest mean fare, €7.08, which matches its tariff: the highest base fare and price per kilometre in `cities.csv`.
- **A join adds columns from another table by matching keys.** Each ride is matched to its city's tariff, so the query can compute the gap between what was charged and what the tariff predicts. The mean gap is zero and the standard deviation 0.5 in every city, which is exactly the noise the generator added: the join has recovered how the data was made. (`-0.0` is a tiny negative mean rounded to three places.) `HAVING` then dropped Valencia and Seville, whose 100,180 and 99,963 rides are below the threshold.
- **SQL and Polars are two spellings of the same operations.** The two mean fares per city agree to 7.3 × 10⁻¹⁴, not exactly, because the two engines add a million numbers in different orders, and floating-point addition depends on order (Part I). Comparing results from two systems therefore needs a tolerance, never `==`.

## [L2] SQL: NULLs, joins and window functions

Three things make SQL silently wrong more often than anything else. `NULL`, SQL's missing value, does not behave like a value. Joins can multiply rows. And the questions that need “the row before” or “the top three per group” tempt people to pull the data into Python and loop, when SQL has a tool built for them: window functions. A window function computes a value for each row from a set of related rows (its window) without collapsing them into one, which is what `GROUP BY` would do.

The program also uses two pieces of syntax worth knowing. A `WITH` clause, called a common table expression (CTE), names an intermediate result so that a long query reads top to bottom. `GROUP BY ALL` and `QUALIFY` are extensions to standard SQL that DuckDB provides (QUALIFY is also supported by Snowflake and BigQuery, among others): the first groups by every column that is not an aggregate, the second filters on a window function the way `HAVING` filters on an aggregate.

```python
"""Chapter 3.2, layer 2: NULLs, joins that change the row count, and window functions."""

import duckdb

con = duckdb.connect()
con.sql("CREATE VIEW rides AS SELECT * FROM 'data/rides.parquet'")
con.sql("CREATE VIEW cities AS SELECT * FROM 'data/cities.csv'")


def show(title: str, query: str) -> None:
    print(f"-- {title}")
    print(query.strip())
    print(con.sql(query))


# 1. NULL means unknown, and unknown spreads through comparisons
show(
    "1. counting with missing ratings",
    """
SELECT count(*)                       AS all_rows,
       count(rating)                  AS rated,
       round(avg(rating), 4)          AS mean_of_rated,
       count(*) FILTER (rating = NULL) AS equal_to_null,
       count(*) FILTER (rating IS NULL) AS is_null
FROM rides
""",
)
show(
    "2. NOT IN against a list that contains NULL",
    """
SELECT (SELECT count(*) FROM rides WHERE rating NOT IN (1, 2))       AS not_in_1_2,
       (SELECT count(*) FROM rides WHERE rating NOT IN (1, 2, NULL)) AS not_in_1_2_null
""",
)

# 3. A join multiplies rows when the key is not unique on the other side
con.sql("""
CREATE TABLE tariffs AS
SELECT * FROM (VALUES
    ('Lisbon', DATE '2025-01-01', 3.10),
    ('Lisbon', DATE '2026-02-01', 3.25),
    ('Porto',  DATE '2025-01-01', 3.00)
) AS t(city, valid_from, base_fare_eur)
""")
show(
    "3. joining to a table with two rows for Lisbon",
    """
SELECT (SELECT count(*) FROM rides WHERE city IN ('Lisbon', 'Porto')) AS rides_before,
       (SELECT count(*) FROM rides r JOIN tariffs t USING (city))      AS rows_after_join
""",
)
show(
    "4. the join that was meant: the tariff valid when each ride started",
    """
WITH matched AS (
    SELECT r.ride_id, r.city, r.start, t.valid_from, t.base_fare_eur,
           row_number() OVER (PARTITION BY r.ride_id ORDER BY t.valid_from DESC) AS newest_first
    FROM rides r
    JOIN tariffs t ON r.city = t.city AND t.valid_from <= r.start
)
SELECT city, valid_from, base_fare_eur, count(*) AS rides
FROM matched
WHERE newest_first = 1
GROUP BY ALL
ORDER BY city, valid_from
""",
)

# 5. Window functions: a value per row, computed from neighbouring rows
show(
    "5. daily rides with the change from the day before and a 7-day average",
    """
WITH daily AS (
    SELECT city, CAST(start AS DATE) AS day, count(*) AS rides
    FROM rides
    WHERE city = 'Porto'
    GROUP BY ALL
)
SELECT day, rides,
       rides - lag(rides) OVER (ORDER BY day) AS change,
       round(avg(rides) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 1) AS avg_7d,
       sum(rides) OVER (ORDER BY day) AS running_total
FROM daily
ORDER BY day
LIMIT 8
""",
)
show(
    "6. the three longest rides in each city, with QUALIFY",
    """
SELECT city, ride_id, distance_km,
       rank() OVER (PARTITION BY city ORDER BY distance_km DESC) AS place
FROM rides
QUALIFY place <= 3
ORDER BY city, place
LIMIT 9
""",
)
show(
    "7. each city's share of the day's revenue",
    """
WITH revenue AS (
    SELECT city, CAST(start AS DATE) AS day, sum(fare_eur) AS eur
    FROM rides
    GROUP BY ALL
)
SELECT city, day, round(eur, 2) AS revenue,
       round(100 * eur / sum(eur) OVER (PARTITION BY day), 1) AS pct_of_day
FROM revenue
WHERE day = DATE '2026-03-01'
ORDER BY revenue DESC
""",
)
```

Output (`python3 ch3_2_sql_windows.py`; the repeated query text is left out):

```text
-- 1. counting with missing ratings
┌──────────┬────────┬───────────────┬───────────────┬─────────┐
│ all_rows │ rated  │ mean_of_rated │ equal_to_null │ is_null │
│  int64   │ int64  │    double     │     int64     │  int64  │
├──────────┼────────┼───────────────┼───────────────┼─────────┤
│  1000000 │ 849792 │        2.9974 │             0 │  150208 │
└──────────┴────────┴───────────────┴───────────────┴─────────┘

-- 2. NOT IN against a list that contains NULL
┌────────────┬─────────────────┐
│ not_in_1_2 │ not_in_1_2_null │
│   int64    │      int64      │
├────────────┼─────────────────┤
│     509497 │               0 │
└────────────┴─────────────────┘

-- 3. joining to a table with two rows for Lisbon
┌──────────────┬─────────────────┐
│ rides_before │ rows_after_join │
│    int64     │      int64      │
├──────────────┼─────────────────┤
│       450090 │          749945 │
└──────────────┴─────────────────┘

-- 4. the join that was meant: the tariff valid when each ride started
┌─────────┬────────────┬───────────────┬────────┐
│  city   │ valid_from │ base_fare_eur │ rides  │
│ varchar │    date    │ decimal(3,2)  │ int64  │
├─────────┼────────────┼───────────────┼────────┤
│ Lisbon  │ 2025-01-01 │          3.10 │ 102829 │
│ Lisbon  │ 2026-02-01 │          3.25 │ 197026 │
│ Porto   │ 2025-01-01 │          3.00 │ 150235 │
└─────────┴────────────┴───────────────┴────────┘

-- 5. daily rides with the change from the day before and a 7-day average
┌────────────┬───────┬────────┬────────┬───────────────┐
│    day     │ rides │ change │ avg_7d │ running_total │
│    date    │ int64 │ int64  │ double │    int128     │
├────────────┼───────┼────────┼────────┼───────────────┤
│ 2026-01-01 │  1601 │   NULL │ 1601.0 │          1601 │
│ 2026-01-02 │  1686 │     85 │ 1643.5 │          3287 │
│ 2026-01-03 │  1616 │    -70 │ 1634.3 │          4903 │
│ 2026-01-04 │  1654 │     38 │ 1639.3 │          6557 │
│ 2026-01-05 │  1656 │      2 │ 1642.6 │          8213 │
│ 2026-01-06 │  1603 │    -53 │ 1636.0 │          9816 │
│ 2026-01-07 │  1632 │     29 │ 1635.4 │         11448 │
│ 2026-01-08 │  1653 │     21 │ 1642.9 │         13101 │
└────────────┴───────┴────────┴────────┴───────────────┘

-- 6. the three longest rides in each city, with QUALIFY
┌─────────┬─────────┬─────────────┬───────┐
│  city   │ ride_id │ distance_km │ place │
│ varchar │  int64  │   double    │ int64 │
├─────────┼─────────┼─────────────┼───────┤
│ Lisbon  │  719493 │       44.96 │     1 │
│ Lisbon  │  185849 │       41.94 │     2 │
│ Lisbon  │  730340 │       36.48 │     3 │
│ Madrid  │  362815 │       35.45 │     1 │
│ Madrid  │   71519 │       35.25 │     2 │
│ Madrid  │  470217 │        34.7 │     3 │
│ Porto   │  222907 │       37.83 │     1 │
│ Porto   │  465566 │       35.46 │     2 │
│ Porto   │  976119 │       35.45 │     3 │
└─────────┴─────────┴─────────────┴───────┘

-- 7. each city's share of the day's revenue
┌──────────┬────────────┬──────────┬────────────┐
│   city   │    day     │ revenue  │ pct_of_day │
│ varchar  │    date    │  double  │   double   │
├──────────┼────────────┼──────────┼────────────┤
│ Madrid   │ 2026-03-01 │ 26942.48 │       37.7 │
│ Lisbon   │ 2026-03-01 │ 21578.93 │       30.2 │
│ Porto    │ 2026-03-01 │   9900.9 │       13.8 │
│ Valencia │ 2026-03-01 │   6857.0 │        9.6 │
│ Seville  │ 2026-03-01 │  6215.82 │        8.7 │
└──────────┴────────────┴──────────┴────────────┘
```

**Reading it.**

- **`NULL` is not a value; it means “unknown”.** `count(*)` counts rows, 1,000,000, while `count(rating)` counts known ratings, 849,792, and `avg` averages only those. Comparing anything with `NULL` gives `NULL`, not true or false, so `rating = NULL` matched no rows at all, while `rating IS NULL` found the 150,208 missing ones. SQL therefore has three truth values (true, false and unknown), and `WHERE` keeps only the rows where the condition is true.
- **`NOT IN` with a `NULL` in the list returns nothing.** `rating NOT IN (1, 2)` found the 509,497 ratings of 3, 4 or 5, and silently skipped the missing ratings, which are neither in nor not in the list. Adding `NULL` to the list made every row's answer unknown, so the count fell to 0. The usual way this happens is a subquery, `NOT IN (SELECT city FROM other_table)`, where one row of the other table has a `NULL`. Use `NOT EXISTS` or an anti-join instead.
- **A join multiplies rows when the key repeats on the other side.** There are 450,090 rides in Lisbon and Porto, but joining them to a tariff table with two Lisbon rows produced 749,945 rows: every Lisbon ride appears twice, once per tariff. Nothing fails, and every sum computed afterwards is wrong. Before any join, check that the key is unique on the side you expect, and compare row counts before and after.
- **The intended join uses time as well as the key.** Each ride should get the tariff valid when it started: the newest tariff whose `valid_from` is not after the start. The query joins on both conditions, numbers each ride's candidate tariffs from newest to oldest with `row_number()`, and keeps number 1. Lisbon's 102,829 January rides got the old fare and its 197,026 later rides the new one. This is called a point-in-time join, and chapter [3.6](06-splitting-and-validation.md) returns to it, because joining a value that was not yet known at the time is one of the commonest causes of leakage.
- **Window functions see the rows around each row.** `lag(rides)` reads the previous day's count, so `change` is the day-to-day difference (and `NULL` on the first day, which has no day before). The 7-day average is taken over the current row and the six before it; on the first six days it averages fewer days, a detail that matters when such averages become model features. The running total adds every day so far.
- **`PARTITION BY` restarts the window for each group.** `rank()` numbers rides from the longest within each city, and `QUALIFY` keeps the top three. Without a window function this needs a self-join or a loop. `rank()` gives tied rows the same number; `row_number()` would break ties arbitrarily.
- **A window can be computed over an aggregate.** Query 7 first totals revenue per city and day in a CTE, then divides each city's total by the sum over its day. The shares add up to 100%, with Madrid at 37.7%. One trap: `WHERE` runs before window functions, so filtering to one city in the same query would make its share 100%.

## [L2] Getting data from web APIs

A web API is a program's front door: you send a request over HTTP and get data back, nearly always as JSON. A request has a method (`GET` to read), a URL and headers; a response has a status code, headers and a body. The status codes a data client meets most are 200 (OK), 304 (Not Modified: you already have the current version), 404 (no such thing), 429 (too many requests: slow down) and the 500s (the server failed, and trying again later may work).

A client that will run more than once should do five things: say who it is in a `User-Agent` header; keep a copy of what it fetched and ask for it again only if it changed; save the raw response before parsing it, so that a parsing bug can be fixed without fetching again; page through results that do not fit in one response; and retry only the failures that can succeed, waiting longer each time and giving up in the end. The program does all five. Its first part uses a real API: PyPI, the Python Package Index, which lists every file ever published for a package. PyPI's documentation marks the `releases` key of its older project JSON as deprecated and points to its JSON index API instead, which is what the program uses. Its second part runs a small API on the same machine that pages its results and refuses some requests on purpose, because a real service cannot be made to fail on cue.

```python
"""Chapter 3.2, layer 2: getting data from web APIs: a real JSON API with caching, then pagination and retries."""

import json
import re
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import polars as pl

# 1. PyPI's JSON index API: every file ever published for a package, with upload times
URL = "https://pypi.org/simple/polars/"
CACHE, ETAG = Path("data/pypi_polars.json"), Path("data/pypi_polars.etag")
HEADERS = {
    "Accept": "application/vnd.pypi.simple.v1+json",
    "User-Agent": "ai-ml-guide-ch3.2",
}

request = urllib.request.Request(URL, headers=HEADERS)
if CACHE.exists() and ETAG.exists():
    # "Send the body only if it changed since the version with this ETag"
    request.add_header("If-None-Match", ETAG.read_text())
try:
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
        CACHE.write_bytes(body)
        ETAG.write_text(response.headers["ETag"])
        print(
            f"1. GET {URL} -> {response.status}, {len(body):,} bytes, saved to {CACHE}"
        )
except urllib.error.HTTPError as e:
    if e.code != 304:
        raise
    print(f"1. GET {URL} -> 304 Not Modified; using the cached copy")

index = json.loads(CACHE.read_bytes())
CUTOFF = datetime(2026, 12, 1)  # fixed, so that reruns count the same files
files = (
    pl.DataFrame(
        [
            {
                "filename": f["filename"],
                "bytes": f["size"],
                "uploaded": f["upload-time"],
            }
            for f in index["files"]
        ]
    )
    .with_columns(
        pl.col("uploaded").str.to_datetime(time_zone="UTC").dt.replace_time_zone(None),
        version=pl.col("filename").str.extract(r"^polars-(.+?)(?:\.tar\.gz|-)", 1),
        kind=pl.when(pl.col("filename").str.ends_with(".whl"))
        .then(pl.lit("wheel"))
        .otherwise(pl.lit("sdist")),
    )
    .filter(pl.col("uploaded") < CUTOFF)
)
print(
    f"   api-version {index['meta']['api-version']}; files before {CUTOFF:%Y-%m-%d}: {files.height:,}"
)
print(
    f"   versions: {files['version'].n_unique()}, first upload {files['uploaded'].min()!s}"
)
per_year = (
    files.group_by(year=pl.col("uploaded").dt.year())
    .agg(
        versions=pl.col("version").n_unique(),
        wheels=(pl.col("kind") == "wheel").sum(),
        gb=(pl.col("bytes").sum() / 1e9).round(2),
    )
    .sort("year")
)
with pl.Config(tbl_hide_dataframe_shape=True, tbl_hide_column_data_types=True):
    print(per_year)
assert all(re.fullmatch(r"\d+\.\d+\.\d+.*", v) for v in files["version"].unique())


# 2. A local API that pages its results and sometimes refuses: what a client has to handle
SOURCE = pl.read_parquet("data/rides.parquet", n_rows=1000).with_columns(
    pl.col("start").cast(pl.String)
)
REFUSE = {2: (429, {"Retry-After": "1"}), 4: (503, {}), 5: (429, {"Retry-After": "1"})}


class RidesAPI(BaseHTTPRequestHandler):
    calls = 0

    def do_GET(self) -> None:  # the method name http.server calls for a GET
        RidesAPI.calls += 1
        if RidesAPI.calls in REFUSE:
            code, headers = REFUSE[RidesAPI.calls]
            self.send_response(code)
            for k, v in headers.items():
                self.send_header(k, v)
            self.end_headers()
            return
        q = parse_qs(urlparse(self.path).query)
        cursor, limit = int(q.get("cursor", ["0"])[0]), int(q.get("limit", ["250"])[0])
        page = SOURCE.slice(cursor, limit)
        nxt = cursor + limit if cursor + limit < SOURCE.height else None
        body = json.dumps({"data": page.to_dicts(), "next_cursor": nxt}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: object) -> None:  # keep the output quiet
        pass


def get_json(url: str, max_tries: int = 5) -> dict:
    """GET a URL, waiting and retrying on 429 (too many requests) and 5xx (server errors)."""
    for attempt in range(max_tries):
        try:
            with urllib.request.urlopen(url, timeout=10) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = float(e.headers.get("Retry-After", "1"))
            elif e.code >= 500:
                wait = 0.5 * 2**attempt  # exponential backoff: 0.5 s, 1 s, 2 s, ...
            else:
                raise  # 4xx other than 429: retrying will not help
            print(f"   {urlparse(url).query:<22} -> {e.code}, waiting {wait:g} s")
            time.sleep(wait)
    raise RuntimeError(f"gave up after {max_tries} tries: {url}")


server = ThreadingHTTPServer(("127.0.0.1", 0), RidesAPI)  # port 0: any free port
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{server.server_port}/rides"
print("2. paging through the local API:")
t0 = time.perf_counter()
rows: list[dict] = []
cursor: int | None = 0
while cursor is not None:
    query = f"cursor={cursor}&limit=250"
    page = get_json(f"{base}?{query}")
    print(f"   {query:<22} -> 200, {len(page['data'])} rows")
    rows.extend(page["data"])
    cursor = page["next_cursor"]
server.shutdown()
got = pl.DataFrame(rows, schema=SOURCE.schema)
print(
    f"   {RidesAPI.calls} requests for {len(rows)} rows in {time.perf_counter() - t0:.1f} s; identical to the source: {got.equals(SOURCE)}"
)
```

Output of a second run (`python3 ch3_2_api.py`). The first run's line 1 was `GET https://pypi.org/simple/polars/ -> 200, 1,380,696 bytes, saved to data/pypi_polars.json`; everything after it was the same.

```text
1. GET https://pypi.org/simple/polars/ -> 304 Not Modified; using the cached copy
   api-version 1.4; files before 2026-12-01: 2,234
   versions: 434, first upload 2021-03-15 08:46:37.576964
┌──────┬──────────┬────────┬──────┐
│ year ┆ versions ┆ wheels ┆ gb   │
╞══════╪══════════╪════════╪══════╡
│ 2021 ┆ 114      ┆ 381    ┆ 4.26 │
│ 2022 ┆ 111      ┆ 526    ┆ 6.27 │
│ 2023 ┆ 85       ┆ 424    ┆ 8.13 │
│ 2024 ┆ 60       ┆ 301    ┆ 8.75 │
│ 2025 ┆ 39       ┆ 177    ┆ 5.79 │
│ 2026 ┆ 25       ┆ 25     ┆ 0.04 │
└──────┴──────────┴────────┴──────┘
2. paging through the local API:
   cursor=0&limit=250     -> 200, 250 rows
   cursor=250&limit=250   -> 429, waiting 1 s
   cursor=250&limit=250   -> 200, 250 rows
   cursor=500&limit=250   -> 503, waiting 0.5 s
   cursor=500&limit=250   -> 429, waiting 1 s
   cursor=500&limit=250   -> 200, 250 rows
   cursor=750&limit=250   -> 200, 250 rows
   7 requests for 1000 rows in 3.0 s; identical to the source: True
```

**Reading it.**

- **The second request cost nothing.** The first run downloaded 1.38 MB and saved it with its ETag, a version tag the server attaches to each response. Later runs send that tag in an `If-None-Match` header, and the server answered 304 Not Modified with no body: the saved copy is current. Caching like this is polite to the service, faster for you, and it makes the analysis reproducible, because every run works from the same saved bytes.
- **A fixed cutoff keeps the numbers stable.** An API returns the world as it is when you ask, so the same request next month will list new files. Filtering to files uploaded before a fixed date (1 December 2026) means a rerun reproduces these numbers exactly, and a reader can tell which period they cover. Record when the data was fetched next to the data itself.
- **The response is checked before it is trusted.** The version is pulled out of each filename with a regular expression, and the `assert` stops the program if any extracted version does not look like one. A pattern that silently mismatched would otherwise produce nonsense counts with no error. Chapter [2.11](../part-02-programming-and-tools/11-software-engineering-for-ml.md) called this validating at the boundary.
- **The numbers changed because the process changed.** Polars published 114 versions in 2021 and 25 in 2026, and the gigabytes it uploaded peaked at 8.75 in 2024 and fell to 0.04 in 2026. The drop is not a project slowing to a stop. From version 1.34, released in October 2025, the `polars` package is a small pure-Python wheel, one file per version instead of a wheel for every platform, and the compiled engine is published separately: the Polars 2.2.0 installed for this guide depends on a package called `polars-runtime-32`. The `wheels` column shows the same break, from 177 in 2025 to 25 in 2026. A model trained on “bytes uploaded” would have learned something false. Before trusting a trend, ask what process produced the numbers and whether it changed.
- **Paging: never assume one response holds everything.** The local API returns at most 250 rides and a `next_cursor` that says where to continue; the client loops until the cursor is `null`. Cursor-based paging, as here, is safer than page numbers when new data arrives during the download, because page numbers shift and can skip or repeat rows.
- **Retry what can succeed, and wait in between.** A 429 said to wait 1 second (the `Retry-After` header), so the client waited exactly that. A 503 got exponential backoff: 0.5 seconds on a first failure, then 1, 2 and so on. Any other 4xx, such as 404 or 401, is raised at once, because the same request will fail the same way. Seven requests fetched four pages in 3.0 seconds, 2.5 of them spent waiting, and the 1,000 rides that arrived are identical to the source. Production clients add a random amount (jitter) to each wait, so that many clients refused at the same moment do not all retry at the same moment, and cap the total time spent retrying.

![Polars kept releasing versions in 2026, but the bytes it uploaded fell to almost nothing. data/pypi_polars.json, fetched from PyPI's JSON index API and summarized by ch3_2_api.py · files uploaded 15 March 2021 to 1 December 2026](images/02-1-polars-kept-releasing-versions-in-2026.png)

*data/pypi\_polars.json, fetched from PyPI's JSON index API and summarized by ch3\_2\_api.py · files uploaded 15 March 2021 to 1 December 2026*

The chart puts the two measures side by side. Read alone, the right-hand panel suggests the project almost stopped in 2026. The left-hand panel shows releases slowing gradually since 2022, with nothing special about 2026: the cliff in bytes is a change in packaging, not in activity.

## [L3] How storage layout decides what a query reads

The fastest data is the data a query never reads. Every storage system tries to skip as much as it can, and how much it can skip depends on decisions made when the data was written: how rows are ordered, how files are split, and whether the system stores rows or columns together. These decisions are cheap to make at the start and expensive to change later, which is why they belong to whoever designs a team's data, the L5 work of chapter [3.8](08-data-at-scale.md). This layer measures three of them.

- **Row groups and statistics.** A Parquet file is split into row groups, blocks of rows (here 100,000 each), and the file's footer records the minimum and maximum of every column in every row group. A query engine reads the footer first and skips any row group whose range cannot contain what the query asks for. This is called predicate pushdown, or min-max pruning.
- **Partitioning.** A dataset can be written as one folder per value of a column, such as `city=Seville/`. A filter on that column then skips whole folders without opening them. This layout is called Hive-style partitioning, after Apache Hive, the data warehouse built on Hadoop that popularized it.
- **Row store or column store.** A row-oriented database such as SQLite or PostgreSQL keeps all the fields of a row together, which suits reading or updating single rows. A column-oriented database such as DuckDB keeps each column together, which suits reading a few columns of many rows. The two kinds are called OLTP (online transaction processing: the many small reads and writes behind an application) and OLAP (online analytical processing: the large scans behind reports and models).

```python
"""Chapter 3.2, layer 3: how storage layout decides what a query has to read."""

import shutil
import sqlite3
import time
from collections.abc import Callable
from pathlib import Path

import duckdb
import numpy as np
import polars as pl
import pyarrow.parquet as pq  # type: ignore[import-untyped]


def timed(f: Callable[[], object], runs: int = 4) -> str:
    """Fastest to slowest wall time of `runs` calls, in milliseconds."""
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        f()
        times.append((time.perf_counter() - t0) * 1000)
    return f"{min(times):7.1f} to {max(times):7.1f} ms"


rides = pl.read_parquet("data/rides.parquet")

# 1. Parquet splits a file into row groups and stores min and max of every column in each
layouts = {
    "as generated": rides,
    "sorted by city": rides.sort("city", "start"),
}
print(
    "1. row groups that might contain city = 'Seville', judged from their min and max:"
)
for name, df in layouts.items():
    path = f"data/rides_{name.replace(' ', '_')}.parquet"
    df.write_parquet(path, row_group_size=100_000, statistics=True)
    meta = pq.ParquetFile(path).metadata
    col = meta.schema.names.index("city")
    groups = [
        meta.row_group(i).column(col).statistics for i in range(meta.num_row_groups)
    ]
    needed = sum(1 for s in groups if s.min <= "Seville" <= s.max)
    print(
        f"   {name:<15} {meta.num_row_groups} row groups, {needed:>2} to read; first group spans {groups[0].min!r} to {groups[0].max!r}"
    )

con = duckdb.connect()
for name in layouts:
    sql = f"SELECT avg(fare_eur) FROM 'data/rides_{name.replace(' ', '_')}.parquet' WHERE city = 'Seville'"
    print(f"   DuckDB, {name:<15} {timed(lambda q=sql: con.sql(q).fetchall())}")  # type: ignore[misc]

# 2. Partitioning: one folder per value, so a filter on that column skips whole files
out = Path("data/rides_by_city")
shutil.rmtree(out, ignore_errors=True)
con.sql(
    f"COPY (SELECT * FROM 'data/rides.parquet') TO '{out}' (FORMAT parquet, PARTITION_BY (city))"
)
print("2. partitioned by city:")
for f in sorted(out.rglob("*.parquet")):
    print(f"   {f.relative_to(out)}  {f.stat().st_size / 1e6:.1f} MB")
part = f"read_parquet('{out}/*/*.parquet', hive_partitioning = true)"
seville = f"SELECT count(*), round(avg(fare_eur), 4) FROM {part} WHERE city = 'Seville'"
print(
    f"   Seville from the partitions: {con.sql(seville).fetchall()[0]}; city comes from the folder names"
)
print(f"   DuckDB, partitioned     {timed(lambda: con.sql(seville).fetchall())}")

# 3. Row store against column store: SQLite keeps each row together, DuckDB each column
db = Path("data/rides.sqlite")
db.unlink(missing_ok=True)
lite = sqlite3.connect(db)
lite.execute(
    "CREATE TABLE rides (ride_id INTEGER PRIMARY KEY, city TEXT, start TEXT, distance_km REAL,"
    " duration_min REAL, fare_eur REAL, payment TEXT, rating INTEGER)"
)
t0 = time.perf_counter()
lite.executemany(
    "INSERT INTO rides VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
    rides.with_columns(pl.col("start").cast(pl.String)).iter_rows(),
)
lite.commit()
print(
    f"3. loaded SQLite in {time.perf_counter() - t0:.1f} s, file {db.stat().st_size / 1e6:.1f} MB"
)
con.sql("CREATE TABLE rides AS SELECT * FROM 'data/rides.parquet'")
ids = np.random.default_rng(0).integers(0, 1_000_000, 1000).tolist()


def lookups_sqlite() -> None:
    for i in ids:
        lite.execute("SELECT fare_eur FROM rides WHERE ride_id = ?", (i,)).fetchone()


def lookups_duckdb() -> None:
    for i in ids:
        con.execute("SELECT fare_eur FROM rides WHERE ride_id = ?", [i]).fetchall()


agg = "SELECT city, avg(fare_eur), count(*) FROM rides GROUP BY city"
print(
    f"   1,000 lookups by id: SQLite {timed(lookups_sqlite)}   DuckDB {timed(lookups_duckdb)}"
)
print(
    f"   average fare by city: SQLite {timed(lambda: lite.execute(agg).fetchall())}   DuckDB {timed(lambda: con.sql(agg).fetchall())}"
)
a_lite, a_duck = sorted(lite.execute(agg).fetchall()), sorted(con.sql(agg).fetchall())
close = all(
    x[0] == y[0] and abs(x[1] - y[1]) < 1e-12 and x[2] == y[2]
    for x, y in zip(a_lite, a_duck, strict=True)
)
print(f"   both give the same answers: {close}")
lite.close()
```

Output (`python3 ch3_2_storage.py`, the fourth of four runs):

```text
1. row groups that might contain city = 'Seville', judged from their min and max:
   as generated    10 row groups, 10 to read; first group spans 'Lisbon' to 'Valencia'
   sorted by city  10 row groups,  2 to read; first group spans 'Lisbon' to 'Lisbon'
   DuckDB, as generated        8.7 to    14.0 ms
   DuckDB, sorted by city      3.1 to     3.4 ms
2. partitioned by city:
   city=Lisbon/data_0.parquet  4.9 MB
   city=Madrid/data_0.parquet  5.7 MB
   city=Porto/data_0.parquet  2.4 MB
   city=Seville/data_0.parquet  1.6 MB
   city=Valencia/data_0.parquet  1.6 MB
   Seville from the partitions: (99963, 5.6727); city comes from the folder names
   DuckDB, partitioned         2.2 to     2.4 ms
3. loaded SQLite in 1.2 s, file 76.0 MB
   1,000 lookups by id: SQLite     4.1 to     4.9 ms   DuckDB   605.1 to   623.7 ms
   average fare by city: SQLite   282.5 to   291.7 ms   DuckDB    12.1 to    14.6 ms
   both give the same answers: True
```

Across all four runs (16 calls of each query):

| Query | Layout or engine | Time |
| --- | --- | --- |
| Mean fare in Seville | Parquet, rows as generated | 8.6 to 45.8 ms |
| Mean fare in Seville | Parquet, sorted by city | 3.1 to 4.1 ms |
| Mean fare in Seville | Partitioned by city | 1.9 to 2.8 ms |
| 1,000 lookups by `ride_id` | SQLite, primary key | 4.1 to 7.5 ms |
| 1,000 lookups by `ride_id` | DuckDB | 482 to 671 ms |
| Mean fare by city, all rides | SQLite | 275 to 353 ms |
| Mean fare by city, all rides | DuckDB | 12.1 to 42.2 ms |

**Reading it.**

- **Statistics only help when the data is ordered.** In the file as generated, every row group holds rides from every city, so each group spans Lisbon to Valencia and all 10 must be read to find Seville. Sorted by city, each group holds one or two cities, and only 2 of the 10 can contain Seville. The same query on the same data ran about three times faster. Sorting by the column most often filtered on is the cheapest speed-up in data engineering, and it also helps compression, because similar values end up next to each other.
- **Partitioning skips whole files.** Written one folder per city, the Seville query opens a single 1.6 MB file. The `city` column is not stored inside the files at all; DuckDB rebuilds it from the folder names, which is what `hive_partitioning = true` asks for. The answer, 99,963 rides at a mean of €5.6727, is the same as from the single file in the SQL layer.
- **Partition by what queries filter on, and not too finely.** Five cities give five reasonable files. Partitioning by a column with many values, such as `ride_id` or the exact start time, would create a million tiny files, and opening files costs far more than reading rows. A common rule of thumb is to keep files in the range of a hundred megabytes to a gigabyte; at this dataset's size, partitioning by anything finer than city or month would be counterproductive. Exercise L3.7 partitions by city and month.
- **Row stores win at finding one row, column stores at summarizing many.** SQLite found 1,000 rides by `ride_id` in about 5 ms, around 5 microseconds each, because its primary key is a B-tree that goes straight to the row. DuckDB took about 600 ms for the same lookups, around 0.6 ms each: every query pays a fixed cost to be planned and started, and a column store has to touch one block per column to rebuild a row. For the average fare by city, the order reverses: DuckDB read two columns in about 15 ms, while SQLite stepped through all eight fields of a million rows in about 300 ms. The 76 MB SQLite file, against 17.1 MB of Parquet, shows the other cost of storing rows together: similar values are not next to each other, so they compress poorly.
- **The choice follows the workload.** An application that reads and updates single orders wants a row store; analytics and model training, which scan many rows and few columns, want a column store. Most companies run both and copy data from the first to the second, which is the subject of chapter [3.8](08-data-at-scale.md).

## [L3] Reading Parquet from Rust

Everything DuckDB and Polars did above can be done by hand, and doing it once shows what they do for you. The Rust crate `rust/ch3_2` reads the rides with the parquet crate, which decodes Parquet into Arrow arrays (chapter [2.10](../part-02-programming-and-tools/10-python-and-rust-together.md)). The library has two functions: `fares_by_city` decodes only the columns and row groups it is told to, and `row_groups_containing` reads the min-max statistics to decide which row groups to skip. The tests write a small Parquet file into memory, with two rows per row group, so they need no file on disk.

```rust
//! Chapter 3.2: reading Parquet selectively: some columns, some row groups.

use arrow::array::AsArray;
use arrow::compute::cast;
use arrow::datatypes::{DataType, Float64Type};
use parquet::arrow::ProjectionMask;
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
use parquet::file::metadata::ParquetMetaData;
use parquet::file::reader::ChunkReader;
use parquet::file::statistics::Statistics;
use std::collections::BTreeMap;
use std::error::Error;

/// Sum of fares and number of rides, per city.
pub type Totals = BTreeMap<String, (f64, u64)>;

/// Sum and count of `fare_eur` per `city`, decoding only `columns` and, if given, only `row_groups`.
pub fn fares_by_city<R: ChunkReader + 'static>(
    reader: R,
    columns: &[&str],
    row_groups: Option<Vec<usize>>,
) -> Result<Totals, Box<dyn Error>> {
    let builder = ParquetRecordBatchReaderBuilder::try_new(reader)?;
    let mask = ProjectionMask::columns(builder.parquet_schema(), columns.iter().copied());
    let mut builder = builder.with_projection(mask);
    if let Some(groups) = row_groups {
        builder = builder.with_row_groups(groups);
    }
    let mut totals = Totals::new();
    for batch in builder.build()? {
        let batch = batch?;
        // Files differ in how they store text (Utf8, LargeUtf8, Utf8View); cast to one type
        let city = cast(
            batch.column_by_name("city").ok_or("no city")?,
            &DataType::Utf8,
        )?;
        let city = city.as_string::<i32>();
        let fare = batch
            .column_by_name("fare_eur")
            .ok_or("no fare_eur")?
            .as_primitive::<Float64Type>();
        for (c, f) in city.iter().zip(fare.iter()) {
            let (Some(c), Some(f)) = (c, f) else { continue };
            match totals.get_mut(c) {
                Some(t) => *t = (t.0 + f, t.1 + 1),
                None => {
                    totals.insert(c.to_string(), (f, 1));
                }
            }
        }
    }
    Ok(totals)
}

/// Row groups whose min and max for a text column could contain `value`; groups without statistics are kept.
pub fn row_groups_containing(meta: &ParquetMetaData, column: &str, value: &str) -> Vec<usize> {
    let Some(col) = meta
        .file_metadata()
        .schema_descr()
        .columns()
        .iter()
        .position(|c| c.name() == column)
    else {
        return (0..meta.num_row_groups()).collect();
    };
    let v = value.as_bytes();
    (0..meta.num_row_groups())
        .filter(|&i| match meta.row_group(i).column(col).statistics() {
            Some(Statistics::ByteArray(s)) => match (s.min_opt(), s.max_opt()) {
                (Some(lo), Some(hi)) => lo.data() <= v && v <= hi.data(),
                _ => true,
            },
            _ => true,
        })
        .collect()
}
```

The tests and the program (the tests are at the end of `src/lib.rs`; the program is `src/main.rs`):

```rust
#[cfg(test)]
mod tests {
    use super::*;
    use arrow::array::{Float64Array, RecordBatch, StringArray};
    use arrow::datatypes::{Field, Schema};
    use bytes::Bytes;
    use parquet::arrow::ArrowWriter;
    use parquet::file::properties::WriterProperties;
    use std::sync::Arc;

    /// Six rides sorted by city, written two rows to a row group.
    fn small_file() -> Bytes {
        let schema = Arc::new(Schema::new(vec![
            Field::new("city", DataType::Utf8, false),
            Field::new("fare_eur", DataType::Float64, false),
        ]));
        let batch = RecordBatch::try_new(
            schema.clone(),
            vec![
                Arc::new(StringArray::from(vec![
                    "Lisbon", "Lisbon", "Porto", "Porto", "Seville", "Seville",
                ])),
                Arc::new(Float64Array::from(vec![5.0, 7.0, 4.0, 6.0, 3.0, 9.0])),
            ],
        )
        .unwrap();
        let props = WriterProperties::builder()
            .set_max_row_group_row_count(Some(2))
            .build();
        let mut buf = Vec::new();
        let mut writer = ArrowWriter::try_new(&mut buf, schema, Some(props)).unwrap();
        writer.write(&batch).unwrap();
        writer.close().unwrap();
        Bytes::from(buf)
    }

    #[test]
    fn totals_per_city() {
        let t = fares_by_city(small_file(), &["city", "fare_eur"], None).unwrap();
        assert_eq!(t["Lisbon"], (12.0, 2));
        assert_eq!(t["Seville"], (12.0, 2));
    }

    #[test]
    fn statistics_pick_the_right_row_group() {
        let file = small_file();
        let meta = ParquetRecordBatchReaderBuilder::try_new(file.clone())
            .unwrap()
            .metadata()
            .clone();
        assert_eq!(meta.num_row_groups(), 3);
        let groups = row_groups_containing(&meta, "city", "Porto");
        assert_eq!(groups, vec![1]);
        let t = fares_by_city(file, &["city", "fare_eur"], Some(groups)).unwrap();
        assert_eq!(t.len(), 1);
        assert_eq!(t["Porto"], (10.0, 2));
    }
}
```

```rust
//! Chapter 3.2: read Parquet from Rust: the metadata, two columns out of eight, and only the row groups needed.

use ch3_2::{Totals, fares_by_city, row_groups_containing};
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
use std::error::Error;
use std::fs::File;
use std::time::Instant;

/// Milliseconds for the fastest and slowest of four runs.
fn timed(
    mut f: impl FnMut() -> Result<Totals, Box<dyn Error>>,
) -> Result<(f64, f64), Box<dyn Error>> {
    let mut times = Vec::new();
    for _ in 0..4 {
        let t0 = Instant::now();
        f()?;
        times.push(t0.elapsed().as_secs_f64() * 1000.0);
    }
    let lo = times.iter().copied().fold(f64::MAX, f64::min);
    Ok((lo, times.iter().copied().fold(0.0, f64::max)))
}

fn main() -> Result<(), Box<dyn Error>> {
    let path = "../../python/data/rides.parquet";
    let meta = ParquetRecordBatchReaderBuilder::try_new(File::open(path)?)?
        .metadata()
        .clone();
    println!(
        "1. {path}: {} rows in {} row group(s), written by {}",
        meta.file_metadata().num_rows(),
        meta.num_row_groups(),
        meta.file_metadata().created_by().unwrap_or("?")
    );
    for col in meta.row_group(0).columns() {
        println!(
            "   {:<13} {:<7} {:>9} bytes stored, {:>9} before compression",
            col.column_path().string(),
            format!("{:?}", col.compression()),
            col.compressed_size(),
            col.uncompressed_size()
        );
    }

    let two = ["city", "fare_eur"];
    let all = [
        "ride_id",
        "city",
        "start",
        "distance_km",
        "duration_min",
        "fare_eur",
        "payment",
        "rating",
    ];
    println!("2. mean fare by city, from two of the eight columns:");
    for (city, (sum, n)) in fares_by_city(File::open(path)?, &two, None)? {
        println!("   {city:<9} {n:>7} rides, mean {:.4}", sum / n as f64);
    }
    let (lo, hi) = timed(|| fares_by_city(File::open(path)?, &two, None))?;
    println!("   two columns:    {lo:6.1} to {hi:6.1} ms (4 runs)");
    let (lo, hi) = timed(|| fares_by_city(File::open(path)?, &all, None))?;
    println!("   all columns:    {lo:6.1} to {hi:6.1} ms (4 runs)");

    let sorted = "../../python/data/rides_sorted_by_city.parquet";
    let meta = ParquetRecordBatchReaderBuilder::try_new(File::open(sorted)?)?
        .metadata()
        .clone();
    let wanted = row_groups_containing(&meta, "city", "Seville");
    let t = fares_by_city(File::open(sorted)?, &two, Some(wanted.clone()))?;
    let (sum, n) = t.get("Seville").ok_or("no Seville rows")?;
    println!(
        "3. sorted file: read row groups {wanted:?} of {}; Seville {n} rides, mean {:.4}",
        meta.num_row_groups(),
        sum / *n as f64
    );
    let (lo, hi) = timed(|| fares_by_city(File::open(sorted)?, &two, Some(wanted.clone())))?;
    println!("   two row groups: {lo:6.1} to {hi:6.1} ms (4 runs)");
    Ok(())
}
```

Output (`cargo run --release` in `rust/ch3_2`, after `ch3_2_storage.py` has written the sorted file; the fourth of four runs), then `cargo test --release`:

```text
1. ../../python/data/rides.parquet: 1000000 rows in 1 row group(s), written by parquet-cpp-arrow version 26.0.1
   ride_id       SNAPPY    4276971 bytes stored,   8274562 before compression
   city          SNAPPY     380001 bytes stored,    379749 before compression
   start         SNAPPY    7644297 bytes stored,   8267378 before compression
   distance_km   SNAPPY    1455509 bytes stored,   1464327 before compression
   duration_min  SNAPPY    1257272 bytes stored,   1260577 before compression
   fare_eur      SNAPPY    1475999 bytes stored,   1485207 before compression
   payment       SNAPPY     152933 bytes stored,    152676 before compression
   rating        SNAPPY     477946 bytes stored,    479185 before compression
2. mean fare by city, from two of the eight columns:
   Lisbon     299855 rides, mean 6.3419
   Madrid     349767 rides, mean 7.0808
   Porto      150235 rides, mean 5.9302
   Seville     99963 rides, mean 5.6727
   Valencia   100180 rides, mean 6.0932
   two columns:      26.5 to   27.0 ms (4 runs)
   all columns:      59.6 to   60.8 ms (4 runs)
3. sorted file: read row groups [7, 8] of 10; Seville 99963 rides, mean 5.6727
   two row groups:    3.5 to    4.6 ms (4 runs)

test tests::statistics_pick_the_right_row_group ... ok
test tests::totals_per_city ... ok
```

Across the four runs, reading two columns took 26.5 to 37.2 ms, all eight 59.6 to 234.0 ms (one slow read; the others stayed under 77 ms), and the two Seville row groups 3.4 to 5.1 ms.

**Reading it.**

- **The footer describes the whole file before any data is read.** The rides file was written by PyArrow 26.0.1 (through pandas) as a single row group of a million rows, every column compressed with Snappy. A single row group is the worst case for min-max pruning: there is only one range per column, so nothing can be skipped. That is why the sorted copy was written with 100,000 rows per group.
- **“Before compression” is already encoded.** The `city` column takes only 379,749 bytes for a million values, under 3.1 bits each, before any compression. Parquet stored it with dictionary encoding: the five names once, then a small code per row, packed into as few bits as the five codes need. `distance_km`, with 2,301 distinct values, gets the same treatment. `ride_id` and `start`, nearly all distinct, are stored as plain 8-byte values and are the only columns compression shrinks much. For `city` and `payment`, Snappy made the stored bytes slightly larger than the encoded ones: compressing data that is already dense only adds overhead.
- **Reading two columns instead of eight halved the time.** The program asks the parquet crate for `city` and `fare_eur` only, and the other six columns are never decoded. The saving is less than six eighths because the columns differ in cost: `ride_id` and `start` dominate the file.
- **Skipping row groups by hand gives what DuckDB gave.** `row_groups_containing` compared "Seville" with each group's min and max, as bytes, which matches alphabetical order for these plain ASCII names, and picked groups 7 and 8. Reading only those took about 4 ms, the same order as DuckDB on the same file, and gave the same 99,963 rides and mean of €5.6727. A group without statistics has to be read, which is why the function keeps such groups rather than skipping them: a wrong skip would silently lose rows.
- **The tests pin down the skipping logic.** With two rows per row group and the cities sorted, Porto must be in group 1 and only group 1, and the totals from that group alone must be Porto's. If a future change to the comparison broke the pruning, the test would fail rather than the numbers quietly shrinking.

## Summary

- A CSV records neither its encoding, its delimiter, its missing-value markers, nor its date and number formats. Each has to be found by looking at the raw bytes and stated when reading. Quoted fields may contain delimiters, line breaks and quotes, so always use a real CSV reader.
- JSON nests records and lists; a table flattens them with `unnest` (fields to columns) and `explode` (list items to rows). Only Parquet brings column types back intact after a round trip.
- SQL describes the result, not the steps. Clauses are written `SELECT, FROM, WHERE, GROUP BY, HAVING, ORDER BY, LIMIT` but evaluated starting from `FROM`. DuckDB runs SQL directly on Parquet and CSV files.
- `NULL` means unknown: `= NULL` matches nothing, `count(column)` skips it, and `NOT IN` with a `NULL` in the list returns nothing. A join multiplies rows when the key repeats; check uniqueness and row counts. A point-in-time join takes the value valid at each row's time.
- Window functions compute a value per row from related rows: `lag` for the previous row, moving averages with `ROWS BETWEEN`, `rank` within `PARTITION BY` groups, shares of a total.
- A good API client identifies itself, caches with ETags, saves raw responses, follows cursors to the end, retries 429 and 5xx with waits (and jitter in production), never retries other 4xx, and validates what it parsed. A trend in fetched data can come from a change in the process that produced it.
- Storage layout decides what a query reads. Sorting lets min-max statistics skip row groups; partitioning skips whole files; row stores find single rows fast and column stores scan columns fast.

## Cheat sheet

| Task | Code |
| --- | --- |
| Read a European CSV | `pl.read_csv(io.StringIO(raw.decode("cp1252")), separator=";", null_values=["NA", "-", ""])` |
| Decimal comma with thousands dots | `.str.replace_all(".", "", literal=True).str.replace(",", ".").cast(pl.Float64)` |
| Day-first dates | `pl.col("date").str.to_date("%d/%m/%Y")` |
| Flatten nested JSON | `pl.read_ndjson(path).unnest("driver").explode("stops")` |
| Query a file with SQL | `duckdb.connect().sql("SELECT ... FROM 'data/rides.parquet'")` |
| Result as a Polars frame | `con.sql(query).pl()` |
| Count missing values in SQL | `count(*) - count(col)`, or `count(*) FILTER (col IS NULL)` |
| Safe anti-join | `WHERE NOT EXISTS (SELECT 1 FROM t WHERE t.k = r.k)` |
| Previous row, moving average | `lag(x) OVER (ORDER BY day)`, `avg(x) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)` |
| Top n per group | `QUALIFY row_number() OVER (PARTITION BY g ORDER BY x DESC) <= n` |
| Share of a group total | `x / sum(x) OVER (PARTITION BY g)` |
| Conditional GET | `request.add_header("If-None-Match", etag)`; a 304 means use the cache |
| Retry policy | 429: wait `Retry-After`; 5xx: wait `0.5 * 2**attempt` plus jitter; other 4xx: raise |
| Parquet with useful statistics | `df.sort("city").write_parquet(path, row_group_size=100_000, statistics=True)` |
| Partitioned dataset | `COPY (...) TO 'dir' (FORMAT parquet, PARTITION_BY (city))`; read with `hive_partitioning = true` |
| What a query read | `con.sql("EXPLAIN ANALYZE " + query)` |
| Rust: some columns, some row groups | `ParquetRecordBatchReaderBuilder::try_new(f)?.with_projection(mask).with_row_groups(groups)` |

## Exercises

**L1.1.** Write a query that returns, for Madrid, the number of rides and the mean distance for each payment method.

**L1.2.** Which city has the highest share of rides paid in cash? How much does that answer mean?

**L1.3.** Read `messy.csv` with `null_values=["NA", ""]`, leaving out `"-"`. What happens to the date column, and what does `strict=False` change?

**L2.4.** Find each city's busiest day and its number of rides, using a window function.

**L2.5.** Compute the mean rating for each payment method, the share of rides with no rating, and the mean you get if missing ratings are replaced with 0 using `coalesce(rating, 0)`. Which is right?

**L2.6.** From the cached PyPI index, find the first upload time of each Polars version, and the median number of days between consecutive versions in each year.

**L3.7.** Write the rides partitioned by city and month. How many files are there, and how many does a query for Porto in February read? Use `EXPLAIN ANALYZE` to find out.

**Answer sketches.** The numbers come from `ch3_2_exercise_check.py`, whose output is saved as `ch3_2_exercise_check.out`.

- **L1.1.** `SELECT payment, count(*), avg(distance_km) FROM rides WHERE city = 'Madrid' GROUP BY payment`. Card: 279,808 rides with a mean of 3.254 km; cash: 69,959 rides, 3.256 km. The distances are the same because the generator chose the payment method independently of everything else.
- **L1.2.** `avg(CASE WHEN payment = 'cash' THEN 1 ELSE 0 END)` per city gives Lisbon the highest share, 20.08%, but every city lies between 19.93% and 20.08%. The generator used 20% everywhere, and differences this small are what random variation produces with 100,000 to 350,000 rides per city. Ranking groups by a number without asking whether the differences exceed chance is one of the commonest errors in reporting; Part I's confidence intervals are the tool for it.
- **L1.3.** The date column stays text, because “-” is not a date, and `str.to_date` fails, reporting one value out of five it could not convert. `strict=False` turns that value into null and lets the program continue. That works here, but it would also turn a genuinely malformed date, such as 31/02/2026, into null without a word. Listing the missing-value markers you know about, and keeping strict parsing for everything else, makes unexpected values fail loudly.
- **L2.4.** First count rides per city and day in a CTE, then keep `row_number() OVER (PARTITION BY city ORDER BY rides DESC, day) = 1`. Lisbon's busiest day was 22 January (3,442 rides), Madrid's 16 March (4,058), Porto's 20 February (1,779), Seville's 14 February (1,175) and Valencia's 12 February (1,188). Ordering by `day` as well breaks ties the same way every run. DuckDB 2.0.1 refuses `QUALIFY` together with `GROUP BY ALL`, which is why the counting goes in a CTE.
- **L2.5.** Card: mean 2.9972, 15.01% missing; cash: 2.9983, 15.08% missing. With missing ratings replaced by 0, the means drop to 2.5475 and 2.5462. The first is right as the mean of the ratings given; the second invents a rating of 0 on a 1-to-5 scale for every rider who gave none, and lowers the mean by about 15% of 3. Whether riders who skip the rating are happier or unhappier than the rest is a separate question that no fill value can answer, and chapter [3.3](03-cleaning-data.md) is about it.
- **L2.6.** Group the files by version and take the earliest upload time, because the files of one version are uploaded over several minutes; then sort and take the difference between consecutive times. The median gap was 1.9 days in 2021, 3.1 in 2022, 3.4 in 2023, 5.1 in 2024, 7.3 in 2025 and 7.2 in 2026: a young project releasing almost daily, settling into a weekly rhythm.
- **L3.7.** Five cities times three months gives 15 files, such as `city=Lisbon/month=1/data_0.parquet`. The query for Porto in February counts 47,066 rides, and the plan reports `Total Files Read: 1`: both filters were applied to the folder names before any file was opened.

## Interview questions

**L1. What is the difference between `WHERE` and `HAVING`?** `WHERE` filters rows before they are grouped; `HAVING` filters groups after aggregation, so it can refer to aggregates such as `count(*)`. A condition on a plain column belongs in `WHERE`, where it also makes the query cheaper by discarding rows early.

**L1. A colleague's CSV loads with every number as text. What could cause it?** Decimal commas, thousands separators, a missing-value marker the reader does not know (“-”, “N/A”, “null”), units or currency symbols in the cells, stray spaces, or a total or comment row at the end of the file. Open the raw file, find the values that fail to convert, and state the formats explicitly.

**L1. Why store a dataset as Parquet rather than CSV, and when is CSV still the right choice?** Parquet keeps column types, compresses well, lets a reader skip columns it does not need, and stores statistics that let it skip rows. CSV is right for small data that people will open in a spreadsheet or text editor, and for handing data to a tool that reads nothing else.

**L2. What can go wrong with `WHERE x NOT IN (SELECT y FROM t)`?** If any `y` is `NULL`, every comparison becomes unknown and the query returns no rows. Use `NOT EXISTS` with a correlated subquery, or an anti-join, which behave as intended when `NULL`s are present.

**L2. After adding a join, a revenue total is 60% higher than it should be. What happened, and how do you check?** The join key is almost certainly not unique on the joined side, so some rows were duplicated. Count rows before and after the join, and count rows per key on the joined table (`GROUP BY key HAVING count(*) > 1`). If the duplicates are versions over time, such as tariffs, the fix is a point-in-time join that keeps the version valid for each row.

**L2. What is a window function, and how does it differ from `GROUP BY`?** `GROUP BY` collapses each group into one row. A window function keeps every row and adds a value computed from a set of related rows: the previous row (`lag`), a running total, a moving average, or a rank within a group. Typical uses are day-over-day changes, top-n per group and shares of a total.

**L2. How would you write a reliable client for a paginated, rate-limited API?** Follow the cursor or next link until it ends; set timeouts; retry 429 after the `Retry-After` delay and 5xx with exponential backoff plus jitter, up to a limit; raise immediately on other 4xx; save each raw page with the time it was fetched, so that a failure can resume from the last page and parsing can be redone offline; use conditional requests where the API supports them; and check counts at the end.

**L3. Analysts filter event data by date and country. How would you lay out the Parquet files?** Partition by date, at day or month level depending on volume, so that most queries open only the files they need. Within each file, sort by country so that min-max statistics can skip row groups. Aim for files in the hundreds of megabytes, and compact small files regularly. Do not partition by country as well if that would create many tiny files.

**L3. When would you choose PostgreSQL over DuckDB or a data warehouse, and the other way round?** PostgreSQL, a row store, is built for many concurrent small reads and writes with transactions: an application's live data. DuckDB and warehouses such as BigQuery or Snowflake are column stores built for scans and aggregates over many rows: analysis, reporting and building training data. Most organizations run both and copy data from the first to the second on a schedule.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1 | RFC 4180, “Common Format and MIME Type for Comma-Separated Values (CSV) Files” | The nearest thing CSV has to a standard, including the quoting rules |
| L1 | DuckDB documentation, the SQL introduction (duckdb.org) | A short, runnable tour of SQL in the database this chapter uses |
| L2 | Markus Winand, *Use The Index, Luke!* (free at use-the-index-luke.com) | How database indexes work, and why a lookup by primary key takes microseconds |
| L2 | RFC 9110, “HTTP Semantics” | The meaning of status codes, ETags, conditional requests and `Retry-After` |
| L2 | PyPI documentation, the JSON API and Index API pages (docs.pypi.org) | The API used here, and why the older `releases` key is deprecated |
| L2 | Apache Parquet documentation, the file format pages (parquet.apache.org) | Row groups, column chunks, pages, encodings and statistics |
| L3 | Martin Kleppmann and Chris Riccomini, *Designing Data-Intensive Applications*, 2nd edition (O'Reilly, 2026), chapter 4 on storage and retrieval | Row and column storage, B-trees and the trade-offs behind every database |
| L3 | Daniel Abadi, Peter Boncz and Stavros Harizopoulos, “The Design and Implementation of Modern Column-Oriented Database Systems”, *Foundations and Trends in Databases* (2013) | Why column stores are fast at analytics, in depth |
| L3 | Mark Raasveldt and Hannes Mühleisen, “DuckDB: an Embeddable Analytical Database”, SIGMOD 2019 | The design of the database used throughout this part |

---

[Contents](../README.md) · [Part III](README.md) · [← 3.1 What data is](01-what-data-is.md) · [3.3 Cleaning data →](03-cleaning-data.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
