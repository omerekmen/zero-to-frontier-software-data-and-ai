//! Paula: orders, one after the other, and a blackboard for the numbers.

pub struct Ride {
    pub airport: bool,
    pub km: u32,
    pub cancelled: bool,
}

/// How many cents does the driver get for this evening?
pub fn payout(rides: &[Ride]) -> u64 {
    let mut total = 0;
    let mut number = 0;
    for ride in rides {
        if ride.cancelled {
            continue;
        }
        total += if ride.airport { 2000 } else { 325 + 95 * u64::from(ride.km) };
        number += 1;
    }
    total = total * 80 / 100; // Rides keeps 20 percent
    if number >= 5 {
        total += 1000; // the bonus
    }
    total
}
