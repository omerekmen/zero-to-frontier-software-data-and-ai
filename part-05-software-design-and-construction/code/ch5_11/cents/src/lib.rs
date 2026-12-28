#![doc = include_str!("../README.md")]
#![deny(missing_docs, rustdoc::broken_intra_doc_links)]

use std::fmt;
use std::iter::Sum;
use std::ops::Add;

/// Money, as a whole number of cents, see decision 2.
///
/// ```
/// use cents::Cents;
///
/// let right = Cents(250) + Cents(275);
/// ```
///
/// Nobody can add euros by mistake. The compiler refuses it, and this example proves it:
///
/// ```compile_fail,E0308
/// use cents::Cents;
///
/// let wrong = Cents(250) + 2.75;
/// ```
///
/// Only at the very end, a number with a point becomes money, with [`Cents::from_euros`].
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, PartialOrd, Ord)]
pub struct Cents(pub i64);

impl Cents {
    /// Reads what a person has typed, for example `5.25`. More than two digits are a mistake.
    ///
    /// ```
    /// use cents::Cents;
    ///
    /// assert_eq!(Cents::from_euros("5.25"), Some(Cents(525)));
    /// assert_eq!(Cents::from_euros("5"), Some(Cents(500)));
    /// assert_eq!(Cents::from_euros("5.255"), None);
    /// ```
    pub fn from_euros(typed: &str) -> Option<Self> {
        let (euros, cents) = typed.split_once('.').unwrap_or((typed, "00"));
        let digits = |text: &str| !text.is_empty() && text.bytes().all(|b| b.is_ascii_digit());
        if !digits(euros) || !digits(cents) || cents.len() != 2 {
            return None;
        }
        let euros: i64 = euros.parse().ok()?;
        euros
            .checked_mul(100)?
            .checked_add(cents.parse().ok()?)
            .map(Self)
    }
}

impl Add for Cents {
    type Output = Self;

    fn add(self, other: Self) -> Self {
        Self(self.0 + other.0)
    }
}

impl Sum for Cents {
    fn sum<I: Iterator<Item = Self>>(all: I) -> Self {
        all.fold(Self(0), Add::add)
    }
}

impl fmt::Display for Cents {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        let sign = if self.0 < 0 { "-" } else { "" };
        let cents = self.0.unsigned_abs();
        write!(out, "{sign}{}.{:02} EUR", cents / 100, cents % 100)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn writes_small_and_negative_sums() {
        assert_eq!(Cents(5).to_string(), "0.05 EUR");
        assert_eq!(Cents(-525).to_string(), "-5.25 EUR");
    }

    #[test]
    fn refuses_what_is_no_price() {
        for typed in [
            "",
            ".",
            "5.",
            ".5",
            "5.5",
            "-5.25",
            "5,25",
            "5.2x",
            "92233720368547758080.00",
        ] {
            assert_eq!(Cents::from_euros(typed), None, "{typed}");
        }
    }
}
