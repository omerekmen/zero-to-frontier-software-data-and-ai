//! Fatma: values that never change, and functions that make new ones.

pub enum Ride {
    City { km: u32 },
    Airport { km: u32 },
    Cancelled,
}

impl Ride {
    /// In cents. A cancelled ride has no price at all.
    pub fn price(&self) -> Option<u64> {
        match self {
            Ride::City { km } => Some(325 + 95 * u64::from(*km)),
            Ride::Airport { .. } => Some(2000),
            Ride::Cancelled => None,
        }
    }
}

pub fn payout(rides: &[Ride]) -> u64 {
    let (total, number) = rides
        .iter()
        .filter_map(Ride::price)
        .fold((0, 0), |(total, number), price| (total + price, number + 1));
    let bonus = if number >= 5 { 1000 } else { 0 };
    total * 80 / 100 + bonus
}
