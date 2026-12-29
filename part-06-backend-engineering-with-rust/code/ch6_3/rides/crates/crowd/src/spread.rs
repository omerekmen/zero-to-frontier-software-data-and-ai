//! How long did they wait? We keep the whole spread, and not only the mean.

use std::time::Duration;

/// Waits are counted in boxes. Up to 256 microseconds, every microsecond has a box of its own.
/// Above, a box is as wide as one part in 128 of the wait.
#[derive(Debug, Default)]
pub struct Spread {
    boxes: Vec<u64>,
    count: u64,
    longest: u64,
}

/// Which box is for this wait?
fn which(micros: u64) -> usize {
    let steps = (u64::BITS - micros.leading_zeros()).saturating_sub(8);
    (steps as usize) * 128 + usize::try_from(micros >> steps).unwrap_or(usize::MAX)
}

/// The longest wait that still lands in this box.
fn end(number: usize) -> u64 {
    let steps = (number / 128).saturating_sub(1);
    let first = (number - steps * 128) as u64;
    ((first + 1) << steps) - 1
}

impl Spread {
    /// One more wait.
    pub fn add(&mut self, wait: Duration) {
        let micros = u64::try_from(wait.as_micros()).unwrap_or(u64::MAX);
        let number = which(micros);
        if number >= self.boxes.len() {
            self.boxes.resize(number + 1, 0);
        }
        self.boxes[number] += 1;
        self.count += 1;
        self.longest = self.longest.max(micros);
    }

    /// How many waits?
    #[must_use]
    pub fn count(&self) -> u64 {
        self.count
    }

    /// So many thousandths of all waits were not longer than this, in milliseconds.
    #[must_use]
    pub fn at(&self, thousandths: u64) -> f64 {
        let mut left = (self.count * thousandths).div_ceil(1_000);
        for (number, &here) in self.boxes.iter().enumerate() {
            if here >= left {
                return end(number).min(self.longest) as f64 / 1e3;
            }
            left -= here;
        }
        0.0
    }

    /// How many waits were longer than this?
    #[must_use]
    pub fn longer_than(&self, wait: Duration) -> u64 {
        let micros = u64::try_from(wait.as_micros()).unwrap_or(u64::MAX);
        self.boxes.iter().skip(which(micros) + 1).sum()
    }
}

#[cfg(test)]
mod tests {
    use super::{Spread, end, which};
    use std::time::Duration;

    #[test]
    fn every_wait_has_a_box_that_is_narrow_enough() {
        for micros in (0..5_000).chain([65_535, 65_536, 1_000_000, 123_456_789]) {
            let last = end(which(micros));
            assert!(last >= micros && last - micros <= micros / 128, "{micros}: {last}");
        }
    }

    #[test]
    fn half_of_a_hundred_waits() {
        let mut spread = Spread::default();
        (1..=100).for_each(|micros| spread.add(Duration::from_micros(micros)));
        assert_eq!(spread.count(), 100);
        assert_eq!([500, 990, 1_000].map(|share| spread.at(share)), [0.05, 0.099, 0.1]);
        assert_eq!(spread.longer_than(Duration::from_micros(90)), 10);
    }
}
