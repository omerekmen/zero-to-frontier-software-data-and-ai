//! Who has booked which ride?

use std::collections::HashMap;
use words::{Guest, Ride};

/// All rides that have ever been booked.
#[derive(Debug, Default)]
pub struct Trips {
    guests: HashMap<Ride, Guest>,
}

impl Trips {
    /// Writes down a new ride.
    pub fn add(&mut self, ride: Ride, guest: Guest) {
        self.guests.insert(ride, guest);
    }

    /// Whose ride was it?
    #[must_use]
    pub fn guest_of(&self, ride: Ride) -> Option<Guest> {
        self.guests.get(&ride).copied()
    }
}

#[cfg(test)]
mod tests {
    use super::Trips;
    use words::{Guest, Ride};

    #[test]
    fn a_ride_belongs_to_one_guest() {
        let mut trips = Trips::default();
        trips.add(Ride(7), Guest(1));
        assert_eq!(trips.guest_of(Ride(7)), Some(Guest(1)));
        assert_eq!(trips.guest_of(Ride(8)), None);
    }
}
