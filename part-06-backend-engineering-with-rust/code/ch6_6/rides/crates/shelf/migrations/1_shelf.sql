-- The shelf of Rides. Every fact stands in one place, and every place has a name that never changes.

CREATE TABLE guests (
    guest    integer PRIMARY KEY,
    badge    text    NOT NULL UNIQUE,
    metres   integer NOT NULL CHECK (metres >= 0)      -- from our office to her door
);

CREATE TABLE rides (
    ride     integer PRIMARY KEY,
    guest    integer NOT NULL REFERENCES guests,
    day      date    NOT NULL,
    district text    NOT NULL                          -- where it began
);

CREATE TABLE things (
    thing    integer PRIMARY KEY,
    ride     integer NOT NULL REFERENCES rides,
    day      date    NOT NULL,                         -- when we found it
    what     text    NOT NULL CHECK (what <> '')
);

CREATE TABLE couriers (
    courier  text    PRIMARY KEY,
    phone    text    NOT NULL UNIQUE
);

CREATE TABLE deliveries (
    thing    integer PRIMARY KEY REFERENCES things,    -- so nothing can go home twice
    day      date    NOT NULL,
    ring     text    NOT NULL,                         -- the name at the bell
    floor    integer,                                  -- nothing here means: he did not say it
    cents    integer NOT NULL CHECK (cents >= 0),
    courier  text    REFERENCES couriers               -- nothing here means: nobody is on his way yet
);

-- The lists of the shelf. The keys have their own ones already. Each of these is there because of a question.
CREATE INDEX rides_guest_ride ON rides (guest, ride);    -- what belongs to this guest?
CREATE INDEX things_ride ON things (ride);               -- what was left in this ride?
