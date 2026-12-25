//! Splits a bill, and shows the places where Rust keeps its tests.

pub mod desk;
pub mod search;

/// Splits a bill so that nobody pays more than one cent too much.
///
/// ```
/// assert_eq!(fair::split(1000, 3), [334, 333, 333]);
/// ```
///
/// # Panics
///
/// If there is nobody who could pay.
#[must_use]
pub fn split(cents: u32, people: u32) -> Vec<u32> {
    assert!(people > 0, "somebody has to pay");
    let (share, rest) = (cents / people, cents % people);
    (0..people)
        .map(|guest| share + u32::from(guest < rest))
        .collect()
}

/// Together everything, and nobody more than one cent more than another.
#[must_use]
pub fn is_fair(parts: &[u32], cents: u32) -> bool {
    let most = parts.iter().max().unwrap_or(&0);
    let least = parts.iter().min().unwrap_or(&0);
    parts.iter().sum::<u32>() == cents && most - least <= 1
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn one_cent_is_left() {
        assert_eq!(split(10, 3), [4, 3, 3]);
    }

    #[test]
    #[should_panic(expected = "somebody has to pay")]
    fn nobody_cannot_pay() {
        let _ = split(10, 0);
    }

    #[test]
    fn every_bill_is_split_fairly() {
        let rule = |cents, people| is_fair(&split(cents, people), cents);
        assert_eq!(search::search(rule, 5), None);
    }
}
