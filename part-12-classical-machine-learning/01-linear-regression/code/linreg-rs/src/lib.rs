//! Linear regression from scratch, with no external crates.
//!
//! `Accumulator` gathers the sufficient statistics X^T X and X^T y in one pass,
//! so data can be streamed or split across machines; `LinearModel` holds the
//! fitted weights (weights[0] is the intercept).

use std::fmt;

/// Everything that can go wrong while fitting.
#[derive(Debug, Clone, PartialEq)]
pub enum FitError {
    EmptyData,
    DimensionMismatch {
        expected: usize,
        found: usize,
    },
    /// X^T X is singular or numerically close to it (e.g. duplicated features).
    NotPositiveDefinite,
}

impl fmt::Display for FitError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FitError::EmptyData => write!(f, "no training examples"),
            FitError::DimensionMismatch { expected, found } => {
                write!(f, "expected {expected} values, found {found}")
            }
            FitError::NotPositiveDefinite => {
                write!(f, "X^T X is singular: features are linearly dependent")
            }
        }
    }
}

impl std::error::Error for FitError {}

/// Running sums of X^T X and X^T y, with the intercept column built in.
#[derive(Debug, Clone)]
pub struct Accumulator {
    p: usize,      // number of weights = features + 1
    n: usize,      // examples seen
    xtx: Vec<f64>, // p x p, row-major; only the upper triangle is updated
    xty: Vec<f64>, // length p
    row: Vec<f64>, // scratch buffer holding [1, x_1, ..., x_d]
}

impl Accumulator {
    pub fn new(n_features: usize) -> Self {
        let p = n_features + 1;
        Self {
            p,
            n: 0,
            xtx: vec![0.0; p * p],
            xty: vec![0.0; p],
            row: vec![1.0; p],
        }
    }

    /// Add one example. Cost: O(p^2) time, no allocation.
    pub fn add(&mut self, x: &[f64], y: f64) -> Result<(), FitError> {
        let p = self.p;
        if x.len() != p - 1 {
            return Err(FitError::DimensionMismatch {
                expected: p - 1,
                found: x.len(),
            });
        }
        self.row[1..].copy_from_slice(x);
        for i in 0..p {
            let zi = self.row[i];
            self.xty[i] += zi * y;
            // Upper triangle of row i: entries (i, i..p).
            let upper = &mut self.xtx[i * p + i..(i + 1) * p];
            for (dst, &zj) in upper.iter_mut().zip(&self.row[i..]) {
                *dst += zi * zj;
            }
        }
        self.n += 1;
        Ok(())
    }

    /// Combine with statistics gathered elsewhere (another thread, shard or machine).
    pub fn merge(&mut self, other: &Accumulator) -> Result<(), FitError> {
        if other.p != self.p {
            return Err(FitError::DimensionMismatch {
                expected: self.p,
                found: other.p,
            });
        }
        self.xtx
            .iter_mut()
            .zip(&other.xtx)
            .for_each(|(a, b)| *a += b);
        self.xty
            .iter_mut()
            .zip(&other.xty)
            .for_each(|(a, b)| *a += b);
        self.n += other.n;
        Ok(())
    }

    /// Solve the normal equations (X^T X) w = X^T y by Cholesky factorization.
    pub fn solve(&self) -> Result<LinearModel, FitError> {
        if self.n == 0 {
            return Err(FitError::EmptyData);
        }
        let p = self.p;
        let mut a = self.xtx.clone();
        for i in 0..p {
            for j in 0..i {
                a[i * p + j] = a[j * p + i]; // mirror the upper triangle
            }
        }
        let weights = cholesky_solve(&mut a, &self.xty, p)?;
        Ok(LinearModel { weights })
    }
}

/// Solve A w = b for symmetric positive definite A (overwritten with its factor L).
fn cholesky_solve(a: &mut [f64], b: &[f64], p: usize) -> Result<Vec<f64>, FitError> {
    // Factor A = L L^T, storing L in the lower triangle of `a`.
    for j in 0..p {
        let original = a[j * p + j];
        let mut d = original;
        for k in 0..j {
            d -= a[j * p + k] * a[j * p + k];
        }
        // Reject pivots that are not clearly positive relative to the original entry.
        let tolerance = 1e-12 * original.abs().max(1.0);
        if d.is_nan() || d <= tolerance {
            return Err(FitError::NotPositiveDefinite);
        }
        let ljj = d.sqrt();
        a[j * p + j] = ljj;
        for i in (j + 1)..p {
            let mut s = a[i * p + j];
            for k in 0..j {
                s -= a[i * p + k] * a[j * p + k];
            }
            a[i * p + j] = s / ljj;
        }
    }
    // Forward substitution: L z = b.
    let mut z = vec![0.0; p];
    for i in 0..p {
        let s: f64 = (0..i).map(|k| a[i * p + k] * z[k]).sum();
        z[i] = (b[i] - s) / a[i * p + i];
    }
    // Back substitution: L^T w = z.
    let mut w = vec![0.0; p];
    for i in (0..p).rev() {
        let s: f64 = ((i + 1)..p).map(|k| a[k * p + i] * w[k]).sum();
        w[i] = (z[i] - s) / a[i * p + i];
    }
    Ok(w)
}

/// A fitted model: prediction = weights[0] + sum_j weights[j+1] * x[j].
#[derive(Debug, Clone, PartialEq)]
pub struct LinearModel {
    pub weights: Vec<f64>,
}

impl LinearModel {
    /// Closed-form fit through the normal equations.
    pub fn fit(x: &[Vec<f64>], y: &[f64]) -> Result<Self, FitError> {
        check_shapes(x, y)?;
        let mut acc = Accumulator::new(x[0].len());
        for (xi, &yi) in x.iter().zip(y) {
            acc.add(xi, yi)?;
        }
        acc.solve()
    }

    /// Batch gradient descent on the mean squared error.
    pub fn fit_gd(x: &[Vec<f64>], y: &[f64], lr: f64, epochs: usize) -> Result<Self, FitError> {
        check_shapes(x, y)?;
        let n = x.len() as f64;
        let mut model = LinearModel {
            weights: vec![0.0; x[0].len() + 1],
        };
        let mut grad = vec![0.0; model.weights.len()];
        for _ in 0..epochs {
            grad.iter_mut().for_each(|g| *g = 0.0);
            for (xi, &yi) in x.iter().zip(y) {
                let err = model.predict_one(xi) - yi;
                grad[0] += err;
                for (g, &xij) in grad[1..].iter_mut().zip(xi) {
                    *g += err * xij;
                }
            }
            for (w, g) in model.weights.iter_mut().zip(&grad) {
                *w -= lr * 2.0 / n * g;
            }
        }
        Ok(model)
    }

    pub fn predict_one(&self, x: &[f64]) -> f64 {
        self.weights[0]
            + self.weights[1..]
                .iter()
                .zip(x)
                .map(|(w, xi)| w * xi)
                .sum::<f64>()
    }

    pub fn predict(&self, x: &[Vec<f64>]) -> Vec<f64> {
        x.iter().map(|xi| self.predict_one(xi)).collect()
    }
}

/// Coefficient of determination: 1 - SSE / SST.
pub fn r2_score(y: &[f64], y_hat: &[f64]) -> f64 {
    let mean = y.iter().sum::<f64>() / y.len() as f64;
    let sse: f64 = y.iter().zip(y_hat).map(|(a, b)| (a - b).powi(2)).sum();
    let sst: f64 = y.iter().map(|a| (a - mean).powi(2)).sum();
    1.0 - sse / sst
}

fn check_shapes(x: &[Vec<f64>], y: &[f64]) -> Result<(), FitError> {
    if x.is_empty() {
        return Err(FitError::EmptyData);
    }
    if x.len() != y.len() {
        return Err(FitError::DimensionMismatch {
            expected: x.len(),
            found: y.len(),
        });
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn worked_example() -> (Vec<Vec<f64>>, Vec<f64>) {
        let x = vec![vec![1.0], vec![2.0], vec![3.0], vec![4.0], vec![5.0]];
        let y = vec![2.0, 4.0, 5.0, 4.0, 5.0];
        (x, y)
    }

    fn close(a: f64, b: f64) -> bool {
        (a - b).abs() < 1e-9
    }

    #[test]
    fn matches_the_hand_calculation() {
        let (x, y) = worked_example();
        let m = LinearModel::fit(&x, &y).unwrap();
        assert!(close(m.weights[0], 2.2) && close(m.weights[1], 0.6));
        assert!(close(r2_score(&y, &m.predict(&x)), 0.6));
    }

    #[test]
    fn gradient_descent_agrees_with_closed_form() {
        let (x, y) = worked_example();
        let gd = LinearModel::fit_gd(&x, &y, 0.05, 5_000).unwrap();
        assert!(close(gd.weights[0], 2.2) && close(gd.weights[1], 0.6));
    }

    #[test]
    fn merged_shards_equal_one_pass() {
        let (x, y) = worked_example();
        let (mut left, mut right) = (Accumulator::new(1), Accumulator::new(1));
        for (i, (xi, &yi)) in x.iter().zip(&y).enumerate() {
            if i < 2 {
                left.add(xi, yi).unwrap()
            } else {
                right.add(xi, yi).unwrap()
            }
        }
        left.merge(&right).unwrap();
        assert_eq!(left.solve().unwrap(), LinearModel::fit(&x, &y).unwrap());
    }

    #[test]
    fn duplicated_feature_is_rejected() {
        let x = vec![vec![1.0, 1.0], vec![2.0, 2.0], vec![3.0, 3.0]];
        let y = vec![1.0, 2.0, 3.0];
        assert_eq!(LinearModel::fit(&x, &y), Err(FitError::NotPositiveDefinite));
    }

    #[test]
    fn wrong_shapes_are_rejected() {
        let x = vec![vec![1.0], vec![2.0]];
        assert_eq!(
            LinearModel::fit(&x, &[1.0]),
            Err(FitError::DimensionMismatch {
                expected: 2,
                found: 1
            })
        );
    }
}
