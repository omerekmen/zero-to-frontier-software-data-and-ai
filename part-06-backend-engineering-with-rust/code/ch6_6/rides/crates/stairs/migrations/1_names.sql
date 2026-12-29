-- As it is today. The name of a courier is his key.
CREATE TABLE couriers (
    courier  text    PRIMARY KEY,
    phone    text    NOT NULL UNIQUE
);

CREATE TABLE deliveries (
    thing    integer PRIMARY KEY,
    courier  text    REFERENCES couriers
);
