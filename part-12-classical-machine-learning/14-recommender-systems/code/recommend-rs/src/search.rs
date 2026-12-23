//! The best books of a large catalogue: look at all of them, 64 at a time.

use crate::linalg::dot;
use crate::lists::Best;

const BLOCK: usize = 64;

/// Vectors in blocks of 64 books: the first number of all of them, then the second, and so on.
/// So 64 inner products grow side by side, and nothing has to be added up across a register.
pub struct Catalogue {
    k: usize,
    vectors: Vec<f32>,
    blocks: Vec<[f32; BLOCK]>,
    /// The same numbers, rounded to one byte.
    small: Vec<[i8; BLOCK]>,
}

/// A reader who wants a list, and the books to leave out, in increasing order.
#[derive(Clone, Copy)]
pub struct Reader<'a> {
    pub vector: &'a [f32],
    pub known: &'a [u32],
}

impl Catalogue {
    pub fn new(vectors: Vec<f32>, k: usize) -> Self {
        let books = vectors.len() / k;
        let mut blocks = vec![[0.0; BLOCK]; books.div_ceil(BLOCK) * k];
        for (book, vector) in vectors.chunks_exact(k).enumerate() {
            for (row, &value) in blocks[book / BLOCK * k..].iter_mut().zip(vector) {
                row[book % BLOCK] = value;
            }
        }
        let scale = scale(&vectors);
        let small = blocks
            .iter()
            .map(|row| row.map(|value| round(value, scale)));
        Self {
            k,
            small: small.collect(),
            vectors,
            blocks,
        }
    }

    pub fn len(&self) -> usize {
        self.vectors.len() / self.k
    }

    pub fn is_empty(&self) -> bool {
        self.vectors.is_empty()
    }

    /// The best books for some readers. Each block is read from memory once for all of them.
    pub fn exact(&self, readers: &[Reader], length: usize) -> Vec<Vec<u32>> {
        let mut lists: Vec<Best> = readers.iter().map(|_| Best::new(length)).collect();
        for (block, rows) in self.blocks.chunks_exact(self.k).enumerate() {
            for (reader, list) in readers.iter().zip(&mut lists) {
                let mut scores = [0.0f32; BLOCK];
                for (row, &x) in rows.iter().zip(reader.vector) {
                    for (score, value) in scores.iter_mut().zip(row) {
                        *score = value.mul_add(x, *score);
                    }
                }
                self.offer(list, block * BLOCK, scores, reader.known);
            }
        }
        lists.into_iter().map(Best::finish).collect()
    }

    /// One reader, one byte per number, then the best few again with full precision.
    pub fn rough(&self, reader: Reader, few: usize, length: usize) -> Vec<u32> {
        let scale = scale(reader.vector);
        let small: Vec<i32> = reader
            .vector
            .iter()
            .map(|&x| round(x, scale).into())
            .collect();
        let mut candidates = Best::new(few);
        for (block, rows) in self.small.chunks_exact(self.k).enumerate() {
            let mut scores = [0i32; BLOCK];
            for (row, x) in rows.iter().zip(&small) {
                for (score, &value) in scores.iter_mut().zip(row) {
                    *score += i32::from(value) * x;
                }
            }
            let scores = scores.map(|score| score as f32);
            self.offer(&mut candidates, block * BLOCK, scores, reader.known);
        }
        let mut list = Best::new(length);
        for book in candidates.finish() {
            let vector = &self.vectors[book as usize * self.k..][..self.k];
            list.push(dot(reader.vector, vector), book);
        }
        list.finish()
    }

    /// Passes the scores of one block on, if there is anything among them that is good enough.
    fn offer(&self, list: &mut Best, first: usize, scores: [f32; BLOCK], known: &[u32]) {
        if scores
            .iter()
            .fold(false, |any, &score| any | (score > list.least))
        {
            for (i, &score) in scores.iter().enumerate().take(self.len() - first) {
                let book = (first + i) as u32;
                if score > list.least && known.binary_search(&book).is_err() {
                    list.push(score, book);
                }
            }
        }
    }
}

/// What turns the largest number into 127.
fn scale(values: &[f32]) -> f32 {
    127.0
        / values
            .iter()
            .fold(f32::MIN_POSITIVE, |most, value| most.max(value.abs()))
}

fn round(value: f32, scale: f32) -> i8 {
    (value * scale).round() as i8
}
