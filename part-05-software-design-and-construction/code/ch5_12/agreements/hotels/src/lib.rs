//! A hotel pays for its guests at the end of the month. This part belongs to Fatma.

use prices::{Metres, price};

/// What a hotel pays for the rides of its guests, in cents.
///
/// ```
/// use hotels::month;
/// use prices::Metres;
///
/// assert_eq!(month(&[Metres(2500), Metres(10_000)]), 525 + 1350);
/// ```
pub fn month(rides: &[Metres]) -> u32 {
    rides.iter().map(|&way| price(way)).sum()
}
