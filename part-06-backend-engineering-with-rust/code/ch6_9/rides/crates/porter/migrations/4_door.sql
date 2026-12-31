-- The door. Whoever steals all of these tables finds nothing with which he could come in.

CREATE TABLE people (
    person   integer PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    name     text    NOT NULL CHECK (name <> ''),
    phone    text    UNIQUE,                                 -- nothing here means: she comes with a key
    courier  text    UNIQUE REFERENCES couriers,             -- he drives for us
    handle   uuid    NOT NULL UNIQUE DEFAULT gen_random_uuid()  -- so her phone calls her. It tells nothing
);

CREATE TABLE belongs (                                       -- who is what, and for which account?
    person   integer NOT NULL REFERENCES people ON DELETE CASCADE,
    guest    integer NOT NULL REFERENCES guests,
    role     text    NOT NULL CHECK (role IN ('guest', 'reception', 'manager')),
    PRIMARY KEY (person, guest)
);
CREATE INDEX belongs_guest ON belongs (guest);

CREATE TABLE programs (
    program  text    PRIMARY KEY,
    guest    integer NOT NULL REFERENCES guests,
    key      text    UNIQUE,                                 -- the name of its key. An old program has none
    half     jsonb,                                          -- the public half of it
    CHECK ((key IS NULL) = (half IS NULL))
);

CREATE TABLE keys (
    name     bytea   PRIMARY KEY,
    person   integer NOT NULL REFERENCES people ON DELETE CASCADE,
    half     jsonb   NOT NULL,                               -- the public half, and how often it was used
    label    text    NOT NULL,                               -- so she finds it again: "my old phone"
    made     timestamptz NOT NULL DEFAULT now(),
    used     timestamptz
);
CREATE INDEX keys_person ON keys (person);

CREATE TABLE spares (                                        -- for the day on which her phone is gone
    person   integer NOT NULL REFERENCES people ON DELETE CASCADE,
    seal     bytea   NOT NULL,                               -- not the code itself
    PRIMARY KEY (person, seal)
);

CREATE TABLE waits (                                         -- the long way to a new key
    person   integer PRIMARY KEY REFERENCES people ON DELETE CASCADE,
    opens    timestamptz NOT NULL
);

CREATE TABLE badges (
    seal     bytea   PRIMARY KEY CHECK (length(seal) = 32),  -- not the badge itself
    person   integer REFERENCES people ON DELETE CASCADE,
    program  text    REFERENCES programs ON DELETE CASCADE,
    guest    integer REFERENCES guests,
    proof    text    NOT NULL CHECK (proof IN ('word', 'digits', 'paper', 'key')),
    proved   timestamptz NOT NULL DEFAULT now(),
    seen     timestamptz NOT NULL DEFAULT now(),
    until    timestamptz NOT NULL,                           -- then it is over, whatever happens
    idle     interval    NOT NULL,                           -- and also if nobody uses it for so long
    CHECK (num_nonnulls(person, program) = 1)
);
CREATE INDEX badges_person ON badges (person);
CREATE INDEX badges_until ON badges (until);

CREATE TABLE journal (                                       -- nobody changes a line of it
    at       timestamptz NOT NULL DEFAULT now(),
    person   integer,
    guest    integer,
    what     text    NOT NULL,
    about    text    NOT NULL DEFAULT ''
);
CREATE INDEX journal_guest ON journal (guest, at);
CREATE INDEX journal_person ON journal (person, at);

-- Until today, a badge was a word, and it stood here so that everybody could read it. The programs of
-- the hotels keep theirs for thirty days more. But from now on, only its seal stands in our tables.
INSERT INTO programs (program, guest) SELECT 'old-' || guest, guest FROM guests;
INSERT INTO badges (seal, program, guest, proof, until, idle)
    SELECT sha256(convert_to(badge, 'UTF8')), 'old-' || guest, guest, 'word',
           now() + interval '30 days', interval '30 days'
    FROM guests;
UPDATE guests SET badge = 'gone-' || guest;

-- Whoever takes something away at the door, and with whichever program: the table itself rings.
CREATE FUNCTION ring_at_the_door() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF tg_table_name = 'badges' THEN
        PERFORM pg_notify('door', 'badge ' || encode(old.seal, 'hex'));
    ELSE
        PERFORM pg_notify('door', 'person ' || old.person);
    END IF;
    RETURN NULL;
END $$;

CREATE TRIGGER badges_ring AFTER DELETE OR UPDATE OF person, program, guest, proof, proved, until ON badges
    FOR EACH ROW EXECUTE FUNCTION ring_at_the_door();
CREATE TRIGGER belongs_ring AFTER DELETE OR UPDATE ON belongs
    FOR EACH ROW EXECUTE FUNCTION ring_at_the_door();
CREATE TRIGGER people_ring AFTER DELETE OR UPDATE OF courier ON people
    FOR EACH ROW EXECUTE FUNCTION ring_at_the_door();
