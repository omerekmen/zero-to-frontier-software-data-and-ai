//! What lies on the shelf, for how long, and what does it cost to bring it home?
//!
//! These are the rules from chapter 5.13. They need no phone, no file and no network.

use words::{Cents, Day, Ride};

/// So many days, we keep what was found.
pub const KEEP: u32 = 90;
/// What it costs to bring something home, without the way.
pub const START: u32 = 500;
/// And for every kilometre.
pub const PER_KILOMETRE: u32 = 110;

/// Something that was left in a car.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Found {
    /// What is it?
    pub what: String,
    /// In which ride was it left behind?
    pub ride: Ride,
    /// On which day did we find it?
    pub day: Day,
}

impl Found {
    /// Is it still there?
    #[must_use]
    pub fn on_the_shelf(&self, today: Day) -> bool {
        today.0.saturating_sub(self.day.0) < KEEP
    }
}

/// What does it cost to bring one thing home?
#[must_use]
pub fn bring_home(metres: u32) -> Cents {
    Cents(START + PER_KILOMETRE * metres / 1_000)
}

#[cfg(test)]
mod tests {
    use super::{Found, bring_home};
    use words::{Cents, Day, Ride};

    #[test]
    fn it_stays_for_ninety_days() {
        let umbrella = Found {
            what: "black umbrella".into(),
            ride: Ride(7),
            day: Day(10),
        };
        assert!(umbrella.on_the_shelf(Day(99)));
        assert!(!umbrella.on_the_shelf(Day(100)));
    }

    #[test]
    fn the_way_costs_something() {
        assert_eq!(bring_home(0), Cents(500));
        assert_eq!(bring_home(2_000), Cents(720));
        assert_eq!(bring_home(2_500), Cents(775));
    }
}
