//! Chapter 1.5: a linear layer and softmax cross-entropy with hand-derived
//! backward passes, built on the `matrix` crate from chapter 1.2.
//!
//! Shapes follow the series convention: a batch X is n x d (one example per row),
//! W is d x k, b has length k, logits Z = X W + b are n x k.

use matrix::{Matrix, ShapeError};

/// Row-wise softmax, computed stably by subtracting each row's maximum.
pub fn softmax_rows(z: &Matrix) -> Matrix {
    let (n, k) = z.shape();
    let mut p = Matrix::zeros(n, k);
    for i in 0..n {
        let max = (0..k).map(|j| z[(i, j)]).fold(f64::NEG_INFINITY, f64::max);
        let mut sum = 0.0;
        for j in 0..k {
            let e = (z[(i, j)] - max).exp();
            p[(i, j)] = e;
            sum += e;
        }
        for j in 0..k {
            p[(i, j)] /= sum;
        }
    }
    p
}

/// Mean cross-entropy -log softmax(z_i)[y_i], computed as logsumexp(z_i) - z_i[y_i].
pub fn cross_entropy(z: &Matrix, labels: &[usize]) -> f64 {
    let (n, k) = z.shape();
    assert_eq!(labels.len(), n, "one label per row");
    let mut total = 0.0;
    for (i, &y) in labels.iter().enumerate() {
        assert!(y < k, "label {y} out of range for {k} classes");
        let max = (0..k).map(|j| z[(i, j)]).fold(f64::NEG_INFINITY, f64::max);
        let lse = max + (0..k).map(|j| (z[(i, j)] - max).exp()).sum::<f64>().ln();
        total += lse - z[(i, y)];
    }
    total / n as f64
}

/// Gradient of the mean cross-entropy with respect to the logits: (P - Y) / n.
pub fn cross_entropy_backward(z: &Matrix, labels: &[usize]) -> Matrix {
    let (n, _) = z.shape();
    let mut g = softmax_rows(z);
    for (i, &y) in labels.iter().enumerate() {
        g[(i, y)] -= 1.0;
    }
    let (rows, cols) = g.shape();
    for i in 0..rows {
        for j in 0..cols {
            g[(i, j)] /= n as f64;
        }
    }
    g
}

/// Gradients of a scalar loss with respect to a linear layer's parameters and input.
pub struct Grads {
    pub dw: Matrix,
    pub db: Vec<f64>,
    pub dx: Matrix,
}

pub struct Linear {
    pub w: Matrix,
    pub b: Vec<f64>,
}

impl Linear {
    pub fn new(w: Matrix, b: Vec<f64>) -> Result<Self, ShapeError> {
        if w.shape().1 != b.len() {
            return Err(ShapeError {
                left: w.shape(),
                right: (b.len(), 1),
                op: "pair weights with bias",
            });
        }
        Ok(Linear { w, b })
    }

    /// Z = X W + b, with b added to every row.
    pub fn forward(&self, x: &Matrix) -> Result<Matrix, ShapeError> {
        let mut z = x.matmul(&self.w)?;
        let (n, k) = z.shape();
        for i in 0..n {
            for j in 0..k {
                z[(i, j)] += self.b[j];
            }
        }
        Ok(z)
    }

    /// Given dL/dZ (n x k): dW = X^T dZ, db = column sums of dZ, dX = dZ W^T.
    pub fn backward(&self, x: &Matrix, dz: &Matrix) -> Result<Grads, ShapeError> {
        let dw = x.transpose().matmul(dz)?;
        let dx = dz.matmul(&self.w.transpose())?;
        let (n, k) = dz.shape();
        let db = (0..k).map(|j| (0..n).map(|i| dz[(i, j)]).sum()).collect();
        Ok(Grads { dw, db, dx })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn filled(rows: usize, cols: usize, seed: u64) -> Matrix {
        let mut s = seed;
        let data = (0..rows * cols)
            .map(|_| {
                s = s
                    .wrapping_mul(6364136223846793005)
                    .wrapping_add(1442695040888963407);
                ((s >> 11) as f64 / (1u64 << 53) as f64) * 2.0 - 1.0
            })
            .collect();
        Matrix::from_vec(rows, cols, data).unwrap()
    }

    /// Central-difference gradient of `f` with respect to every entry of `m`.
    fn numeric<F: Fn(&Matrix) -> f64>(f: F, m: &Matrix) -> Matrix {
        let (r, c) = m.shape();
        let mut g = Matrix::zeros(r, c);
        let mut work = m.clone();
        let h = 1e-6;
        for i in 0..r {
            for j in 0..c {
                let old = work[(i, j)];
                work[(i, j)] = old + h;
                let up = f(&work);
                work[(i, j)] = old - h;
                let down = f(&work);
                work[(i, j)] = old;
                g[(i, j)] = (up - down) / (2.0 * h);
            }
        }
        g
    }

    #[test]
    fn softmax_rows_are_distributions_and_stable() {
        let z = Matrix::from_vec(2, 3, vec![1000.0, 1001.0, 1002.0, -5.0, 0.0, 5.0]).unwrap();
        let p = softmax_rows(&z);
        for i in 0..2 {
            let s: f64 = (0..3).map(|j| p[(i, j)]).sum();
            assert!((s - 1.0).abs() < 1e-12);
        }
        assert!(p[(0, 2)].is_finite() && (p[(0, 2)] - 0.665_240_955_774_821_6).abs() < 1e-12);
        assert!(cross_entropy(&z, &[0, 2]).is_finite());
    }

    #[test]
    fn backward_matches_finite_differences() {
        let (n, d, k) = (5, 4, 3);
        let x = filled(n, d, 1);
        let layer = Linear::new(filled(d, k, 2), vec![0.1, -0.2, 0.3]).unwrap();
        let labels = [0usize, 2, 1, 1, 0];
        let loss_w = |w: &Matrix| {
            let l = Linear::new(w.clone(), layer.b.clone()).unwrap();
            cross_entropy(&l.forward(&x).unwrap(), &labels)
        };
        let loss_x = |xm: &Matrix| cross_entropy(&layer.forward(xm).unwrap(), &labels);
        let z = layer.forward(&x).unwrap();
        let g = layer
            .backward(&x, &cross_entropy_backward(&z, &labels))
            .unwrap();
        assert!(g.dw.max_abs_diff(&numeric(loss_w, &layer.w)) < 1e-8);
        assert!(g.dx.max_abs_diff(&numeric(loss_x, &x)) < 1e-8);
        // Bias: perturb one entry at a time.
        for j in 0..k {
            let h = 1e-6;
            let mut bp = layer.b.clone();
            bp[j] += h;
            let up = cross_entropy(
                &Linear::new(layer.w.clone(), bp.clone())
                    .unwrap()
                    .forward(&x)
                    .unwrap(),
                &labels,
            );
            bp[j] -= 2.0 * h;
            let down = cross_entropy(
                &Linear::new(layer.w.clone(), bp)
                    .unwrap()
                    .forward(&x)
                    .unwrap(),
                &labels,
            );
            assert!((g.db[j] - (up - down) / (2.0 * h)).abs() < 1e-8);
        }
    }

    #[test]
    fn shape_errors() {
        assert!(Linear::new(Matrix::zeros(4, 3), vec![0.0; 2]).is_err());
        let layer = Linear::new(Matrix::zeros(4, 3), vec![0.0; 3]).unwrap();
        assert!(layer.forward(&Matrix::zeros(2, 5)).is_err());
    }
}
