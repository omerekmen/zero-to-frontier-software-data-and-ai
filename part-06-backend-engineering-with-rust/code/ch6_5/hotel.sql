SELECT thing, things.day, what, deliveries.thing IS NULL AS nobody_asked
FROM guests
JOIN rides USING (guest)
JOIN things USING (ride)
LEFT JOIN deliveries USING (thing)
WHERE badge = %s
ORDER BY thing;
