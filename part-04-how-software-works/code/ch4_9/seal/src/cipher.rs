//! ChaCha20 and Poly1305. Nothing here depends on the secret: no branch, and no place in memory.

/// So many blocks at the same time. The compiler puts them side by side into wide registers.
const LANES: usize = 8;
type Square = [[u32; LANES]; 16];

const WORDS: [u32; 4] = [0x6170_7865, 0x3320_646e, 0x7962_2d32, 0x6b20_6574]; // expand 32-byte k

fn stir(s: &mut Square, a: usize, b: usize, c: usize, d: usize) {
    for lane in 0..LANES {
        s[a][lane] = s[a][lane].wrapping_add(s[b][lane]);
        s[d][lane] = (s[d][lane] ^ s[a][lane]).rotate_left(16);
        s[c][lane] = s[c][lane].wrapping_add(s[d][lane]);
        s[b][lane] = (s[b][lane] ^ s[c][lane]).rotate_left(12);
        s[a][lane] = s[a][lane].wrapping_add(s[b][lane]);
        s[d][lane] = (s[d][lane] ^ s[a][lane]).rotate_left(8);
        s[c][lane] = s[c][lane].wrapping_add(s[d][lane]);
        s[b][lane] = (s[b][lane] ^ s[c][lane]).rotate_left(7);
    }
}

fn start(key: &[u8; 32], number: u64, block: u32) -> Square {
    let mut s = [[0; LANES]; 16];
    let (words, _) = key.as_chunks::<4>();
    for (place, word) in WORDS.into_iter().enumerate() {
        s[place] = [word; LANES];
    }
    for (place, word) in words.iter().enumerate() {
        s[4 + place] = [u32::from_le_bytes(*word); LANES];
    }
    s[12] = std::array::from_fn(|lane| block.wrapping_add(lane as u32));
    s[14] = [((number >> 32) as u32).swap_bytes(); LANES]; // the number, as TLS writes it
    s[15] = [(number as u32).swap_bytes(); LANES];
    s
}

fn noise(key: &[u8; 32], number: u64, block: u32) -> [[u8; 64]; LANES] {
    let start = start(key, number, block);
    let mut s = start;
    for _ in 0..10 {
        for i in 0..4 {
            stir(&mut s, i, 4 + i, 8 + i, 12 + i);
        }
        for i in 0..4 {
            stir(&mut s, i, 4 + (i + 1) % 4, 8 + (i + 2) % 4, 12 + (i + 3) % 4);
        }
    }
    let mut blocks = [[0; 64]; LANES];
    for (place, (words, before)) in s.iter().zip(&start).enumerate() {
        for lane in 0..LANES {
            let word = words[lane].wrapping_add(before[lane]);
            blocks[lane][4 * place..][..4].copy_from_slice(&word.to_le_bytes());
        }
    }
    blocks
}

/// Everything for one letter: the key, its number, and the first blocks of noise.
pub struct Cipher<'a> {
    key: &'a [u8; 32],
    number: u64,
    first: [[u8; 64]; LANES],
}

impl<'a> Cipher<'a> {
    pub fn new(key: &'a [u8; 32], number: u64) -> Self {
        Self { key, number, first: noise(key, number, 0) }
    }

    /// Lays the noise over the text, or takes it away again. Block 0 is for the seal.
    pub fn cover(&self, text: &mut [u8]) {
        let (begin, rest) = text.split_at_mut(text.len().min(64 * (LANES - 1)));
        lay(begin, &self.first[1..]);
        for (group, part) in rest.chunks_mut(64 * LANES).enumerate() {
            lay(part, &noise(self.key, self.number, ((group + 1) * LANES) as u32));
        }
    }

    /// Poly1305 over everything that is closed, and over what stands openly beside it.
    pub fn seal(&self, closed: &[u8], beside: &[u8]) -> [u8; 16] {
        let half = |from: usize| std::array::from_fn(|i| self.first[0][from + i]);
        let place = u128::from_le_bytes(half(0)) & 0x0fff_fffc_0fff_fffc_0fff_fffc_0fff_ffff;
        let place = cut(place as u64, (place >> 64) as u64);
        let mut seal = Seal { place, total: [0; 3] };
        seal.add(beside);
        seal.add(closed);
        seal.add(&(beside.len() as u128 | (closed.len() as u128) << 64).to_le_bytes());
        seal.finish(u128::from_le_bytes(half(16)))
    }
}

fn lay(text: &mut [u8], noise: &[[u8; 64]]) {
    for (byte, mask) in text.iter_mut().zip(noise.as_flattened()) {
        *byte ^= mask;
    }
}

const LOW_44: u64 = (1 << 44) - 1;
const LOW_42: u64 = (1 << 42) - 1;

/// Cuts 16 bytes into three numbers of 44, 44 and 42 bits.
fn cut(low: u64, high: u64) -> [u64; 3] {
    [low & LOW_44, (low >> 44 | high << 20) & LOW_44, high >> 24]
}

struct Seal {
    place: [u64; 3],
    total: [u64; 3],
}

impl Seal {
    /// Adds a text to the polynomial. If it is not full, zeros fill it up.
    fn add(&mut self, text: &[u8]) {
        let [r0, r1, r2] = self.place;
        let [mut h0, mut h1, mut h2] = self.total;
        let wide = |a: u64, b: u64| u128::from(a) * u128::from(b);
        for part in text.chunks(16) {
            let mut block = [0; 16];
            block[..part.len()].copy_from_slice(part);
            let value = u128::from_le_bytes(block);
            let [m0, m1, m2] = cut(value as u64, (value >> 64) as u64);
            (h0, h1, h2) = (h0 + m0, h1 + m1, h2 + (m2 | 1 << 40));
            // 2^130 is the same as 5 here, so whatever is too large comes back in front.
            let d0 = wide(h0, r0) + wide(h1, 20 * r2) + wide(h2, 20 * r1);
            let d1 = wide(h0, r1) + wide(h1, r0) + wide(h2, 20 * r2) + (d0 >> 44);
            let d2 = wide(h0, r2) + wide(h1, r1) + wide(h2, r0) + (d1 >> 44);
            h0 = (d0 as u64 & LOW_44) + 5 * (d2 >> 42) as u64;
            h1 = (d1 as u64 & LOW_44) + (h0 >> 44);
            h2 = d2 as u64 & LOW_42;
            h0 &= LOW_44;
        }
        self.total = [h0, h1, h2];
    }

    fn finish(self, last: u128) -> [u8; 16] {
        let [mut h0, mut h1, mut h2] = self.total;
        for _ in 0..2 {
            h2 += h1 >> 44;
            h1 &= LOW_44;
            h0 += 5 * (h2 >> 42);
            h2 &= LOW_42;
            h1 += h0 >> 44;
            h0 &= LOW_44;
        }
        // If the total is still not smaller than the prime 2^130 - 5, subtract the prime.
        let g0 = h0 + 5;
        let g1 = h1 + (g0 >> 44);
        let g2 = h2 + (g1 >> 44);
        let mask = (g2 >> 42).wrapping_neg(); // all bits are 1 if it was too large, or else 0
        let choose = |h: u64, g: u64| u128::from(h & !mask | g & mask);
        let total =
            choose(h0, g0 & LOW_44) | choose(h1, g1 & LOW_44) << 44 | choose(h2, g2 & LOW_42) << 88;
        total.wrapping_add(last).to_le_bytes()
    }
}
