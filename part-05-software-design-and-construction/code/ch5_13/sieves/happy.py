"""The tests that one writes when one is content: everything goes well."""

from lost import Day, Guest, Ride, Thing, Trip, answer, bring_home, days_left

TRIPS = [Trip(Ride(7), Guest(1)), Trip(Ride(8), Guest(2))]
THINGS = [Thing(Ride(7), "umbrella", Day(10), fetched=False)]

assert answer(TRIPS, THINGS, Ride(7), Guest(1), Day(12)) == ["umbrella"]
assert days_left(THINGS[0], Day(12)) == 88
assert bring_home(1, 2000) == 720
