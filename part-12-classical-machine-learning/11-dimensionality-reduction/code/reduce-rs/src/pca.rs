//! Principal component analysis: the covariance matrix, and its largest eigenvalues by
//! repeated multiplication of a random subspace.

use crate::{Matrix, Rng, add_scaled, dot, share};
use std::thread;

pub struct Pca {
    pub mean: Vec<f64>,
    /// One direction per row, the one with the largest variance first.
    pub components: Matrix,
    pub variances: Vec<f64>,
    /// The sum of the variances of all features.
    pub total: f64,
}

impl Pca {
    pub fn fit(x: &Matrix, k: usize, threads: usize) -> Self {
        let mut mean = vec![0.0; x.cols];
        for row in x.iter() {
            add_scaled(&mut mean, 1.0 / x.rows() as f64, row);
        }
        let covariance = covariance(x, &mean, threads);
        let total = (0..x.cols).map(|j| covariance.row(j)[j]).sum();
        let (variances, components) = largest_eigen(&covariance, k);
        Self {
            mean,
            components,
            variances,
            total,
        }
    }

    pub fn transform(&self, x: &Matrix) -> Matrix {
        let shift: Vec<f64> = self.components.iter().map(|c| dot(c, &self.mean)).collect();
        let mut z = x.dots(&self.components);
        for row in z.data.chunks_exact_mut(shift.len()) {
            add_scaled(row, -1.0, &shift);
        }
        z
    }

    pub fn inverse(&self, z: &Matrix) -> Matrix {
        let mut x = z.times(&self.components);
        for row in x.data.chunks_exact_mut(self.mean.len()) {
            add_scaled(row, 1.0, &self.mean);
        }
        x
    }
}

/// Every thread adds up its share of the rows, 128 at a time: a block is turned on its side,
/// so that every entry of the matrix is an inner product of two short stretches of memory.
fn covariance(x: &Matrix, mean: &[f64], threads: usize) -> Matrix {
    const BLOCK: usize = 128;
    let p = x.cols;
    let part = |rows: std::ops::Range<usize>| {
        let (mut sum, mut side) = (Matrix::zeros(p, p), vec![0.0; p * BLOCK]);
        for first in rows.clone().step_by(BLOCK) {
            let len = BLOCK.min(rows.end - first);
            for r in 0..len {
                for (j, (v, m)) in x.row(first + r).iter().zip(mean).enumerate() {
                    side[j * BLOCK + r] = v - m;
                }
            }
            let column = |j: usize| &side[j * BLOCK..][..len];
            for i in 0..p {
                for (j, s) in sum.row_mut(i).iter_mut().enumerate().skip(i) {
                    *s += dot(column(i), column(j));
                }
            }
        }
        sum
    };
    let mut sum = Matrix::zeros(p, p);
    thread::scope(|scope| {
        let parts = share(x.rows(), threads)
            .into_iter()
            .map(|rows| scope.spawn(|| part(rows)));
        for handle in parts.collect::<Vec<_>>() {
            add_scaled(&mut sum.data, 1.0, &handle.join().unwrap().data);
        }
    });
    for i in 0..p {
        for j in i..p {
            let value = sum.data[i * p + j] / (x.rows() - 1) as f64;
            (sum.data[i * p + j], sum.data[j * p + i]) = (value, value);
        }
    }
    sum
}

/// The k largest eigenvalues of a symmetric matrix and their vectors. A random subspace that is
/// multiplied by the matrix again and again turns towards the largest ones; inside it, a small
/// matrix is solved exactly.
pub fn largest_eigen(a: &Matrix, k: usize) -> (Vec<f64>, Matrix) {
    let size = (2 * k + 10).min(a.cols);
    let mut rng = Rng(1);
    let random = (0..size * a.cols).map(|_| rng.normal()).collect();
    let mut q = orthogonal_rows(Matrix::new(random, a.cols));
    for _ in 0..500 {
        let image = q.dots(a);
        let (values, turn) = eigen(q.dots(&image));
        let (vectors, images) = (turn.times(&q), turn.times(&image));
        let worst = (0..k).map(|i| {
            let mut rest = images.row(i).to_vec();
            add_scaled(&mut rest, -values[i], vectors.row(i));
            dot(&rest, &rest).sqrt()
        });
        if worst.fold(0.0, f64::max) < 1e-11 * values[0] {
            let mut vectors = vectors.head(k);
            vectors
                .data
                .chunks_exact_mut(a.cols)
                .for_each(point_forward);
            return (values[..k].to_vec(), vectors);
        }
        q = orthogonal_rows(images);
    }
    panic!("no convergence")
}

/// Makes the entry with the largest size positive, as scikit-learn does.
fn point_forward(v: &mut [f64]) {
    if v.iter()
        .fold(0.0, |a: f64, &b| if b.abs() > a.abs() { b } else { a })
        < 0.0
    {
        v.iter_mut().for_each(|v| *v = -*v);
    }
}

/// Gram and Schmidt, twice for the sake of rounding errors.
fn orthogonal_rows(mut q: Matrix) -> Matrix {
    for i in 0..q.rows() {
        let (done, rest) = q.data.split_at_mut(i * q.cols);
        let v = &mut rest[..q.cols];
        for _ in 0..2 {
            for u in done.chunks_exact(q.cols) {
                add_scaled(v, -dot(u, v), u);
            }
        }
        let length = dot(v, v).sqrt();
        v.iter_mut().for_each(|v| *v /= length);
    }
    q
}

/// All eigenvalues of a small symmetric matrix, the largest first, and their vectors in rows:
/// Jacobi's method, which turns two axes at a time until nothing is left off the diagonal.
pub fn eigen(mut a: Matrix) -> (Vec<f64>, Matrix) {
    let n = a.cols;
    let mut v = Matrix::zeros(n, n);
    (0..n).for_each(|i| v.data[i * n + i] = 1.0);
    let scale = dot(&a.data, &a.data).sqrt();
    for _ in 0..60 {
        let mut turned = false;
        for i in 0..n {
            for j in i + 1..n {
                let off = a.data[i * n + j];
                if off.abs() <= 1e-17 * scale {
                    continue;
                }
                turned = true;
                let ratio = (a.data[j * n + j] - a.data[i * n + i]) / (2.0 * off);
                let t = ratio.signum() / (ratio.abs() + ratio.hypot(1.0));
                let c = 1.0 / t.hypot(1.0);
                let s = t * c;
                for r in 0..n {
                    let (x, y) = (a.data[r * n + i], a.data[r * n + j]);
                    (a.data[r * n + i], a.data[r * n + j]) = (c * x - s * y, s * x + c * y);
                }
                turn_rows(&mut a, i, j, c, s);
                turn_rows(&mut v, i, j, c, s);
            }
        }
        if !turned {
            break;
        }
    }
    let mut order: Vec<usize> = (0..n).collect();
    order.sort_by(|&i, &j| a.row(j)[j].total_cmp(&a.row(i)[i]));
    let vectors = order.iter().flat_map(|&i| v.row(i).to_vec()).collect();
    (
        order.iter().map(|&i| a.row(i)[i]).collect(),
        Matrix::new(vectors, n),
    )
}

fn turn_rows(m: &mut Matrix, i: usize, j: usize, c: f64, s: f64) {
    let (upper, lower) = m.data.split_at_mut(j * m.cols);
    let rows = upper[i * m.cols..][..m.cols]
        .iter_mut()
        .zip(&mut lower[..m.cols]);
    for (x, y) in rows {
        (*x, *y) = (c * *x - s * *y, s * *x + c * *y);
    }
}
