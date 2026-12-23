//! Hash-based train/test split, chapter 3.6: the side a key lands on depends on the key alone.

use ch3_5::murmur3_32;

/// True if `key` belongs to the test set. `test_per_10000` is the test share in hundredths of
/// a percent (2000 = 20%). Same rule as the Python version: murmur3(key, seed) mod 10,000.
pub fn in_test(key: &str, seed: u32, test_per_10000: u32) -> bool {
    murmur3_32(key.as_bytes(), seed) % 10_000 < test_per_10000
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn share_is_close_to_the_target() {
        let n = 100_000;
        let test = (0..n).filter(|k| in_test(&k.to_string(), 36, 2000)).count();
        let share = test as f64 / n as f64;
        assert!((share - 0.2).abs() < 0.005, "share {share}");
    }

    #[test]
    fn a_key_keeps_its_side_and_the_seed_reshuffles() {
        let a: Vec<bool> = (0..1000)
            .map(|k| in_test(&k.to_string(), 36, 2000))
            .collect();
        let b: Vec<bool> = (0..1000)
            .map(|k| in_test(&k.to_string(), 36, 2000))
            .collect();
        let c: Vec<bool> = (0..1000)
            .map(|k| in_test(&k.to_string(), 37, 2000))
            .collect();
        assert_eq!(a, b);
        assert_ne!(a, c);
    }
}
