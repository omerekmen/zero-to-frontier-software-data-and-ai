//! Chapter 1.3: the top eigenpairs of a symmetric matrix by power iteration
//! with deflation, built on the `matrix` crate from chapter 1.2.

use matrix::{Matrix, dot, norm};

/// One eigenpair and how many iterations it took to find it.
#[derive(Debug, Clone)]
pub struct EigenPair {
    pub value: f64,
    pub vector: Vec<f64>,
    pub iterations: usize,
}

#[derive(Debug, Clone, PartialEq)]
pub enum SpectralError {
    NotSquare(usize, usize),
    NotSymmetric { i: usize, j: usize },
    NoConvergence { iterations: usize },
}

impl std::fmt::Display for SpectralError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            SpectralError::NotSquare(r, c) => write!(f, "matrix is {r}x{c}, not square"),
            SpectralError::NotSymmetric { i, j } => {
                write!(f, "entry ({i}, {j}) differs from ({j}, {i})")
            }
            SpectralError::NoConvergence { iterations } => {
                write!(f, "no convergence after {iterations} iterations")
            }
        }
    }
}

impl std::error::Error for SpectralError {}

fn check_symmetric(a: &Matrix) -> Result<usize, SpectralError> {
    let (r, c) = a.shape();
    if r != c {
        return Err(SpectralError::NotSquare(r, c));
    }
    for i in 0..r {
        for j in (i + 1)..r {
            let scale = a[(i, j)].abs().max(a[(j, i)].abs()).max(1.0);
            if (a[(i, j)] - a[(j, i)]).abs() > 1e-10 * scale {
                return Err(SpectralError::NotSymmetric { i, j });
            }
        }
    }
    Ok(r)
}

/// A deterministic starting vector, so results are reproducible without a random crate.
fn start_vector(n: usize, seed: u64) -> Vec<f64> {
    let mut state = seed.wrapping_add(0x9E37_79B9_7F4A_7C15);
    let mut v: Vec<f64> = (0..n)
        .map(|_| {
            state = state
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            ((state >> 11) as f64 / (1u64 << 53) as f64) - 0.5
        })
        .collect();
    let len = norm(&v);
    v.iter_mut().for_each(|x| *x /= len);
    v
}

/// Largest-magnitude eigenvalue of a symmetric matrix and its unit eigenvector.
/// Stops when the eigenvector changes by less than `tol` (up to sign).
pub fn power_iteration(
    a: &Matrix,
    tol: f64,
    max_iter: usize,
    seed: u64,
) -> Result<EigenPair, SpectralError> {
    let n = check_symmetric(a)?;
    let mut v = start_vector(n, seed);
    for it in 1..=max_iter {
        let mut w = a.matvec(&v).expect("square matrix");
        let len = norm(&w);
        if len == 0.0 {
            // v lies in the null space: the eigenvalue is 0.
            return Ok(EigenPair {
                value: 0.0,
                vector: v,
                iterations: it,
            });
        }
        w.iter_mut().for_each(|x| *x /= len);
        // Compare up to sign: a negative eigenvalue flips the vector each step.
        let same = w
            .iter()
            .zip(&v)
            .map(|(x, y)| (x - y).powi(2))
            .sum::<f64>()
            .sqrt();
        let flipped = w
            .iter()
            .zip(&v)
            .map(|(x, y)| (x + y).powi(2))
            .sum::<f64>()
            .sqrt();
        v = w;
        if same.min(flipped) < tol {
            let av = a.matvec(&v).expect("square matrix");
            return Ok(EigenPair {
                value: dot(&v, &av),
                vector: v,
                iterations: it,
            });
        }
    }
    Err(SpectralError::NoConvergence {
        iterations: max_iter,
    })
}

/// The k largest-magnitude eigenpairs, found one at a time. After each one,
/// Hotelling deflation A <- A - lambda v v^T removes it from the matrix.
pub fn top_k(
    a: &Matrix,
    k: usize,
    tol: f64,
    max_iter: usize,
) -> Result<Vec<EigenPair>, SpectralError> {
    let n = check_symmetric(a)?;
    let mut work = a.clone();
    let mut pairs = Vec::with_capacity(k);
    for idx in 0..k.min(n) {
        let pair = power_iteration(&work, tol, max_iter, idx as u64)?;
        for i in 0..n {
            for j in 0..n {
                work[(i, j)] -= pair.value * pair.vector[i] * pair.vector[j];
            }
        }
        pairs.push(pair);
    }
    Ok(pairs)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn m(n: usize, v: &[f64]) -> Matrix {
        Matrix::from_vec(n, n, v.to_vec()).unwrap()
    }

    #[test]
    fn two_by_two() {
        let a = m(2, &[2.0, 1.0, 1.0, 2.0]);
        let pairs = top_k(&a, 2, 1e-12, 10_000).unwrap();
        assert!((pairs[0].value - 3.0).abs() < 1e-10);
        assert!((pairs[1].value - 1.0).abs() < 1e-10);
        let s = std::f64::consts::FRAC_1_SQRT_2;
        assert!((pairs[0].vector[0].abs() - s).abs() < 1e-8);
    }

    #[test]
    fn tridiagonal_known_spectrum() {
        // Eigenvalues of [[2,-1,0],[-1,2,-1],[0,-1,2]] are 2 + sqrt2, 2, 2 - sqrt2.
        let a = m(3, &[2.0, -1.0, 0.0, -1.0, 2.0, -1.0, 0.0, -1.0, 2.0]);
        let pairs = top_k(&a, 3, 1e-12, 100_000).unwrap();
        let r2 = 2f64.sqrt();
        for (p, want) in pairs.iter().zip([2.0 + r2, 2.0, 2.0 - r2]) {
            assert!((p.value - want).abs() < 1e-9, "{} vs {}", p.value, want);
        }
    }

    #[test]
    fn negative_dominant_eigenvalue() {
        let a = m(2, &[-5.0, 0.0, 0.0, 1.0]);
        let p = power_iteration(&a, 1e-12, 1000, 3).unwrap();
        assert!((p.value + 5.0).abs() < 1e-10);
    }

    #[test]
    fn rejects_bad_input() {
        let rect = Matrix::zeros(2, 3);
        assert_eq!(
            power_iteration(&rect, 1e-9, 10, 0).unwrap_err(),
            SpectralError::NotSquare(2, 3)
        );
        let asym = m(2, &[1.0, 2.0, 0.0, 1.0]);
        assert!(matches!(
            power_iteration(&asym, 1e-9, 10, 0),
            Err(SpectralError::NotSymmetric { .. })
        ));
        // Equal-magnitude eigenvalues +1 and -1: the iteration oscillates and must report it.
        let osc = m(2, &[0.0, 1.0, 1.0, 0.0]);
        assert!(matches!(
            power_iteration(&osc, 1e-12, 50, 1),
            Err(SpectralError::NoConvergence { .. })
        ));
    }
}
