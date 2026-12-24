//! Three kinds of numbers that nobody can mix up any more.

use std::fmt;
use std::iter::Sum;

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Cents(pub u64);

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Km(pub u64);

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Seconds(pub u64);

impl Cents {
    /// A part of an amount, rounded down.
    ///
    /// ```
    /// use museum::units::Cents;
    ///
    /// assert_eq!(Cents(325).percent(125), Cents(406));
    /// ```
    pub fn percent(self, percent: u64) -> Cents {
        Cents(self.0 * percent / 100)
    }
}

impl Sum for Cents {
    fn sum<I: Iterator<Item = Cents>>(amounts: I) -> Cents {
        Cents(amounts.map(|amount| amount.0).sum())
    }
}

impl fmt::Display for Cents {
    fn fmt(&self, out: &mut fmt::Formatter) -> fmt::Result {
        out.pad(&format!("{}.{:02}", self.0 / 100, self.0 % 100))
    }
}
