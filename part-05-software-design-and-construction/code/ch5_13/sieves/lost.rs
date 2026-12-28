//! Something was left in the car. The guest would like to have it back.

#[derive(Clone, Copy, PartialEq, Eq)]
pub struct Ride(pub u32);
#[derive(Clone, Copy, PartialEq, Eq)]
pub struct Guest(pub u32);
#[derive(Clone, Copy, PartialEq, Eq)]
pub struct Day(pub i32); // counted from the first day of the year

pub const KEEP: i32 = 90; // days on our shelf
pub const START: i32 = 500; // cents for bringing it home
pub const PER_KILOMETRE: i32 = 110;

pub struct Trip {
    pub ride: Ride,
    pub guest: Guest,
}

pub struct Thing {
    pub ride: Ride,
    pub what: String,
    pub found: Day,
    pub fetched: bool,
}

pub fn on_the_shelf(thing: &Thing, today: Day) -> bool {
    !thing.fetched && today.0 - thing.found.0 < KEEP
}

pub fn is_mine(trips: &[Trip], ride: Ride, guest: Guest) -> bool {
    trips
        .iter()
        .any(|trip| trip.ride == ride && trip.guest == guest)
}

/// What this guest may see. For the rides of others, it is the same as for nothing at all.
pub fn answer(
    trips: &[Trip],
    things: &[Thing],
    ride: Ride,
    guest: Guest,
    today: Day,
) -> Vec<String> {
    if !is_mine(trips, ride, guest) {
        return vec![];
    }
    things
        .iter()
        .filter(|thing| thing.ride == ride && on_the_shelf(thing, today))
        .map(|thing| thing.what.clone())
        .collect()
}

pub fn days_left(thing: &Thing, today: Day) -> i32 {
    0.max(KEEP - (today.0 - thing.found.0))
}

/// Up to three pieces cost the same. For every further one, there is one euro more.
pub fn bring_home(pieces: i32, metres: i32) -> i32 {
    START + PER_KILOMETRE * metres / 1000 + 100 * 0.max(pieces - 3)
}
