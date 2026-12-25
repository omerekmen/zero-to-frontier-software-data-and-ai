//! Billing: who has to pay what.

use crate::{NotPossible, money::Money};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Reason {
    Trip,
    LateNo,
}

/// The parts always add up to the amount, and nobody pays the same part twice.
#[derive(Clone, Debug)]
pub struct Bill {
    reason: Reason,
    amount: Money,
    parts: Vec<(Money, bool)>,
}

impl Bill {
    #[must_use]
    pub fn new(reason: Reason, amount: Money) -> Self {
        let parts = vec![(amount, false)];
        Self {
            reason,
            amount,
            parts,
        }
    }

    #[must_use]
    pub fn late_no() -> Self {
        Self::new(Reason::LateNo, Money::euros(400))
    }

    #[must_use]
    pub fn reason(&self) -> Reason {
        self.reason
    }

    #[must_use]
    pub fn amount(&self) -> Money {
        self.amount
    }

    #[must_use]
    pub fn parts(&self) -> usize {
        self.parts.len()
    }

    /// # Errors
    /// If somebody has already paid.
    pub fn split(&mut self, people: u64) -> Result<(), NotPossible> {
        if self.parts.iter().any(|(_, paid)| *paid) {
            return Err(NotPossible("somebody has already paid"));
        }
        let parts = self.amount.split(people);
        self.parts = parts.into_iter().map(|part| (part, false)).collect();
        Ok(())
    }

    /// # Errors
    /// If this part does not exist, or has already been paid.
    pub fn pay(&mut self, part: usize) -> Result<Money, NotPossible> {
        match self.parts.get_mut(part) {
            Some((money, paid @ false)) => {
                *paid = true;
                Ok(*money)
            }
            _ => Err(NotPossible("there is nothing to pay here")),
        }
    }
}
