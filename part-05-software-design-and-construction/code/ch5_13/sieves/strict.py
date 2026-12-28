"""The tests of somebody who asks what nobody has asked for."""

from lost import Day, Guest, Ride, Thing, Trip, answer, bring_home, days_left

TRIPS = [Trip(Ride(7), Guest(1)), Trip(Ride(8), Guest(2)), Trip(Ride(9), Guest(1))]
THINGS = [
    Thing(Ride(7), "umbrella", Day(10), fetched=False),
    Thing(Ride(7), "hat", Day(11), fetched=True),
    Thing(Ride(8), "phone", Day(10), fetched=False),
]

assert answer(TRIPS, THINGS, Ride(7), Guest(1), Day(12)) == ["umbrella"]
# the ride of somebody else, and a ride on which nothing was found
assert answer(TRIPS, THINGS, Ride(8), Guest(1), Day(12)) == []
assert answer(TRIPS, THINGS, Ride(9), Guest(1), Day(12)) == []
# the last day, and one day too late
assert answer(TRIPS, THINGS, Ride(7), Guest(1), Day(99)) == ["umbrella"]
assert answer(TRIPS, THINGS, Ride(7), Guest(1), Day(100)) == []
assert days_left(THINGS[0], Day(12)) == 88
assert days_left(THINGS[0], Day(200)) == 0
# three pieces cost the same as one, and the fourth one costs more
assert bring_home(1, 2000) == 720
assert bring_home(3, 2000) == 720
assert bring_home(4, 2000) == 820
