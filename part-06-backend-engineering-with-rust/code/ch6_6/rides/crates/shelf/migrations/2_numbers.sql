-- Whoever puts something on the shelf needs the next number. He holds this row until his work is
-- stored. So the numbers come in the order of the commits, and nobody can see 6 before 5.
CREATE TABLE numbers (
    what  text    PRIMARY KEY,
    last  integer NOT NULL
);

INSERT INTO numbers SELECT 'thing', coalesce(max(thing), 0) FROM things;
