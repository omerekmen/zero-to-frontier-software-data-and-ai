//! The lottery. A customer gets the same group every time and on every machine, and nobody
//! has to store it. Tests with different names do not disturb each other.

/// Shares are given in parts of 10,000.
pub const ALL: u32 = 10_000;

pub struct Test<'a> {
    pub name: &'a str,
    /// The share of the customers who take part.
    pub traffic: u32,
    /// How the others are divided into groups.
    pub shares: &'a [u32],
}

/// 64 bits that look random and depend only on the input: FNV-1a over the bytes, then the
/// mixing steps of SplitMix64.
fn mix(bytes: impl Iterator<Item = u8>) -> u64 {
    let mut hash = bytes.fold(0xCBF2_9CE4_8422_2325, |hash: u64, byte| {
        (hash ^ u64::from(byte)).wrapping_mul(0x0100_0000_01B3)
    });
    hash = (hash ^ (hash >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    hash = (hash ^ (hash >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    hash ^ (hash >> 31)
}

impl Test<'_> {
    /// A number below 10,000. Every purpose has a lottery of its own.
    fn draw(&self, purpose: u8, customer: &str) -> u32 {
        let bytes = self.name.bytes().chain([0, purpose]).chain(customer.bytes());
        ((u128::from(mix(bytes)) * u128::from(ALL)) >> 64) as u32
    }

    /// The group of a customer, or nothing for a customer who does not take part.
    pub fn group(&self, customer: &str) -> Option<usize> {
        if self.draw(0, customer) >= self.traffic {
            return None;
        }
        let (place, mut end) = (self.draw(1, customer), 0);
        self.shares.iter().position(|share| {
            end += share;
            place < end
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const HALVES: [u32; 2] = [5000, 5000];

    #[test]
    fn groups_have_the_right_size() {
        let test = Test { name: "button", traffic: ALL, shares: &[5000, 3000, 2000] };
        let mut counts = [0.0f64; 3];
        for i in 0..100_000 {
            counts[test.group(&format!("customer-{i}")).unwrap()] += 1.0;
        }
        let expected = [50_000.0, 30_000.0, 20_000.0];
        let chi: f64 = counts.iter().zip(expected).map(|(c, e)| (c - e).powi(2) / e).sum();
        assert!(chi < 13.8, "{counts:?}"); // one lottery in 1,000 is above this
    }

    #[test]
    fn more_traffic_does_not_change_a_group() {
        let small = Test { name: "button", traffic: 500, shares: &HALVES };
        let large = Test { traffic: ALL, ..small };
        let customers: Vec<String> = (0..20_000).map(|i| i.to_string()).collect();
        let first: Vec<_> = customers.iter().filter(|c| small.group(c).is_some()).collect();
        assert!((900..1100).contains(&first.len()));
        assert!(first.iter().all(|c| small.group(c) == large.group(c)));
    }

    #[test]
    fn two_tests_do_not_know_each_other() {
        let [a, b] = ["button", "price"].map(|name| Test { name, traffic: ALL, shares: &HALVES });
        let both = (0..100_000)
            .map(|i| i.to_string())
            .filter(|c| a.group(c) == Some(0) && b.group(c) == Some(0))
            .count();
        assert!((24_500..25_500).contains(&both), "{both}");
    }
}
