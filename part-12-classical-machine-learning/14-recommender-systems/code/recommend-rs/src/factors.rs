//! Matrix factorization for choices (Hu, Koren and Volinsky, 2008): a short vector for every
//! reader and every book, whose inner product is close to 1 for the books that were read and
//! close to 0 for the others.

use crate::data::Table;
use crate::linalg::{BATCH, ZERO, add_products, dot, solve};
use crate::parallel::blocks;
use crate::trial::Random;

#[derive(Clone, Copy)]
pub struct Settings {
    /// The length of the vectors.
    pub k: usize,
    /// The weight of "should be 0", for every pair of a reader and a book.
    pub alpha: f32,
    /// The weight of the squared length of a vector, per unit of the weights it has to fit.
    pub lambda: f32,
    pub sweeps: usize,
    pub threads: usize,
}

pub struct Factors {
    pub k: usize,
    pub readers: Vec<f32>,
    pub books: Vec<f32>,
}

impl Factors {
    /// Alternates between the best readers for given books and the best books for given readers.
    pub fn fit(seen: &Table, settings: Settings) -> Self {
        let Settings { k, sweeps, .. } = settings;
        let turned = seen.turned();
        let mut model = Self {
            k,
            readers: vec![0.0; seen.height() * k],
            books: start(seen.width, k),
        };
        for _ in 0..sweeps {
            best(seen, &model.books, &mut model.readers, settings);
            best(&turned, &model.readers, &mut model.books, settings);
        }
        model
    }

    pub fn reader(&self, reader: usize) -> &[f32] {
        &self.readers[reader * self.k..][..self.k]
    }

    /// The scores of all books for one reader.
    pub fn scores(&self, reader: &[f32], scores: &mut [f32]) {
        for (score, book) in scores.iter_mut().zip(self.books.chunks_exact(self.k)) {
            *score = dot(reader, book);
        }
    }
}

/// Small random numbers, always the same ones.
fn start(rows: usize, k: usize) -> Vec<f32> {
    let mut random = Random::new(1);
    let scale = (1.0 / k as f32).sqrt();
    (0..rows * k)
        .map(|_| scale * (random.uniform() - 0.5))
        .collect()
}

/// Σ v vᵀ over some vectors, added to `sum` on and above the diagonal.
fn add_all<'a>(sum: &mut [f32], k: usize, mut vectors: impl Iterator<Item = &'a [f32]>) {
    while let Some(first) = vectors.next() {
        let mut batch = [&ZERO[..k]; BATCH];
        batch[0] = first;
        batch[1..]
            .iter_mut()
            .zip(&mut vectors)
            .for_each(|(place, v)| *place = v);
        add_products(sum, k, batch);
    }
}

/// α Σ v vᵀ over all vectors: what every least-squares problem has in common.
pub fn shared(vectors: &[f32], k: usize, alpha: f32) -> Vec<f32> {
    let mut sum = vec![0.0; k * k];
    add_all(&mut sum, k, vectors.chunks_exact(k));
    sum.iter_mut().for_each(|value| *value *= alpha);
    sum
}

/// The best vector for one row of the table, given the vectors of its columns.
pub fn fold_in(columns: &[u32], fixed: &[f32], shared: &[f32], s: Settings, x: &mut [f32]) {
    let k = s.k;
    let own = || {
        columns
            .iter()
            .map(|&column| &fixed[column as usize * k..][..k])
    };
    let mut system = shared.to_vec();
    add_all(&mut system, k, own());
    let weight = columns.len() as f32 + s.alpha * (fixed.len() / k) as f32;
    system
        .iter_mut()
        .step_by(k + 1)
        .for_each(|value| *value += s.lambda * weight);
    x.fill(0.0);
    for vector in own() {
        x.iter_mut()
            .zip(vector)
            .for_each(|(sum, value)| *sum += value);
    }
    solve(&mut system, k, x);
}

/// The best vectors for all rows, in parallel: no row needs another one.
fn best(seen: &Table, fixed: &[f32], free: &mut [f32], s: Settings) {
    let shared = shared(fixed, s.k, s.alpha);
    blocks(free, s.k, 32, s.threads, |first, part| {
        for (i, x) in part.chunks_exact_mut(s.k).enumerate() {
            fold_in(seen.row(first + i), fixed, &shared, s, x);
        }
    });
}
