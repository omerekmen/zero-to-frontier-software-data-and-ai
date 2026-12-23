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
