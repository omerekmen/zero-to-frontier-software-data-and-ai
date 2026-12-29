//! A filter says *certainly not here*, or *perhaps*. Chapter 4.11 has built one (a Bloom filter).

/// A few bits for every key.
#[derive(Debug, Clone, Default)]
pub struct Filter {
    bits: Vec<u64>,
    looks: u32,
}

impl Filter {
    /// Room for so many keys, with so many bits for each of them.
    #[must_use]
    pub fn new(keys: usize, bits: f64) -> Self {
        let words = (keys as f64 * bits / 64.0).ceil() as usize;
        Self {
            bits: vec![0; words],
            looks: (bits * std::f64::consts::LN_2).round().max(1.0) as u32,
        }
    }

    /// Remembers a key.
    pub fn add(&mut self, key: &[u8]) {
        for place in places(key, self.looks, self.bits.len()) {
            self.bits[place / 64] |= 1 << (place % 64);
        }
    }

    /// Could it be here? If the answer is no, it is really no.
    #[must_use]
    pub fn perhaps(&self, key: &[u8]) -> bool {
        let mut places = places(key, self.looks, self.bits.len());
        places.all(|place| self.bits[place / 64] & 1 << (place % 64) != 0)
    }
}

/// The places of a key. Two numbers are enough for all of them.
fn places(key: &[u8], looks: u32, words: usize) -> impl Iterator<Item = usize> {
    let mut hash = 0xCBF2_9CE4_8422_2325u64;
    for byte in key {
        hash = (hash ^ u64::from(*byte)).wrapping_mul(0x0100_0000_01B3);
    }
    let first = mix(hash);
    let step = mix(first) | 1;
    let bits = words as u64 * 64;
    (0..if words == 0 { 0 } else { u64::from(looks) })
        .map(move |look| (first.wrapping_add(look.wrapping_mul(step)) % bits) as usize)
}

/// Shakes a number, so that neighbours end up far from each other.
fn mix(mut number: u64) -> u64 {
    number = (number ^ number >> 30).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    number = (number ^ number >> 27).wrapping_mul(0x94D0_49BB_1331_11EB);
    number ^ number >> 31
}
