//! Money is a value: one coin of 2 euros is as good as another.

use std::fmt;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Currency {
    Eur,
    Chf,
}

/// The fields are private, so money only comes out of `Money::new`, and never below zero.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct Money {
    cents: u64,
    currency: Currency,
}

impl Money {
    #[must_use]
    pub fn new(cents: u64, currency: Currency) -> Self {
        Self { cents, currency }
    }

    #[must_use]
    pub fn euros(cents: u64) -> Self {
        Self::new(cents, Currency::Eur)
    }

    #[must_use]
    pub fn cents(self) -> u64 {
        self.cents
    }

    /// Nobody can add euros and francs without a rate.
    #[must_use]
    pub fn plus(self, other: Self) -> Option<Self> {
        (self.currency == other.currency)
            .then(|| Self::new(self.cents + other.cents, self.currency))
    }

    #[must_use]
    pub fn less(self, percent: u64) -> Self {
        Self::new(self.cents - self.cents * percent / 100, self.currency)
    }

    /// The parts always add up to the whole.
    #[must_use]
    pub fn split(self, people: u64) -> Vec<Self> {
        let (part, rest) = (self.cents / people, self.cents % people);
        (0..people)
            .map(|place| Self::new(part + u64::from(place < rest), self.currency))
            .collect()
    }
}

impl fmt::Display for Money {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        let name = match self.currency {
            Currency::Eur => "EUR",
            Currency::Chf => "CHF",
        };
        write!(f, "{}.{:02} {name}", self.cents / 100, self.cents % 100)
    }
}
