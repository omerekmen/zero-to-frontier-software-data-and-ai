//! Fatma's part, as she wrote it before Rui began to count in metres.

use prices::price;

/// What a hotel pays for the rides of its guests, in cents.
pub fn month(rides: &[f64]) -> u32 {
    rides.iter().map(|&kilometres| price(kilometres)).sum()
}
