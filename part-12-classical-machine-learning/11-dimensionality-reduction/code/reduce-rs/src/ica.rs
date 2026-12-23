//! Independent component analysis by the fixed point of FastICA.

use crate::{
    Matrix, add_scaled, dot,
    pca::{Pca, eigen},
};

pub struct Ica {
    pub mean: Vec<f64>,
    /// Sources are the products of its rows with a centred point.
    pub unmixing: Matrix,
    pub rounds: usize,
}

impl Ica {
    /// As many sources as `start` has rows. Stops when no direction turns any more.
    pub fn fit(x: &Matrix, start: &Matrix, tolerance: f64) -> Self {
        let (n, k) = (x.rows() as f64, start.cols);
        let pca = Pca::fit(x, k, 1);
        let mut whitening = pca.components;
        for (row, variance) in whitening.data.chunks_exact_mut(x.cols).zip(&pca.variances) {
            let scale = row[0].signum() / (variance * (n - 1.0) / n).sqrt();
            row.iter_mut().for_each(|v| *v *= scale);
        }
        let z = project(x, &pca.mean, &whitening);
        let (mut w, mut rounds) = (orthonormal(start), 0);
        loop {
            rounds += 1;
            let (mut new, mut slope) = (Matrix::zeros(k, k), vec![0.0; k]);
            for row in z.iter() {
                for (j, slope) in slope.iter_mut().enumerate() {
                    let g = dot(w.row(j), row).tanh();
                    *slope += (1.0 - g * g) / n;
                    add_scaled(new.row_mut(j), g / n, row);
                }
            }
            for (j, slope) in slope.iter().enumerate() {
                add_scaled(new.row_mut(j), -slope, w.row(j));
            }
            let new = orthonormal(&new);
            let turned = new
                .iter()
                .zip(w.iter())
                .map(|(a, b)| (dot(a, b).abs() - 1.0).abs());
            let largest = turned.fold(0.0, f64::max);
            w = new;
            if largest < tolerance || rounds == 1000 {
                let unmixing = w.times(&whitening);
                return Self {
                    mean: pca.mean,
                    unmixing,
                    rounds,
                };
            }
        }
    }

    pub fn sources(&self, x: &Matrix) -> Matrix {
        project(x, &self.mean, &self.unmixing)
    }
}

fn project(x: &Matrix, mean: &[f64], directions: &Matrix) -> Matrix {
    let mut z = x.dots(directions);
    let shift = Matrix::new(mean.to_vec(), mean.len()).dots(directions);
    z.data
        .chunks_exact_mut(shift.cols)
        .for_each(|row| add_scaled(row, -1.0, &shift.data));
    z
}

/// The nearest matrix with orthonormal rows: (w w')^(-1/2) w.
fn orthonormal(w: &Matrix) -> Matrix {
    let (values, vectors) = eigen(w.dots(w));
    let mut scaled = vectors.clone();
    for (row, value) in scaled.data.chunks_exact_mut(w.rows()).zip(values) {
        row.iter_mut().for_each(|v| *v /= value.sqrt());
    }
    let transposed = |m: &Matrix| {
        let data = (0..m.cols)
            .flat_map(|j| m.iter().map(move |row| row[j]))
            .collect();
        Matrix::new(data, m.rows())
    };
    transposed(&vectors).times(&scaled).times(w)
}
