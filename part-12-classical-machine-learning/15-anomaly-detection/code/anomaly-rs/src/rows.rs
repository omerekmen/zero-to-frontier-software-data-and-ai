//! A table of numbers in one flat vector, row after row.

use std::{fs, io, path::Path};

/// Rows of `width` columns each.
#[derive(Clone, Debug, PartialEq)]
pub struct Rows {
    pub width: usize,
    pub values: Vec<f32>,
}

impl Rows {
    pub fn new(width: usize, values: Vec<f32>) -> Self {
        assert!(width > 0 && values.len().is_multiple_of(width), "incomplete row");
        Self { width, values }
    }

    pub fn len(&self) -> usize {
        self.values.len() / self.width
    }

    pub fn is_empty(&self) -> bool {
        self.values.is_empty()
    }

    pub fn row(&self, i: usize) -> &[f32] {
        &self.values[i * self.width..][..self.width]
    }

    /// Reads 32-bit numbers, the lowest byte first.
    pub fn read(path: &Path, width: usize) -> io::Result<Self> {
        let bytes = fs::read(path)?;
        let (numbers, _) = bytes.as_chunks::<4>();
        Ok(Self::new(width, numbers.iter().map(|&b| f32::from_le_bytes(b)).collect()))
    }
}

/// Reads 64-bit numbers, the lowest byte first.
pub fn read_f64(path: &Path) -> io::Result<Vec<f64>> {
    let bytes = fs::read(path)?;
    let (numbers, _) = bytes.as_chunks::<8>();
    Ok(numbers.iter().map(|&b| f64::from_le_bytes(b)).collect())
}
