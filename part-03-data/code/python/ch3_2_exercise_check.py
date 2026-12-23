"""Chapter 3.2: computes the answers that the exercise sketches quote."""

import io
import json
import shutil
from pathlib import Path

import duckdb
import polars as pl

con = duckdb.connect()
con.sql("CREATE VIEW rides AS SELECT * FROM 'data/rides.parquet'")

# L1.1 Rides and mean distance per payment method in Madrid
print("L1.1")
print(
    con.sql("""
SELECT payment, count(*) AS rides, round(avg(distance_km), 3) AS mean_km
FROM rides WHERE city = 'Madrid' GROUP BY payment ORDER BY payment
""")
)

# L1.2 Share of cash rides per city
print("L1.2")
print(
    con.sql("""
SELECT city, round(100 * avg(CASE WHEN payment = 'cash' THEN 1 ELSE 0 END), 2) AS pct_cash
FROM rides GROUP BY city ORDER BY pct_cash DESC
""")
)

# L1.3 Reading messy.csv without '-' among the null values
text = Path("data/messy.csv").read_bytes().decode("cp1252")
df = pl.read_csv(
    io.StringIO(text),
    separator=";",
    null_values=["NA", ""],
    schema_overrides={"fare": pl.String},
)
print(f"L1.3 date column read as {df['date'].dtype}, values {df['date'].to_list()}")
try:
    df.with_columns(pl.col("date").str.to_date("%d/%m/%Y"))
except pl.exceptions.InvalidOperationError as e:
    print(f"     to_date fails: {type(e).__name__}: {str(e).splitlines()[0][:70]}")
lenient = df.with_columns(pl.col("date").str.to_date("%d/%m/%Y", strict=False))["date"]
print(f"     with strict=False: {[str(d) for d in lenient.to_list()]}")

# L2.4 Busiest day in each city
print("L2.4")
print(
    con.sql("""
WITH daily AS (SELECT city, CAST(start AS DATE) AS day, count(*) AS rides FROM rides GROUP BY ALL)
SELECT city, day, rides FROM daily
QUALIFY row_number() OVER (PARTITION BY city ORDER BY rides DESC, day) = 1
ORDER BY city
""")
)

# L2.5 Mean rating, and the wrong way to handle the missing ones
print("L2.5")
print(
    con.sql("""
SELECT payment,
       round(avg(rating), 4)              AS mean_rating,
       round(avg(coalesce(rating, 0)), 4) AS with_missing_as_zero,
       round(100 * avg(CASE WHEN rating IS NULL THEN 1 ELSE 0 END), 2) AS pct_missing
FROM rides GROUP BY payment ORDER BY payment
""")
)

# L2.6 From the cached PyPI index: days between consecutive versions, per year
index = json.loads(Path("data/pypi_polars.json").read_bytes())
first_upload = (
    pl.DataFrame(
        [
            {"filename": f["filename"], "uploaded": f["upload-time"]}
            for f in index["files"]
        ]
    )
    .with_columns(
        pl.col("uploaded").str.to_datetime(time_zone="UTC"),
        version=pl.col("filename").str.extract(r"^polars-(.+?)(?:\.tar\.gz|-)", 1),
    )
    .filter(pl.col("uploaded") < pl.datetime(2026, 12, 1, time_zone="UTC"))
    .group_by("version")
    .agg(pl.col("uploaded").min())
    .sort("uploaded")
    .with_columns(gap_days=pl.col("uploaded").diff().dt.total_seconds() / 86400)
)
gaps = first_upload.group_by(year=pl.col("uploaded").dt.year()).agg(
    versions=pl.len(), median_gap_days=pl.col("gap_days").median().round(1)
)
print("L2.6", dict(gaps.sort("year").select("year", "median_gap_days").iter_rows()))

# L3.7 Partition by city and month
out = Path("data/rides_by_city_month")
shutil.rmtree(out, ignore_errors=True)
con.sql(
    f"COPY (SELECT *, month(start) AS month FROM rides) TO '{out}' (FORMAT parquet, PARTITION_BY (city, month))"
)
files = sorted(str(p.relative_to(out)) for p in out.rglob("*.parquet"))
print(f"L3.7 {len(files)} files, e.g. {files[:2]}")
q = f"""SELECT count(*) FROM read_parquet('{out}/*/*/*.parquet', hive_partitioning = true)
        WHERE city = 'Porto' AND month = 2"""
plan = "\n".join(r[1] for r in con.sql("EXPLAIN ANALYZE " + q).fetchall())
scanned = [
    line.strip()
    for line in plan.splitlines()
    if "Files Read" in line or "Total Files" in line
]
print(
    f"     Porto in February: {con.sql(q).fetchall()[0][0]} rides; plan says {scanned}"
)
