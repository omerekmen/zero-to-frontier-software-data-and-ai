-- Where were the cars? `trails.py cassandra` gives this to a Cassandra of our own.

CREATE KEYSPACE rides WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

-- One drawer for each car and day. Inside of it, everything stands in the order of time.
CREATE TABLE rides.trails (
    car   int,
    day   date,
    at    time,
    east  int,
    north int,
    speed float,
    PRIMARY KEY ((car, day), at)
);

INSERT INTO rides.trails (car, day, at, east, north, speed) VALUES (7, '2026-12-30', '08:00:00', 482, 311, 31.5);
INSERT INTO rides.trails (car, day, at, east, north, speed) VALUES (7, '2026-12-30', '08:00:10', 484, 311, 38.0);
INSERT INTO rides.trails (car, day, at, east, north, speed) VALUES (7, '2026-12-30', '08:00:20', 487, 312, 12.5);
INSERT INTO rides.trails (car, day, at, east, north, speed) VALUES (9, '2026-12-30', '08:00:03', 120, 75, 50.0);

-- Whose, and from when till when? This is what the table is made for.
SELECT at, east, north, speed FROM rides.trails
WHERE car = 7 AND day = '2026-12-30' AND at >= '08:00:10' AND at < '08:10:00';

-- Who was quick? Nobody can answer this from the drawers.
SELECT car, at, speed FROM rides.trails WHERE speed > 30;

-- For another question, there is another table, and every row is written twice.
CREATE TABLE rides.at_the_same_time (
    minute timestamp,
    car    int,
    speed  float,
    PRIMARY KEY ((minute), car)
);
