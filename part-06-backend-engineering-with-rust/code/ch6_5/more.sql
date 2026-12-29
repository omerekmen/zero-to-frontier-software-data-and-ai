\set QUIET on
\set ECHO queries
-- Exercise 2: who has forgotten the most?
SELECT badge, count(*) AS rides, count(thing) AS things
FROM guests
JOIN rides USING (guest)
LEFT JOIN things USING (ride)
GROUP BY badge
ORDER BY things DESC
LIMIT 3;

-- Exercise 3: the hotel moves, and then the table is built anew, in the order of its keys.
UPDATE guests SET metres = 3100 WHERE guest = 9;
SELECT ctid, badge FROM guests WHERE guest = 9;
REPACK guests USING INDEX guests_pkey;
SELECT ctid, badge FROM guests WHERE guest = 9;
