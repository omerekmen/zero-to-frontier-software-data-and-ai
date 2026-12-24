//! Which rides bring the most in one evening? With a memory, and with a table.

use std::collections::HashMap;

#[derive(Clone, Copy, Debug)]
pub struct Ride {
    pub start: u32,
    pub end: u32,
    pub euros: u32,
}

/// How many rides are over when this one starts? The rides are sorted by their end.
pub fn before(rides: &[Ride], ride: Ride) -> usize {
    rides.partition_point(|other| other.end <= ride.start)
}

/// The most that Ben can earn with the first n rides.
pub fn best(rides: &[Ride], n: usize, memory: &mut HashMap<usize, u32>) -> u32 {
    if n == 0 {
        return 0;
    }
    if let Some(&euros) = memory.get(&n) {
        return euros;
    }
    let last = rides[n - 1];
    let leave = best(rides, n - 1, memory);
    let take = last.euros + best(rides, before(rides, last), memory);
    memory.insert(n, leave.max(take));
    leave.max(take)
}

/// The same without a call: from the small evenings to the large ones.
pub fn table(rides: &[Ride]) -> u32 {
    let mut best = vec![0; rides.len() + 1];
    for (n, ride) in rides.iter().enumerate() {
        best[n + 1] = best[n].max(ride.euros + best[before(rides, *ride)]);
    }
    best[rides.len()]
}
