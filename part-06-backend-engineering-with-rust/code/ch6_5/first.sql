\set QUIET on
\set ECHO queries
\pset null '-'

-- Which things have our guests forgotten in the whole year, and which did nobody ever ask for?
SELECT thing, things.day, what, deliveries.thing IS NULL AS nobody_asked
FROM guests
JOIN rides USING (guest)
JOIN things USING (ride)
LEFT JOIN deliveries USING (thing)
WHERE badge = 'hotel-harbour'
ORDER BY thing
LIMIT 5;

-- And how many are they?
SELECT count(*) AS forgotten, count(*) FILTER (WHERE deliveries.thing IS NULL) AS nobody_asked
FROM guests
JOIN rides USING (guest)
JOIN things USING (ride)
LEFT JOIN deliveries USING (thing)
WHERE badge = 'hotel-harbour';

-- Where does the hotel stand? The hotel moves, and we look again.
SELECT ctid, * FROM guests WHERE badge = 'hotel-harbour';
UPDATE guests SET metres = 3100 WHERE badge = 'hotel-harbour' RETURNING guest, metres;
SELECT ctid, * FROM guests WHERE badge = 'hotel-harbour';

-- Nobody can bring home the same thing twice, and nobody can find something in a ride that never was.
SELECT thing, day, ring, floor FROM deliveries ORDER BY thing LIMIT 1;
INSERT INTO deliveries VALUES (6, '2026-12-29', 'Costa', 3, 720, 'Rui');
INSERT INTO things VALUES (50000, 1000001, '2026-12-29', 'grey hat');
