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
