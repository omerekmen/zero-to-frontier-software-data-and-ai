//! Chapter 1.10: entropy, cross-entropy and KL divergence; canonical Huffman coding;
//! and an adaptive arithmetic coder that turns any probability model into a compressor.

use std::cmp::Reverse;
use std::collections::BinaryHeap;

/// Entropy in bits, with 0 log 0 = 0.
pub fn entropy(p: &[f64]) -> f64 {
    p.iter().filter(|&&x| x > 0.0).map(|&x| -x * x.log2()).sum()
}

/// Cross-entropy H(p, q) in bits.
pub fn cross_entropy(p: &[f64], q: &[f64]) -> f64 {
    p.iter()
        .zip(q)
        .filter(|(pi, _)| **pi > 0.0)
        .map(|(pi, qi)| -pi * qi.log2())
        .sum()
}

/// KL(p || q) in bits.
pub fn kl(p: &[f64], q: &[f64]) -> f64 {
    cross_entropy(p, q) - entropy(p)
}

/// Writes bits most significant first.
#[derive(Default)]
pub struct BitWriter {
    pub bytes: Vec<u8>,
    current: u8,
    filled: u32,
}

impl BitWriter {
    pub fn push(&mut self, bit: bool) {
        self.current = (self.current << 1) | bit as u8;
        self.filled += 1;
        if self.filled == 8 {
            self.bytes.push(self.current);
            self.current = 0;
            self.filled = 0;
        }
    }

    pub fn push_bits(&mut self, code: u64, len: u32) {
        for i in (0..len).rev() {
            self.push((code >> i) & 1 == 1);
        }
    }

    /// Pads the last byte with zeros and returns the bytes.
    pub fn finish(mut self) -> Vec<u8> {
        while self.filled != 0 {
            self.push(false);
        }
        self.bytes
    }
}

/// Reads bits most significant first; past the end it returns zeros.
pub struct BitReader<'a> {
    bytes: &'a [u8],
    pos: usize,
}

impl<'a> BitReader<'a> {
    pub fn new(bytes: &'a [u8]) -> Self {
        BitReader { bytes, pos: 0 }
    }

    pub fn bit(&mut self) -> bool {
        let b = self
            .bytes
            .get(self.pos / 8)
            .is_some_and(|byte| (byte >> (7 - self.pos % 8)) & 1 == 1);
        self.pos += 1;
        b
    }
}

/// Huffman code lengths from symbol counts (symbols with count 0 get length 0).
pub fn huffman_lengths(counts: &[u64]) -> Vec<u32> {
    let mut parent: Vec<usize> = Vec::new();
    let mut heap = BinaryHeap::new();
    for (s, &c) in counts.iter().enumerate() {
        if c > 0 {
            heap.push(Reverse((c, parent.len(), s)));
            parent.push(usize::MAX);
        }
    }
    let leaves: Vec<usize> = (0..counts.len()).filter(|&s| counts[s] > 0).collect();
    if leaves.len() == 1 {
        let mut lengths = vec![0; counts.len()];
        lengths[leaves[0]] = 1;
        return lengths;
    }
    while heap.len() > 1 {
        let Reverse((c1, n1, _)) = heap.pop().unwrap();
        let Reverse((c2, n2, _)) = heap.pop().unwrap();
        let node = parent.len();
        parent.push(usize::MAX);
        parent[n1] = node;
        parent[n2] = node;
        heap.push(Reverse((c1 + c2, node, usize::MAX)));
    }
    let mut lengths = vec![0; counts.len()];
    for (leaf_node, &s) in leaves.iter().enumerate() {
        let (mut node, mut depth) = (leaf_node, 0);
        while parent[node] != usize::MAX {
            node = parent[node];
            depth += 1;
        }
        lengths[s] = depth;
    }
    lengths
}

/// A canonical Huffman code: codes are assigned in order of (length, symbol).
pub struct Huffman {
    lengths: Vec<u32>,
    codes: Vec<u64>,
    sorted: Vec<usize>,      // symbols in canonical order
    first_code: Vec<u64>,    // first code of each length
    first_index: Vec<usize>, // index in `sorted` of the first symbol of each length
    count: Vec<usize>,       // number of symbols of each length
}

impl Huffman {
    pub fn from_counts(counts: &[u64]) -> Self {
        let lengths = huffman_lengths(counts);
        let max_len = *lengths.iter().max().unwrap() as usize;
        let mut sorted: Vec<usize> = (0..counts.len()).filter(|&s| lengths[s] > 0).collect();
        sorted.sort_by_key(|&s| (lengths[s], s));
        let mut codes = vec![0; counts.len()];
        let (mut first_code, mut first_index, mut count) = (
            vec![0; max_len + 1],
            vec![0; max_len + 1],
            vec![0; max_len + 1],
        );
        let (mut code, mut prev_len) = (0u64, 0u32);
        for (i, &s) in sorted.iter().enumerate() {
            let len = lengths[s];
            code <<= len - prev_len;
            if count[len as usize] == 0 {
                first_code[len as usize] = code;
                first_index[len as usize] = i;
            }
            count[len as usize] += 1;
            codes[s] = code;
            code += 1;
            prev_len = len;
        }
        Huffman {
            lengths,
            codes,
            sorted,
            first_code,
            first_index,
            count,
        }
    }

    pub fn lengths(&self) -> &[u32] {
        &self.lengths
    }

    pub fn encode(&self, data: &[usize]) -> (Vec<u8>, u64) {
        let mut w = BitWriter::default();
        let mut bits = 0;
        for &s in data {
            w.push_bits(self.codes[s], self.lengths[s]);
            bits += self.lengths[s] as u64;
        }
        (w.finish(), bits)
    }

    pub fn decode(&self, bytes: &[u8], n: usize) -> Vec<usize> {
        let mut r = BitReader::new(bytes);
        let mut out = Vec::with_capacity(n);
        for _ in 0..n {
            let (mut code, mut len) = (0u64, 0usize);
            loop {
                code = (code << 1) | r.bit() as u64;
                len += 1;
                if self.count[len] > 0
                    && code >= self.first_code[len]
                    && code - self.first_code[len] < self.count[len] as u64
                {
                    out.push(
                        self.sorted[self.first_index[len] + (code - self.first_code[len]) as usize],
                    );
                    break;
                }
            }
        }
        out
    }
}

/// Adaptive frequency counts over an alphabet: P(s) = freq[s] / total, updated after each symbol.
#[derive(Clone)]
pub struct AdaptiveModel {
    freq: Vec<u32>,
    total: u32,
}

impl AdaptiveModel {
    const INCREMENT: u32 = 24;
    const LIMIT: u32 = 1 << 16;

    pub fn new(alphabet: usize) -> Self {
        AdaptiveModel {
            freq: vec![1; alphabet],
            total: alphabet as u32,
        }
    }

    /// (cumulative frequency below s, frequency of s, total)
    fn range(&self, s: usize) -> (u32, u32, u32) {
        (self.freq[..s].iter().sum(), self.freq[s], self.total)
    }

    pub fn probability(&self, s: usize) -> f64 {
        self.freq[s] as f64 / self.total as f64
    }

    pub fn update(&mut self, s: usize) {
        self.freq[s] += Self::INCREMENT;
        self.total += Self::INCREMENT;
        if self.total > Self::LIMIT {
            // halve the counts so the model keeps adapting and the total stays small
            self.freq.iter_mut().for_each(|f| *f = f.div_ceil(2));
            self.total = self.freq.iter().sum();
        }
    }
}

const TOP: u64 = (1 << 32) - 1;
const HALF: u64 = 1 << 31;
const QUARTER: u64 = 1 << 30;

/// Integer arithmetic coder in the style of Witten, Neal and Cleary (1987), 32-bit precision.
pub struct ArithmeticEncoder {
    low: u64,
    high: u64,
    pending: u64,
    out: BitWriter,
}

impl Default for ArithmeticEncoder {
    fn default() -> Self {
        ArithmeticEncoder {
            low: 0,
            high: TOP,
            pending: 0,
            out: BitWriter::default(),
        }
    }
}

impl ArithmeticEncoder {
    fn emit(&mut self, bit: bool) {
        self.out.push(bit);
        for _ in 0..self.pending {
            self.out.push(!bit);
        }
        self.pending = 0;
    }

    /// Narrows the interval to the symbol's slice [cum, cum + freq) of [0, total).
    pub fn encode(&mut self, cum: u32, freq: u32, total: u32) {
        let range = self.high - self.low + 1;
        self.high = self.low + range * (cum + freq) as u64 / total as u64 - 1;
        self.low += range * cum as u64 / total as u64;
        loop {
            if self.high < HALF {
                self.emit(false);
            } else if self.low >= HALF {
                self.emit(true);
                self.low -= HALF;
                self.high -= HALF;
            } else if self.low >= QUARTER && self.high < 3 * QUARTER {
                self.pending += 1; // the next bit is not known yet: remember to emit its opposite
                self.low -= QUARTER;
                self.high -= QUARTER;
            } else {
                break;
            }
            self.low <<= 1;
            self.high = (self.high << 1) | 1;
        }
    }

    pub fn finish(mut self) -> Vec<u8> {
        self.pending += 1;
        let bit = self.low >= QUARTER;
        self.emit(bit);
        self.out.finish()
    }
}

pub struct ArithmeticDecoder<'a> {
    low: u64,
    high: u64,
    value: u64,
    input: BitReader<'a>,
}

impl<'a> ArithmeticDecoder<'a> {
    pub fn new(bytes: &'a [u8]) -> Self {
        let mut input = BitReader::new(bytes);
        let value = (0..32).fold(0u64, |v, _| (v << 1) | input.bit() as u64);
        ArithmeticDecoder {
            low: 0,
            high: TOP,
            value,
            input,
        }
    }

    /// Decodes one symbol under `model` (without updating it).
    pub fn decode(&mut self, model: &AdaptiveModel) -> usize {
        let range = self.high - self.low + 1;
        let target = (((self.value - self.low + 1) * model.total as u64 - 1) / range) as u32;
        let (mut s, mut cum) = (0, 0);
        while cum + model.freq[s] <= target {
            cum += model.freq[s];
            s += 1;
        }
        let (freq, total) = (model.freq[s] as u64, model.total as u64);
        self.high = self.low + range * (cum as u64 + freq) / total - 1;
        self.low += range * cum as u64 / total;
        loop {
            if self.high < HALF {
            } else if self.low >= HALF {
                self.low -= HALF;
                self.high -= HALF;
                self.value -= HALF;
            } else if self.low >= QUARTER && self.high < 3 * QUARTER {
                self.low -= QUARTER;
                self.high -= QUARTER;
                self.value -= QUARTER;
            } else {
                break;
            }
            self.low <<= 1;
            self.high = (self.high << 1) | 1;
            self.value = (self.value << 1) | self.input.bit() as u64;
        }
        s
    }
}

/// Compresses symbols with one adaptive model per context of the previous `order` symbols
/// (order 0 or 1). Returns the bytes and the ideal code length, sum of -log2 P, in bits.
pub fn compress(data: &[usize], alphabet: usize, order: usize) -> (Vec<u8>, f64) {
    let contexts = if order == 0 { 1 } else { alphabet };
    let mut models = vec![AdaptiveModel::new(alphabet); contexts];
    let mut enc = ArithmeticEncoder::default();
    let mut ideal = 0.0;
    let mut prev = 0;
    for &s in data {
        let m = &mut models[if order == 0 { 0 } else { prev }];
        let (cum, freq, total) = m.range(s);
        ideal -= m.probability(s).log2();
        enc.encode(cum, freq, total);
        m.update(s);
        prev = s;
    }
    (enc.finish(), ideal)
}

pub fn decompress(bytes: &[u8], n: usize, alphabet: usize, order: usize) -> Vec<usize> {
    let contexts = if order == 0 { 1 } else { alphabet };
    let mut models = vec![AdaptiveModel::new(alphabet); contexts];
    let mut dec = ArithmeticDecoder::new(bytes);
    let mut out = Vec::with_capacity(n);
    let mut prev = 0;
    for _ in 0..n {
        let m = &mut models[if order == 0 { 0 } else { prev }];
        let s = dec.decode(m);
        m.update(s);
        out.push(s);
        prev = s;
    }
    out
}

/// Samples n steps of a Markov chain with transition matrix `p` (rows sum to 1), starting in state 0.
pub fn markov_chain(p: &[Vec<f64>], n: usize, rng: &mut prob::Rng) -> Vec<usize> {
    let mut out = Vec::with_capacity(n);
    let mut s = 0;
    for _ in 0..n {
        out.push(s);
        let u = rng.uniform();
        let mut acc = 0.0;
        let row = &p[s];
        s = row.len() - 1;
        for (j, &pj) in row.iter().enumerate() {
            acc += pj;
            if u < acc {
                s = j;
                break;
            }
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    const P: [[f64; 4]; 4] = [
        [0.90, 0.05, 0.03, 0.02],
        [0.10, 0.80, 0.05, 0.05],
        [0.05, 0.05, 0.85, 0.05],
        [0.20, 0.10, 0.10, 0.60],
    ];

    fn chain(n: usize, seed: u64) -> Vec<usize> {
        let p: Vec<Vec<f64>> = P.iter().map(|r| r.to_vec()).collect();
        markov_chain(&p, n, &mut prob::Rng::seed(seed))
    }

    #[test]
    fn entropy_cross_entropy_and_kl_agree_with_hand_values() {
        let p = [0.5, 0.25, 0.125, 0.125];
        let q = [0.25; 4];
        assert!((entropy(&p) - 1.75).abs() < 1e-12);
        assert!((cross_entropy(&p, &q) - 2.0).abs() < 1e-12);
        assert!((kl(&p, &q) - 0.25).abs() < 1e-12 && kl(&q, &p) > 0.0 && kl(&p, &p).abs() < 1e-12);
    }

    #[test]
    fn huffman_lengths_are_optimal_for_dyadic_counts_and_satisfy_kraft() {
        assert_eq!(huffman_lengths(&[8, 4, 2, 2]), vec![1, 2, 3, 3]);
        let counts = [45, 13, 12, 16, 9, 5, 0, 1];
        let lengths = huffman_lengths(&counts);
        let kraft: f64 = lengths
            .iter()
            .filter(|&&l| l > 0)
            .map(|&l| 0.5f64.powi(l as i32))
            .sum();
        assert!((kraft - 1.0).abs() < 1e-12 && lengths[6] == 0);
    }

    #[test]
    fn huffman_round_trip() {
        let data = chain(50_000, 3);
        let mut counts = [0u64; 4];
        data.iter().for_each(|&s| counts[s] += 1);
        let h = Huffman::from_counts(&counts);
        let (bytes, bits) = h.encode(&data);
        assert_eq!(bytes.len() as u64, bits.div_ceil(8));
        assert_eq!(h.decode(&bytes, data.len()), data);
    }

    #[test]
    fn arithmetic_coding_round_trips_and_meets_the_ideal_length() {
        let data = chain(100_000, 5);
        for order in [0, 1] {
            let (bytes, ideal) = compress(&data, 4, order);
            assert_eq!(decompress(&bytes, data.len(), 4, order), data);
            let bits = 8.0 * bytes.len() as f64;
            assert!(
                bits >= ideal - 1.0 && bits <= ideal * 1.0001 + 16.0,
                "order {order}: {bits} vs {ideal}"
            );
        }
    }

    #[test]
    fn single_symbol_and_byte_alphabets_work() {
        let h = Huffman::from_counts(&[0, 7, 0]);
        let (bytes, bits) = h.encode(&[1, 1, 1]);
        assert_eq!(bits, 3);
        assert_eq!(h.decode(&bytes, 3), vec![1, 1, 1]);
        let text: Vec<usize> = b"abracadabra, abracadabra"
            .iter()
            .map(|&b| b as usize)
            .collect();
        let (bytes, _) = compress(&text, 256, 1);
        assert_eq!(decompress(&bytes, text.len(), 256, 1), text);
    }
}
