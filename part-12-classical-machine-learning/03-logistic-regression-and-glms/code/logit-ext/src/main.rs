//! The library route: linfa-logistic 0.9 (L-BFGS) on the same problems as logit-rs (IRLS).
//! linfa-logistic minimizes sum log(1 + exp(-s z)) + alpha/2 ||w||^2, s = +1 / -1, with the
//! intercept unpenalized: the same objective as logit-rs and scikit-learn's alpha.

use linfa::prelude::*;
use linfa_logistic::{LogisticRegression, MultiLogisticRegression};
use logit_rs::{Family, Glm};
use ndarray::{Array1, Array2};
use std::time::Instant;

fn read_csv(path: &str) -> Result<Vec<Vec<f64>>, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?;
    let mut rows = Vec::new();
    for line in text.lines().skip(1).filter(|l| !l.is_empty()) {
        rows.push(line.split(',').map(str::parse).collect::<Result<_, _>>()?);
    }
    Ok(rows)
}

fn standardize(x: &Array2<f64>) -> Array2<f64> {
    let mean = x.mean_axis(ndarray::Axis(0)).unwrap();
    let sd = x.std_axis(ndarray::Axis(0), 0.0);
    (x - &mean) / &sd
}

/// The penalized objective both libraries minimize, at intercept b and weights w.
fn objective(x: &Array2<f64>, y: &Array1<usize>, b: f64, w: &[f64], alpha: f64) -> f64 {
    let loss: f64 = x
        .rows()
        .into_iter()
        .zip(y)
        .map(|(r, &yi)| {
            let z = b + r.iter().zip(w).map(|(a, c)| a * c).sum::<f64>();
            let m = if yi == 1 { z } else { -z };
            if m > 0.0 {
                (-m).exp().ln_1p()
            } else {
                -m + m.exp().ln_1p()
            }
        })
        .sum();
    loss + 0.5 * alpha * w.iter().map(|v| v * v).sum::<f64>()
}

fn max_diff(a: &[f64], b: &[f64]) -> f64 {
    a.iter()
        .zip(b)
        .map(|(x, y)| (x - y).abs())
        .fold(0.0, f64::max)
}

/// Fits both ways and reports the weight gap and the objective gap.
fn compare(label: &str, x: &Array2<f64>, y: &Array1<usize>, alpha: f64, tight: bool) {
    let data = Dataset::new(x.clone(), y.clone());
    let mut params = LogisticRegression::default().alpha(alpha);
    if tight {
        params = params.gradient_tolerance(1e-10).max_iterations(10_000);
    }
    let t = Instant::now();
    let lin = params.fit(&data);
    let t_lin = t.elapsed().as_secs_f64();
    let flat: Vec<f64> = x.iter().copied().collect();
    let yf: Vec<f64> = y.iter().map(|&v| v as f64).collect();
    let ours = Glm::new(Family::Logistic)
        .alpha(alpha)
        .fit(&flat, &yf, x.ncols());
    match (lin, ours) {
        (Ok(l), Ok(o)) => {
            let w_lin: Vec<f64> = std::iter::once(l.intercept())
                .chain(l.params().iter().copied())
                .collect();
            let f_lin = objective(x, y, w_lin[0], &w_lin[1..], alpha);
            let f_ours = objective(x, y, o.weights[0], &o.weights[1..], alpha);
            println!(
                "{label}: max |linfa - IRLS| = {:.1e}, objective {:.6} vs {:.6} ({:.1} ms)",
                max_diff(&w_lin, &o.weights),
                f_lin,
                f_ours,
                t_lin * 1e3
            );
        }
        (Ok(l), Err(e)) => {
            let w_max = l.params().iter().fold(0.0f64, |m, v| m.max(v.abs()));
            println!("{label}: linfa returned weights (largest |w| {w_max:.1}); logit-rs: {e}");
        }
        (Err(e), _) => println!("{label}: linfa error: {e}"),
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // Breast cancer: 30 features and the target (1 = malignant).
    let rows = read_csv("../python/breast_cancer.csv")?;
    let raw = Array2::from_shape_fn((rows.len(), 30), |(i, j)| rows[i][j]);
    let y: Array1<usize> = rows.iter().map(|r| r[30] as usize).collect();
    let z = standardize(&raw);
    let three = z.select(ndarray::Axis(1), &[0, 1, 7]); // mean radius, texture, concave points

    println!("breast cancer, 569 tumours");
    compare(
        "  3 features, alpha 0, linfa defaults ",
        &three,
        &y,
        0.0,
        false,
    );
    compare(
        "  3 features, alpha 0, tight settings ",
        &three,
        &y,
        0.0,
        true,
    );
    compare("  30 standardized, alpha 1, defaults  ", &z, &y, 1.0, false);
    compare(
        "  30 raw features, alpha 1, defaults  ",
        &raw,
        &y,
        1.0,
        false,
    );
    compare(
        "  30 raw features, alpha 1, tight     ",
        &raw,
        &y,
        1.0,
        true,
    );
    compare("  30 standardized, alpha 0, defaults  ", &z, &y, 0.0, false);

    // Ten classes: the digits, against scikit-learn's probabilities.
    let train = read_csv("../python/digits_train.csv")?;
    let test = read_csv("../python/digits_test.csv")?;
    let to_xy = |rows: &[Vec<f64>]| {
        let x = Array2::from_shape_fn((rows.len(), 64), |(i, j)| rows[i][j]);
        let y: Array1<usize> = rows.iter().map(|r| r[64] as usize).collect();
        (x, y)
    };
    let (x_tr, y_tr) = to_xy(&train);
    let (x_te, y_te) = to_xy(&test);
    let reference: Vec<f64> = std::fs::read_to_string("../python/reference.csv")?
        .lines()
        .filter(|l| l.starts_with("digits_proba,"))
        .map(|l| l.rsplit(',').next().unwrap().parse())
        .collect::<Result<_, _>>()?;
    for (label, tight) in [("defaults", false), ("tight", true)] {
        let mut params = MultiLogisticRegression::default().alpha(1.0);
        if tight {
            params = params.gradient_tolerance(1e-10).max_iterations(10_000);
        }
        let t = Instant::now();
        let model = params.fit(&Dataset::new(x_tr.clone(), y_tr.clone()))?;
        let secs = t.elapsed().as_secs_f64();
        let probs = model.predict_probabilities(&x_te);
        let diff = max_diff(probs.as_slice().unwrap(), &reference);
        let acc = probs
            .rows()
            .into_iter()
            .zip(&y_te)
            .filter(|(r, y)| {
                let best = r
                    .iter()
                    .enumerate()
                    .fold((0, f64::MIN), |b, (k, &v)| if v > b.1 { (k, v) } else { b });
                best.0 == **y
            })
            .count() as f64
            / y_te.len() as f64;
        println!(
            "\ndigits, 10 classes, alpha 1, {label}: max |linfa - scikit-learn| probability {diff:.1e}, \
             test accuracy {acc:.4} ({:.0} ms)",
            secs * 1e3
        );
    }

    // Scale: the same 1,000,000 x 10 problem as logit-rs.
    let (n, p) = (1_000_000, 10);
    let mut state: u64 = 42;
    let mut uniform = move || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        (state >> 11) as f64 / (1u64 << 53) as f64
    };
    let w_true = [0.5, -1.0, 0.75, 0.0, 0.0, 0.25, 0.0, -0.5, 0.0, 0.1];
    let flat: Vec<f64> = (0..n * p).map(|_| 3.4 * (uniform() - 0.5)).collect();
    let yv: Vec<f64> = flat
        .chunks_exact(p)
        .map(|r| {
            let eta = -1.0 + r.iter().zip(&w_true).map(|(a, b)| a * b).sum::<f64>();
            f64::from(uniform() < Family::Logistic.mean(eta))
        })
        .collect();
    let t = Instant::now();
    let ours = Glm::new(Family::Logistic).fit(&flat, &yv, p)?;
    let t_ours = t.elapsed().as_secs_f64();
    let x = Array2::from_shape_vec((n, p), flat)?;
    let y: Array1<usize> = yv.iter().map(|&v| v as usize).collect();
    let data = Dataset::new(x, y);
    let t = Instant::now();
    let lin = LogisticRegression::default().alpha(0.0).fit(&data)?;
    let t_lin = t.elapsed().as_secs_f64();
    let w_lin: Vec<f64> = std::iter::once(lin.intercept())
        .chain(lin.params().iter().copied())
        .collect();
    println!("\n1,000,000 x 10, no penalty:");
    println!(
        "  logit-rs IRLS: {:.1} ms ({} passes)",
        t_ours * 1e3,
        ours.passes
    );
    println!(
        "  linfa-logistic L-BFGS, defaults: {:.1} ms; max |linfa - IRLS| = {:.1e}",
        t_lin * 1e3,
        max_diff(&w_lin, &ours.weights)
    );
    Ok(())
}
