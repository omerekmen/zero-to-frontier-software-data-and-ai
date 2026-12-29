\set QUIET on
\set ECHO queries
CREATE EXTENSION pageinspect;

-- The list of the million rides, as PostgreSQL has built it. How many pages lie on each step?
SELECT btpo_level AS steps_above_the_leaves, count(*) AS pages, round(avg(live_items)) AS entries
FROM generate_series(1, pg_relation_size('rides_pkey') / 8192 - 1) AS page,
     bt_page_stats('rides_pkey', page)
GROUP BY btpo_level
ORDER BY btpo_level DESC;

-- And where does ride 654,321 stand?
SELECT ctid AS place, * FROM rides WHERE ride = 654321;
