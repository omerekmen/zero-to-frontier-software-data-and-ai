//! The answer of exercise 11: letters may overtake each other, but each opens only once.

use crate::{Key, open};

/// A receiver for letters that carry their number. It remembers the last 64 of them.
pub struct Basket {
    key: Key,
    highest: u64,
    seen: u64, // bit 0 is for the highest number, bit 1 for the one before it, and so on
}

impl Basket {
    pub fn new(key: Key) -> Self {
        Self { key, highest: 0, seen: 0 }
    }

    /// First the seal, then the list. Otherwise a stranger could fill the list with lies.
    #[must_use]
    pub fn open(&mut self, number: u64, letter: &[u8], beside: &[u8]) -> Option<Vec<u8>> {
        let text = open(&self.key, number, letter, beside)?;
        self.is_new(number).then_some(text)
    }

    fn is_new(&mut self, number: u64) -> bool {
        if number > self.highest {
            let steps = number - self.highest;
            self.seen = if steps < 64 { self.seen << steps } else { 0 };
            self.highest = number;
        }
        let age = self.highest - number;
        let new = age < 64 && self.seen >> age & 1 == 0;
        if new {
            self.seen |= 1 << age;
        }
        new
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::Sender;
    use std::collections::HashSet;

    #[test]
    fn letters_may_overtake_each_other() {
        let mut sender = Sender::new(Key::new([7; 32]));
        let letters: Vec<_> = (0..5u8).map(|i| sender.close(&[i], b"")).collect();
        let mut basket = Basket::new(Key::new([7; 32]));
        for number in [2, 0, 4, 1, 3] {
            let text = basket.open(number, &letters[number as usize], b"");
            assert_eq!(text, Some(vec![number as u8]));
        }
        assert_eq!(basket.open(3, &letters[3], b""), None); // once is enough
        assert_eq!(basket.open(5, &letters[3], b""), None); // it does not carry its own number
    }

    #[test]
    fn the_short_list_says_the_same_as_a_long_one() {
        let mut basket = Basket::new(Key::new([7; 32]));
        let mut long = HashSet::new();
        let (mut highest, mut dice) = (0, 1u64);
        for _ in 0..100_000 {
            dice = dice.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1);
            let number = (highest + dice % 97 % 80).saturating_sub(70);
            highest = highest.max(number);
            let expected = highest - number < 64 && long.insert(number);
            assert_eq!(basket.is_new(number), expected, "{number} after {highest}");
        }
        assert!(basket.is_new(u64::MAX) && !basket.is_new(u64::MAX));
    }
}
