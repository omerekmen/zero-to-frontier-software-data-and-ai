//! Dimensionality reduction without dependencies: PCA, FastICA and t-SNE.

use std::{fs, io, ops::Range, path::Path};

pub mod ica;
pub mod pca;
pub mod tsne;

/// A matrix, stored row by row.
#[derive(Clone, Debug, PartialEq)]
pub struct Matrix {
    pub data: Vec<f64>,
    pub cols: usize,
}

impl Matrix {
    pub fn new(data: Vec<f64>, cols: usize) -> Self {
        assert!(cols > 0 && data.len().is_multiple_of(cols));
        Self { data, cols }
    }

    pub fn zeros(rows: usize, cols: usize) -> Self {
        Self::new(vec![0.0; rows * cols], cols)
    }

    pub fn rows(&self) -> usize {
        self.data.len() / self.cols
    }

    pub fn row(&self, i: usize) -> &[f64] {
        &self.data[i * self.cols..][..self.cols]
    }

    pub fn row_mut(&mut self, i: usize) -> &mut [f64] {
        &mut self.data[i * self.cols..][..self.cols]
    }

    pub fn iter(&self) -> impl Iterator<Item = &[f64]> {
        self.data.chunks_exact(self.cols)
    }

    pub fn head(&self, rows: usize) -> Self {
        Self::new(self.data[..rows * self.cols].to_vec(), self.cols)
    }

    /// The product with the transpose of `other`: all inner products of two rows.
    pub fn dots(&self, other: &Matrix) -> Matrix {
        let data = self
            .iter()
            .flat_map(|a| other.iter().map(move |b| dot(a, b)));
        Matrix::new(data.collect(), other.rows())
    }

    /// The matrix product.
    pub fn times(&self, other: &Matrix) -> Matrix {
        let mut out = Matrix::zeros(self.rows(), other.cols);
        for (i, a) in self.iter().enumerate() {
            for (&factor, b) in a.iter().zip(other.iter()) {
                add_scaled(out.row_mut(i), factor, b);
            }
        }
        out
    }

    /// Reads numbers separated by commas, one row per line, without a header.
    pub fn read_csv(path: impl AsRef<Path>) -> io::Result<Self> {
        let text = fs::read_to_string(path)?;
        let cols = text
            .lines()
            .next()
            .map_or(1, |line| line.split(',').count());
        let numbers = text
            .split(['\n', ','])
            .filter(|t| !t.is_empty())
            .map(str::parse);
        let data = numbers
            .collect::<Result<_, _>>()
            .map_err(io::Error::other)?;
        Ok(Self::new(data, cols))
    }

    /// Reads little-endian 32-bit floats.
    pub fn read_f32(path: impl AsRef<Path>, cols: usize) -> io::Result<Self> {
        let bytes = fs::read(path)?;
        let numbers = bytes.as_chunks::<4>().0.iter();
        let data = numbers.map(|b| f64::from(f32::from_le_bytes(*b)));
        Ok(Self::new(data.collect(), cols))
    }
}

/// Adds in eight lanes, which lets the compiler use vector instructions.
pub fn dot(a: &[f64], b: &[f64]) -> f64 {
    let (a, b) = (a.as_chunks::<8>(), b.as_chunks::<8>());
    let mut sums = [0.0; 8];
    for (x, y) in a.0.iter().zip(b.0) {
        for ((s, x), y) in sums.iter_mut().zip(x).zip(y) {
            *s += x * y;
        }
    }
    let rest: f64 = a.1.iter().zip(b.1).map(|(x, y)| x * y).sum();
    sums.iter().sum::<f64>() + rest
}

pub fn add_scaled(out: &mut [f64], factor: f64, x: &[f64]) {
    for (o, x) in out.iter_mut().zip(x) {
        *o += factor * x;
    }
}

/// Cuts 0..n into ranges of nearly equal length, one for each thread.
pub fn share(n: usize, threads: usize) -> Vec<Range<usize>> {
    (0..threads)
        .map(|t| n * t / threads..n * (t + 1) / threads)
        .collect()
}

/// A small generator of random numbers (SplitMix64).
pub struct Rng(pub u64);

impl Rng {
    /// Uniform between 0 and 1.
    pub fn uniform(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
    }

    /// Normal with mean 0 and variance 1 (Box and Muller).
    pub fn normal(&mut self) -> f64 {
        let radius = (-2.0 * (1.0 - self.uniform()).ln()).sqrt();
        radius * (std::f64::consts::TAU * self.uniform()).cos()
    }
}
