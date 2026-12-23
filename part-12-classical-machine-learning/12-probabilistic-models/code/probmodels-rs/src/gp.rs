//! Gaussian process regression with a Matern 5/2 kernel and one length scale per feature.
//! The settings are the logarithms of the signal variance, the noise variance and the
//! length scales.

use crate::{Matrix, dot, share};
use std::thread;

/// The kernel for a squared distance, and -2 times its derivative.
fn matern(r2: f64) -> (f64, f64) {
    let r = (5.0 * r2).sqrt();
    let decay = (-r).exp();
    (
        (1.0 + r + r * r / 3.0) * decay,
        5.0 / 3.0 * (1.0 + r) * decay,
    )
}

fn scaled(x: &Matrix, settings: &[f64]) -> Matrix {
    let mut z = x.clone();
    for row in z.data.chunks_exact_mut(x.cols) {
        let scales = settings[2..].iter();
        row.iter_mut().zip(scales).for_each(|(v, s)| *v /= s.exp());
    }
    z
}

fn squared_distance(a: &[f64], b: &[f64]) -> f64 {
    a.iter().zip(b).map(|(a, b)| (a - b) * (a - b)).sum()
}

/// The lower triangle L with L Lᵀ = A, from the lower triangle of A. Every thread finishes
/// its own rows, 64 columns at a time. `None` if A is not positive definite.
pub fn cholesky(a: &mut Matrix, threads: usize) -> Option<()> {
    let n = a.cols;
    for first in (0..n).step_by(64) {
        let end = (first + 64).min(n);
        let (done, below) = a.data.split_at_mut(end * n);
        for i in first..end {
            for j in first..=i {
                let (upper, row) = done.split_at_mut(i * n);
                if j < i {
                    let pivot = &upper[j * n..][..n];
                    row[j] = (row[j] - dot(&row[..j], &pivot[..j])) / pivot[j];
                } else {
                    row[i] = (row[i] - dot(&row[..i], &row[..i])).sqrt();
                    if row[i].is_nan() || row[i] <= 0.0 {
                        return None;
                    }
                }
            }
        }
        let done = &*done;
        let rows = (n - end).div_ceil(threads).max(1);
        thread::scope(|scope| {
            for part in below.chunks_mut(rows * n) {
                scope.spawn(move || {
                    for row in part.chunks_exact_mut(n) {
                        for j in first..end {
                            let pivot = &done[j * n..][..n];
                            row[j] = (row[j] - dot(&row[..j], &pivot[..j])) / pivot[j];
                        }
                    }
                });
            }
        });
    }
    Some(())
}

/// Solves L v = b in place.
fn forward(root: &Matrix, b: &mut [f64]) {
    for i in 0..b.len() {
        let row = root.row(i);
        b[i] = (b[i] - dot(&row[..i], &b[..i])) / row[i];
    }
}

/// Solves Lᵀ v = b in place.
fn backward(root: &Matrix, b: &mut [f64]) {
    for i in (0..b.len()).rev() {
        let row = root.row(i);
        b[i] /= row[i];
        let (left, right) = b.split_at_mut(i);
        for (l, r) in left.iter_mut().zip(row) {
            *l -= r * right[0];
        }
    }
}

/// A Gaussian process that has seen its data.
pub struct Gp {
    z: Matrix,
    settings: Vec<f64>,
    root: Matrix,
    alpha: Vec<f64>,
}

impl Gp {
    pub fn new(x: &Matrix, y: &[f64], settings: &[f64], threads: usize) -> Option<Self> {
        let (n, z) = (y.len(), scaled(x, settings));
        let (signal, noise) = (settings[0].exp(), settings[1].exp());
        let mut root = Matrix::zeros(n, n);
        for i in 0..n {
            for j in 0..=i {
                let r2 = squared_distance(z.row(i), z.row(j));
                root.data[i * n + j] = signal * matern(r2).0;
            }
            root.data[i * n + i] += noise;
        }
        cholesky(&mut root, threads)?;
        let mut alpha = y.to_vec();
        forward(&root, &mut alpha);
        backward(&root, &mut alpha);
        let settings = settings.to_vec();
        Some(Self {
            z,
            settings,
            root,
            alpha,
        })
    }

    /// Mean and standard deviation of a new measurement at every row of `new`.
    pub fn predict(&self, new: &Matrix) -> Vec<(f64, f64)> {
        let (signal, noise) = (self.settings[0].exp(), self.settings[1].exp());
        let points = scaled(new, &self.settings);
        let predict = |point: &[f64]| {
            let distances = self.z.iter().map(|z| squared_distance(z, point));
            let mut near: Vec<f64> = distances.map(|r2| signal * matern(r2).0).collect();
            let mean = dot(&near, &self.alpha);
            forward(&self.root, &mut near);
            (mean, (signal + noise - dot(&near, &near)).sqrt())
        };
        points.iter().map(predict).collect()
    }

    /// log p(y | x, settings), and its slope in every setting.
    pub fn evidence(&self, y: &[f64]) -> (f64, Vec<f64>) {
        let (n, root) = (y.len(), &self.root);
        let (signal, noise) = (self.settings[0].exp(), self.settings[1].exp());
        let half_log: f64 = (0..n).map(|i| root.row(i)[i].ln()).sum();
        let constant = 0.5 * n as f64 * std::f64::consts::TAU.ln();
        let value = -0.5 * dot(y, &self.alpha) - half_log - constant;
        // row j of `inverse` is column j of L⁻¹, so its rows' products give (L Lᵀ)⁻¹
        let mut inverse = Matrix::zeros(n, n);
        for j in 0..n {
            let column = inverse.row_mut(j);
            column[j] = 1.0 / root.row(j)[j];
            for i in j + 1..n {
                let row = root.row(i);
                column[i] = -dot(&row[j..i], &column[j..i]) / row[i];
            }
        }
        let mut slope = vec![0.0; self.settings.len()];
        for i in 0..n {
            for j in 0..=i {
                let known = dot(&inverse.row(i)[i..], &inverse.row(j)[i..]);
                let w = self.alpha[i] * self.alpha[j] - known;
                if i == j {
                    slope[0] += 0.5 * w * signal;
                    slope[1] += 0.5 * w * noise;
                    continue;
                }
                let (a, b) = (self.z.row(i), self.z.row(j));
                let (k, steep) = matern(squared_distance(a, b));
                slope[0] += w * signal * k;
                for ((s, a), b) in slope[2..].iter_mut().zip(a).zip(b) {
                    *s += w * signal * steep * (a - b) * (a - b);
                }
            }
        }
        (value, slope)
    }
}

/// The settings with the largest evidence near `start`: BFGS steps with a line search.
pub fn fit(x: &Matrix, y: &[f64], start: &[f64], threads: usize) -> Option<(Vec<f64>, f64)> {
    let look = |at: &[f64]| {
        let inside = at.iter().all(|v| v.abs() < 10.0);
        let gp = inside.then(|| Gp::new(x, y, at, threads)).flatten()?;
        Some(gp.evidence(y))
    };
    let m = start.len();
    let mut at = start.to_vec();
    let (mut value, mut slope) = look(&at)?;
    let mut curve = Matrix::zeros(m, m); // the inverse of the curvature, as far as known
    (0..m).for_each(|i| curve.row_mut(i)[i] = 1.0 / slope.iter().map(|s| s.abs()).sum::<f64>());
    for _ in 0..200 {
        let direction: Vec<f64> = curve.iter().map(|row| dot(row, &slope)).collect();
        let gain = dot(&direction, &slope);
        let found = (0..30).find_map(|halvings| {
            let step = 0.5_f64.powi(halvings);
            let next: Vec<f64> = at
                .iter()
                .zip(&direction)
                .map(|(a, d)| a + step * d)
                .collect();
            let (v, s) = look(&next)?;
            (v > value + 1e-4 * step * gain).then_some((next, v, s))
        });
        let Some((next, new_value, new_slope)) = found else {
            break;
        };
        let moved: Vec<f64> = next.iter().zip(&at).map(|(a, b)| a - b).collect();
        let bent: Vec<f64> = slope.iter().zip(&new_slope).map(|(a, b)| a - b).collect();
        let done = new_value - value < 1e-9 * value.abs();
        (at, value, slope) = (next, new_value, new_slope);
        if done {
            break;
        }
        let along = dot(&moved, &bent);
        if along > 0.0 {
            let pulled: Vec<f64> = curve.iter().map(|row| dot(row, &bent)).collect();
            let factor = 1.0 + dot(&bent, &pulled) / along;
            for i in 0..m {
                for j in 0..m {
                    curve.row_mut(i)[j] += (factor * moved[i] * moved[j]
                        - pulled[i] * moved[j]
                        - moved[i] * pulled[j])
                        / along;
                }
            }
        }
    }
    Some((at, value))
}

/// Predictions for many points, shared between threads.
pub fn predict_all(gp: &Gp, new: &Matrix, threads: usize) -> Vec<(f64, f64)> {
    let cols = new.cols;
    thread::scope(|scope| {
        let part = |range: std::ops::Range<usize>| {
            let rows = new.data[range.start * cols..range.end * cols].to_vec();
            scope.spawn(move || gp.predict(&Matrix::new(rows, cols)))
        };
        let workers: Vec<_> = share(new.rows(), threads).map(part).collect();
        let parts = workers.into_iter().map(|w| w.join().expect("no panic"));
        parts.flatten().collect()
    })
}
