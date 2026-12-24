//! An order that lies.

use std::cmp::Ordering;

/// Two prices that differ by less than 50 cents count as the same.
#[derive(Clone, Copy, Debug)]
pub struct Roughly(pub u64);

impl Ord for Roughly {
    fn cmp(&self, other: &Self) -> Ordering {
        if self.0.abs_diff(other.0) < 50 { Ordering::Equal } else { self.0.cmp(&other.0) }
    }
}

impl PartialOrd for Roughly {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

impl PartialEq for Roughly {
    fn eq(&self, other: &Self) -> bool {
        self.cmp(other) == Ordering::Equal
    }
}

impl Eq for Roughly {}
