//! The double-descent fit and the primal and dual ridge solves with nalgebra 0.35, checked
//! against the NumPy results that double_descent.py saved.

use nalgebra::{DMatrix, DVector};
use slt_rs::SplitMix64;
use std::{error::Error, fs, time::Instant};

type Rows = Vec<Vec<f64>>;

fn read_csv(path: &str, header: bool) -> Result<Rows, Box<dyn Error>> {
    let text = fs::read_to_string(path)?;
    let mut rows = Vec::new();
    for line in text.lines().skip(usize::from(header)) {
        let row = line
            .split(',')
            .map(str::parse::<f64>)
            .collect::<Result<Vec<_>, _>>()?;
        rows.push(row);
    }
    Ok(rows)
}

/// Splits rows of (z1..z5, y) into a matrix of inputs and a vector of targets.
fn inputs_and_target(rows: &Rows) -> (DMatrix<f64>, DVector<f64>) {
    let d = rows[0].len() - 1;
    let z = DMatrix::from_fn(rows.len(), d, |i, j| rows[i][j]);
    let y = DVector::from_fn(rows.len(), |i, _| rows[i][d]);
    (z, y)
}

/// Random Fourier features sqrt(2/p) cos(z . w_j + b_j) for the first p rows of `wb`.
fn features(z: &DMatrix<f64>, wb: &Rows, p: usize) -> DMatrix<f64> {
    let d = z.ncols();
    let w = DMatrix::from_fn(p, d, |j, k| wb[j][k]);
    let mut f = z * w.transpose();
    let scale = (2.0 / p as f64).sqrt();
    for (j, mut col) in f.column_iter_mut().enumerate() {
        let b = wb[j][d];
        col.iter_mut().for_each(|v| *v = scale * (*v + b).cos());
    }
    f
}

/// Least squares by SVD: the minimum-norm solution when there are more columns than rows.
/// Singular values below eps * max(n, p) * s_max count as zero, as in NumPy's lstsq.
fn min_norm(f: &DMatrix<f64>, y: &DVector<f64>) -> DVector<f64> {
    let svd = f.clone().svd(true, true);
    let cutoff = f64::EPSILON * f.nrows().max(f.ncols()) as f64 * svd.singular_values.max();
    svd.solve(y, cutoff).expect("U and V were computed")
}

fn mse(f: &DMatrix<f64>, coef: &DVector<f64>, y: &DVector<f64>) -> f64 {
    (f * coef - y).norm_squared() / y.len() as f64
}

fn primal(x: &DMatrix<f64>, y: &DVector<f64>, lam: f64) -> DVector<f64> {
    let p = x.ncols();
    let a = x.transpose() * x + DMatrix::<f64>::identity(p, p) * lam;
    a.cholesky()
        .expect("positive definite")
        .solve(&(x.transpose() * y))
}

fn dual(x: &DMatrix<f64>, y: &DVector<f64>, lam: f64) -> DVector<f64> {
    let n = x.nrows();
    let a = x * x.transpose() + DMatrix::<f64>::identity(n, n) * lam;
    x.transpose() * a.cholesky().expect("positive definite").solve(y)
}

fn best_of_three<T>(mut f: impl FnMut() -> T) -> f64 {
    let mut best = f64::INFINITY;
    for _ in 0..3 {
        let start = Instant::now();
        std::hint::black_box(f());
        best = best.min(start.elapsed().as_secs_f64() * 1000.0);
    }
    best
}

fn main() -> Result<(), Box<dyn Error>> {
    // 1. One repetition of the double-descent experiment, against NumPy.
    let (z, y) = inputs_and_target(&read_csv("../python/dd_train.csv", false)?);
    let (z_test, y_test) = inputs_and_target(&read_csv("../python/dd_test.csv", false)?);
    let wb = read_csv("../python/dd_features.csv", false)?;
    println!("double descent, one repetition: nalgebra SVD against NumPy lstsq");
    println!("     p   train MSE     test MSE   NumPy test MSE   relative difference");
    for r in read_csv("../python/dd_reference.csv", true)? {
        let p = r[0] as usize;
        let f = features(&z, &wb, p);
        let coef = min_norm(&f, &y);
        let train = mse(&f, &coef, &y);
        let test = mse(&features(&z_test, &wb, p), &coef, &y_test);
        println!(
            "  {p:>4}  {train:10.3e}  {test:11.6}  {:15.6}  {:20.1e}",
            r[2],
            (test - r[2]).abs() / r[2]
        );
    }

    // 2. Ridge with n = 500 rows: primal, dual and SVD, best of three, one thread.
    println!("\nridge, n = 500, lambda = 0.001: milliseconds, best of three");
    println!("      p    primal      dual       SVD   max |primal - dual|");
    let mut rng = SplitMix64::new(6);
    let n = 500;
    for p in [250usize, 500, 1000, 2000, 4000] {
        let scale = 1.0 / (p as f64).sqrt();
        let x = DMatrix::from_fn(n, p, |_, _| rng.next_gaussian() * scale);
        let yr = DVector::from_fn(n, |_, _| rng.next_gaussian());
        let t_dual = best_of_three(|| dual(&x, &yr, 1e-3));
        let t_svd = best_of_three(|| min_norm(&x, &yr));
        if p <= 2000 {
            let diff = (primal(&x, &yr, 1e-3) - dual(&x, &yr, 1e-3)).amax();
            let t_primal = best_of_three(|| primal(&x, &yr, 1e-3));
            println!("  {p:>5} {t_primal:9.1} {t_dual:9.1} {t_svd:9.1}   {diff:.1e}");
        } else {
            println!("  {p:>5} {:>9} {t_dual:9.1} {t_svd:9.1}", "-");
        }
    }
    Ok(())
}
