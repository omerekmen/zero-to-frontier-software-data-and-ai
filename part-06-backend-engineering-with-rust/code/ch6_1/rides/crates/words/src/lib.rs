//! The words that all parts of Rides share. This crate knows nobody.

use std::fmt;

/// Somebody who has booked a ride.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Guest(pub u32);

/// The number of a ride.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Ride(pub u32);

/// The number of something that was left in a car.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Thing(pub u32);

/// Days, counted from the first day of Rides.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub struct Day(pub u32);

/// Money. There is no half cent.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Cents(pub u32);

impl fmt::Display for Cents {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}.{:02} euros", self.0 / 100, self.0 % 100)
    }
}

#[cfg(test)]
mod tests {
    use super::Cents;

    #[test]
    fn money_is_easy_to_read() {
        assert_eq!(Cents(720).to_string(), "7.20 euros");
        assert_eq!(Cents(5).to_string(), "0.05 euros");
    }
}
