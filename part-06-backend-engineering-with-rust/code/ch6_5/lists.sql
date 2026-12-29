-- The lists of the shelf. The keys have their own ones already. Each of these is there because of a question.
CREATE INDEX rides_guest_ride ON rides (guest, ride);    -- what belongs to this guest?
CREATE INDEX things_ride ON things (ride);               -- what was left in this ride?
