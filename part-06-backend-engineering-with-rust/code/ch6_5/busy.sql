\set QUIET on
\set ECHO queries
-- Nobody may work, wait or sleep for ever. From now on, this is true for everybody who comes as *rides*.
ALTER ROLE rides SET statement_timeout = '5s';
ALTER ROLE rides SET lock_timeout = '2s';
ALTER ROLE rides SET idle_in_transaction_session_timeout = '10s';

\set ECHO none
CREATE EXTENSION pg_stat_statements;
\o /dev/null
SELECT count(*) FROM rides WHERE guest = 9;
SELECT 'SELECT * FROM guests WHERE guest = ' || n FROM generate_series(1, 200) AS n \gexec
\o
\set ECHO queries

-- Which questions have cost the most time?
SELECT calls, round(total_exec_time) AS ms, rows, left(query, 60) AS question
FROM pg_stat_statements
WHERE query LIKE 'SELECT%'
ORDER BY total_exec_time DESC
LIMIT 2;
