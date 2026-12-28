//! The price of a ride. This part belongs to Rui.

/// A way in metres. Nobody can take it for kilometres.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Metres(pub u32);

const START: u32 = 250; // cents
const PER_KILOMETRE: u32 = 110;

/// What a guest pays, in cents.
///
/// ```
/// use prices::{Metres, price};
///
/// assert_eq!(price(Metres(2500)), 525);
/// ```
pub fn price(way: Metres) -> u32 {
    START + PER_KILOMETRE * way.0 / 1000
}

/// One euro for the driver, for every ten kilometres.
#[expect(dead_code, reason = "the bonus comes back on March 1, ask Fatma")]
fn bonus(way: Metres) -> u32 {
    way.0 / 10_000 * 100
}
