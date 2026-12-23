//! A small dense matrix type for chapter 1.2: row-major storage, checked shapes,
//! and two matrix-multiply loop orders to show why memory layout matters.

use std::fmt;
use std::ops::{Index, IndexMut, Mul};

/// Returned when two shapes cannot be combined.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ShapeError {
    pub left: (usize, usize),
    pub right: (usize, usize),
    pub op: &'static str,
}

impl fmt::Display for ShapeError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "cannot {}: {}x{} with {}x{}",
            self.op, self.left.0, self.left.1, self.right.0, self.right.1
        )
    }
}

impl std::error::Error for ShapeError {}

/// A dense matrix stored row by row: entry (i, j) lives at data[i * cols + j].
#[derive(Debug, Clone, PartialEq)]
pub struct Matrix {
    rows: usize,
    cols: usize,
    data: Vec<f64>,
}

impl Matrix {
    pub fn zeros(rows: usize, cols: usize) -> Self {
        Matrix {
            rows,
            cols,
            data: vec![0.0; rows * cols],
        }
    }

    pub fn identity(n: usize) -> Self {
        let mut m = Matrix::zeros(n, n);
        for i in 0..n {
            m[(i, i)] = 1.0;
        }
        m
    }

    /// Build from row-major data; fails if the length does not match the shape.
    pub fn from_vec(rows: usize, cols: usize, data: Vec<f64>) -> Result<Self, ShapeError> {
        if data.len() != rows * cols {
            return Err(ShapeError {
                left: (rows, cols),
                right: (data.len(), 1),
                op: "build",
            });
        }
        Ok(Matrix { rows, cols, data })
    }

    pub fn shape(&self) -> (usize, usize) {
        (self.rows, self.cols)
    }

    pub fn transpose(&self) -> Matrix {
        let mut t = Matrix::zeros(self.cols, self.rows);
        for i in 0..self.rows {
            for j in 0..self.cols {
                t[(j, i)] = self[(i, j)];
            }
        }
        t
    }

    /// y = A x, computed as one dot product per row.
    pub fn matvec(&self, x: &[f64]) -> Result<Vec<f64>, ShapeError> {
        if x.len() != self.cols {
            return Err(ShapeError {
                left: self.shape(),
                right: (x.len(), 1),
                op: "multiply",
            });
        }
        Ok(self
            .data
            .chunks_exact(self.cols)
            .map(|row| dot(row, x))
            .collect())
    }

    fn check_mul(&self, other: &Matrix) -> Result<(), ShapeError> {
        if self.cols != other.rows {
            return Err(ShapeError {
                left: self.shape(),
                right: other.shape(),
                op: "multiply",
            });
        }
        Ok(())
    }

    /// Textbook i-j-k order: the inner loop walks down a column of `other`,
    /// jumping `other.cols` entries in memory at every step.
    pub fn matmul_ijk(&self, other: &Matrix) -> Result<Matrix, ShapeError> {
        self.check_mul(other)?;
        let (n, m, p) = (self.rows, self.cols, other.cols);
        let mut c = Matrix::zeros(n, p);
        for i in 0..n {
            for j in 0..p {
                let mut s = 0.0;
                for k in 0..m {
                    s += self.data[i * m + k] * other.data[k * p + j];
                }
                c.data[i * p + j] = s;
            }
        }
        Ok(c)
    }

    /// Same arithmetic in i-k-j order: the inner loop walks along rows of
    /// `other` and `c`, so memory is read in order and the compiler can vectorize.
    pub fn matmul(&self, other: &Matrix) -> Result<Matrix, ShapeError> {
        self.check_mul(other)?;
        let (m, p) = (self.cols, other.cols);
        let mut c = Matrix::zeros(self.rows, p);
        for (a_row, c_row) in self.data.chunks_exact(m).zip(c.data.chunks_exact_mut(p)) {
            for (&a_ik, b_row) in a_row.iter().zip(other.data.chunks_exact(p)) {
                for (c_ij, &b_kj) in c_row.iter_mut().zip(b_row) {
                    *c_ij += a_ik * b_kj;
                }
            }
        }
        Ok(c)
    }

    /// Largest absolute difference between two matrices of the same shape.
    pub fn max_abs_diff(&self, other: &Matrix) -> f64 {
        assert_eq!(self.shape(), other.shape(), "shapes differ");
        self.data
            .iter()
            .zip(&other.data)
            .map(|(a, b)| (a - b).abs())
            .fold(0.0, f64::max)
    }

    pub fn sum(&self) -> f64 {
        self.data.iter().sum()
    }
}

impl Index<(usize, usize)> for Matrix {
    type Output = f64;
    fn index(&self, (i, j): (usize, usize)) -> &f64 {
        assert!(
            i < self.rows && j < self.cols,
            "index ({i}, {j}) out of bounds"
        );
        &self.data[i * self.cols + j]
    }
}

impl IndexMut<(usize, usize)> for Matrix {
    fn index_mut(&mut self, (i, j): (usize, usize)) -> &mut f64 {
        assert!(
            i < self.rows && j < self.cols,
            "index ({i}, {j}) out of bounds"
        );
        &mut self.data[i * self.cols + j]
    }
}

/// `&a * &b` panics with a clear message on a shape mismatch;
/// use `a.matmul(&b)` to handle the error instead.
impl Mul for &Matrix {
    type Output = Matrix;
    fn mul(self, rhs: &Matrix) -> Matrix {
        self.matmul(rhs).unwrap_or_else(|e| panic!("{e}"))
    }
}

pub fn dot(a: &[f64], b: &[f64]) -> f64 {
    assert_eq!(a.len(), b.len(), "dot of vectors with different lengths");
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

pub fn norm(a: &[f64]) -> f64 {
    dot(a, a).sqrt()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn m(rows: usize, cols: usize, v: &[f64]) -> Matrix {
        Matrix::from_vec(rows, cols, v.to_vec()).unwrap()
    }

    #[test]
    fn product_matches_hand_computation() {
        let a = m(2, 2, &[2.0, 1.0, 1.0, 3.0]);
        let b = m(2, 2, &[0.0, -1.0, 1.0, 0.0]);
        assert_eq!(&a * &b, m(2, 2, &[1.0, -2.0, 3.0, -1.0]));
        assert_eq!(&b * &a, m(2, 2, &[-1.0, -3.0, 2.0, 1.0]));
    }

    #[test]
    fn identity_and_transpose_rules() {
        let a = m(2, 3, &[1.0, 2.0, 3.0, 4.0, 5.0, 6.0]);
        let b = m(3, 2, &[1.0, 0.0, -1.0, 2.0, 0.5, 1.0]);
        assert_eq!(&a * &Matrix::identity(3), a);
        // (AB)^T = B^T A^T
        assert_eq!((&a * &b).transpose(), &b.transpose() * &a.transpose());
    }

    #[test]
    fn both_loop_orders_agree_and_multiply_is_associative() {
        let a = m(2, 3, &[1.0, 2.0, 3.0, 4.0, 5.0, 6.0]);
        let b = m(3, 2, &[1.0, 0.0, -1.0, 2.0, 0.5, 1.0]);
        let c = m(2, 2, &[2.0, 1.0, 1.0, 3.0]);
        assert_eq!(a.matmul(&b).unwrap(), a.matmul_ijk(&b).unwrap());
        let left = &(&a * &b) * &c;
        let right = &a * &(&b * &c);
        assert!(left.max_abs_diff(&right) < 1e-12);
    }

    #[test]
    fn shape_errors_are_reported() {
        let a = Matrix::zeros(2, 3);
        let b = Matrix::zeros(2, 3);
        let err = a.matmul(&b).unwrap_err();
        assert_eq!(err.to_string(), "cannot multiply: 2x3 with 2x3");
        assert!(a.matvec(&[1.0, 2.0]).is_err());
        assert!(Matrix::from_vec(2, 2, vec![1.0; 3]).is_err());
    }

    #[test]
    fn dot_and_norm() {
        assert_eq!(dot(&[3.0, 4.0], &[1.0, 2.0]), 11.0);
        assert_eq!(norm(&[3.0, 4.0]), 5.0);
        let a = m(2, 2, &[2.0, 1.0, 1.0, 3.0]);
        assert_eq!(a.matvec(&[1.0, 2.0]).unwrap(), vec![4.0, 7.0]);
    }
}
