//! Closed letters between two sides, with ChaCha20-Poly1305 (RFC 8439). The types make sure
//! that nobody can print a key, use a number twice, or read a letter with a broken seal.

mod cipher;
pub mod window;

use cipher::Cipher;
use std::hint::black_box;

/// A secret of 32 bytes. It has no `Debug` and no `Clone`, and it wipes itself in the end.
pub struct Key([u8; 32]);

impl Key {
    pub fn new(bytes: [u8; 32]) -> Self {
        Self(bytes)
    }
}

impl Drop for Key {
    fn drop(&mut self) {
        self.0.fill(0);
        black_box(&self.0); // otherwise the compiler may think: nobody reads this any more
    }
}

/// The side that writes. It takes the key away, and gives every letter the next number.
pub struct Sender {
    key: Key,
    number: u64,
}

impl Sender {
    pub fn new(key: Key) -> Self {
        Self { key, number: 0 }
    }

    /// `beside` stands openly next to the letter, but the seal covers it, too.
    pub fn close(&mut self, text: &[u8], beside: &[u8]) -> Vec<u8> {
        let number = next(&mut self.number);
        let cipher = Cipher::new(&self.key.0, number);
        let mut letter = Vec::with_capacity(text.len() + 16);
        letter.extend(text);
        cipher.cover(&mut letter);
        letter.extend(cipher.seal(&letter, beside));
        letter
    }
}

/// The side that reads. It knows which number has to come next.
pub struct Receiver {
    key: Key,
    number: u64,
}

impl Receiver {
    pub fn new(key: Key) -> Self {
        Self { key, number: 0 }
    }

    /// `None` means: changed, repeated, lost, or closed with another key.
    #[must_use]
    pub fn open(&mut self, letter: &[u8], beside: &[u8]) -> Option<Vec<u8>> {
        let text = open(&self.key, self.number, letter, beside)?;
        next(&mut self.number);
        Some(text)
    }
}

fn open(key: &Key, number: u64, letter: &[u8], beside: &[u8]) -> Option<Vec<u8>> {
    let (closed, seal) = letter.split_last_chunk::<16>()?;
    let cipher = Cipher::new(&key.0, number);
    if !same(seal, &cipher.seal(closed, beside)) {
        return None; // and nobody looks into the letter
    }
    let mut text = closed.to_vec();
    cipher.cover(&mut text);
    Some(text)
}

/// Better no letter than a second one with the same number.
fn next(number: &mut u64) -> u64 {
    let now = *number;
    *number = now.checked_add(1).expect("this key is used up");
    now
}

/// Compares two secrets. It always looks at all bytes, so the time tells nothing.
pub fn same(one: &[u8], two: &[u8]) -> bool {
    let difference = one.iter().zip(two).fold(0, |sum, (a, b)| sum | (a ^ b));
    one.len() == two.len() && black_box(difference) == 0
}

#[cfg(test)]
mod tests {
    use super::*;

    fn pair() -> (Sender, Receiver) {
        (Sender::new(Key::new([7; 32])), Receiver::new(Key::new([7; 32])))
    }

    #[test]
    fn python_closes_the_same_letter() {
        let key = Key::new(std::array::from_fn(|i| i as u8));
        let letter = Sender::new(key).close(b"Ben comes in 4 minutes.", b"to Maya");
        let hex: String = letter.iter().map(|byte| format!("{byte:02x}")).collect();
        let python = "5add2c11ce89cbb46041350f8f776e4a91df868184de75"; // chacha.out
        assert_eq!(hex, format!("{python}07bd6cdd50a70b76f305cc5c79b142ae"));
    }

    #[test]
    fn letters_of_every_length_arrive() {
        let (mut sender, mut receiver) = pair();
        for size in (0..200).chain([1_000, 16_384]) {
            let text: Vec<u8> = (0..size).map(|i| i as u8).collect();
            let letter = sender.close(&text, b"to Maya");
            assert_eq!(receiver.open(&letter, b"to Maya"), Some(text));
        }
    }

    #[test]
    fn whoever_changes_a_bit_breaks_the_seal() {
        let (mut sender, mut receiver) = pair();
        let letter = sender.close(b"The ride costs 7.05 euros", b"to Maya");
        for bit in 0..letter.len() * 8 {
            let mut changed = letter.clone();
            changed[bit / 8] ^= 1 << (bit % 8);
            assert_eq!(receiver.open(&changed, b"to Maya"), None);
        }
        assert_eq!(receiver.open(&letter, b"to Ana"), None);
        assert!(receiver.open(&letter, b"to Maya").is_some());
    }

    #[test]
    fn a_letter_opens_only_once_and_in_its_order() {
        let (mut sender, mut receiver) = pair();
        let (one, two) = (sender.close(b"one", b""), sender.close(b"two", b""));
        assert_eq!(receiver.open(&two, b""), None);
        assert!(receiver.open(&one, b"").is_some());
        assert_eq!(receiver.open(&one, b""), None);
        assert!(receiver.open(&two, b"").is_some());
    }

    #[test]
    fn only_equal_secrets_are_the_same() {
        assert!(same(b"ticket", b"ticket"));
        assert!(!same(b"ticket", b"tickeT") && !same(b"ticket", b"tick"));
    }
}
