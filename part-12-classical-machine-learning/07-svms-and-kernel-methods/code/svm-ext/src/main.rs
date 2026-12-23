//! linfa-svm 0.9.0 checked against scikit-learn and against svm-rs, and timed on the
//! synthetic data of timings.py.

use linfa::prelude::*;
use linfa_svm::Svm;
use ndarray::{Array1, Array2};
use std::error::Error;
use std::time::Instant;
use svm_rs::{Data, Kernel, decision, smo};

type Table = (Array2<f64>, Array1<f64>);

/// Comma-separated rows; the last column is the label (+1 or -1).
fn load(path: &str) -> Result<Table, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    let rows: Vec<Vec<f64>> = text
        .lines()
        .filter(|l| !l.is_empty())
        .map(|l| l.split(',').map(str::parse).collect())
        .collect::<Result<_, _>>()?;
    let dim = rows[0].len() - 1;
    let x = Array2::from_shape_fn((rows.len(), dim), |(i, j)| rows[i][j]);
    let y = rows.iter().map(|r| r[dim]).collect();
    Ok((x, y))
}

fn load_column(path: &str) -> Result<Vec<f64>, Box<dyn Error>> {
    let text = std::fs::read_to_string(path)?;
    Ok(text
        .lines()
        .filter(|l| !l.is_empty())
        .flat_map(|l| l.split(','))
        .map(str::parse)
        .collect::<Result<_, _>>()?)
}

fn fit(
    x: &Array2<f64>,
    y: &Array1<f64>,
    gamma: f64,
    eps: f64,
    shrinking: bool,
) -> Result<Svm<f64, bool>, Box<dyn Error>> {
    let targets: Array1<bool> = y.mapv(|v| v > 0.0);
    let data = Dataset::new(x.clone(), targets);
    Ok(Svm::<f64, bool>::params()
        .pos_neg_weights(1.0, 1.0)
        .gaussian_kernel(1.0 / gamma) // linfa: exp(-|x - z|^2 / eps), so eps = 1 / gamma
        .eps(eps)
        .shrinking(shrinking)
        .fit(&data)?)
}

fn against_sklearn() -> Result<(), Box<dyn Error>> {
    println!("linfa-svm 0.9.0 against scikit-learn and svm-rs (breast cancer, RBF, C = 1)");
    let (x_tr, y_tr) = load("../python/bc_train.csv")?;
    let (x_te, y_te) = load("../python/bc_test.csv")?;
    let params = load_column("../python/bc_svc_params.csv")?;
    let gamma = params[1];
    let f_sk = load_column("../python/bc_svc_decision.csv")?;
    let alpha_sk = load_column("../python/bc_svc_alpha.csv")?;
    let d = Data::new(x_tr.iter().copied().collect(), x_tr.ncols());
    let ours = smo(
        &d,
        y_tr.as_slice().expect("contiguous"),
        Kernel::Rbf { gamma },
        1.0,
        1e-3,
        200 << 20,
    );
    for (label, eps) in [("tolerance 1e-3", 1e-3), ("default tolerance 1e-7", 1e-7)] {
        let m = fit(&x_tr, &y_tr, gamma, eps, false)?;
        let (mut agree_sk, mut agree_ours, mut max_f) = (0, 0, 0.0f64);
        for ((q, fs), i) in x_te.rows().into_iter().zip(&f_sk).zip(0..) {
            let f = m.weighted_sum(&q) - m.rho;
            let fo = decision(
                &ours,
                &d,
                y_tr.as_slice().expect("contiguous"),
                Kernel::Rbf { gamma },
                x_te.row(i).as_slice().expect("contiguous"),
            );
            agree_sk += usize::from(f.signum() == fs.signum());
            agree_ours += usize::from(f.signum() == fo.signum());
            max_f = max_f.max((f - fs).abs());
        }
        let max_alpha = m
            .alpha
            .iter()
            .zip(&alpha_sk)
            .map(|(a, s)| (a.abs() - s).abs())
            .fold(0.0, f64::max);
        let acc = x_te
            .rows()
            .into_iter()
            .zip(&y_te)
            .filter(|(q, yt)| (m.weighted_sum(q) - m.rho).signum() == **yt)
            .count() as f64
            / y_te.len() as f64;
        println!("  {label}: {m}");
        println!(
            "    support vectors {}; b = {:.6}; max |alpha diff| from sklearn {max_alpha:.1e}",
            m.nsupport(),
            -m.rho
        );
        println!(
            "    test: agrees with sklearn on {agree_sk}/{n}, with svm-rs on {agree_ours}/{n}; max |f diff| from sklearn {max_f:.1e}; accuracy {acc:.4}",
            n = y_te.len()
        );
    }
    Ok(())
}

fn timings() -> Result<(), Box<dyn Error>> {
    let (x_all, y_all) = load("../python/syn_train.csv")?;
    let (x_te, y_te) = load("../python/syn_test.csv")?;
    println!(
        "\nlinfa-svm, RBF, gamma = 0.05, C = 1, tolerance 1e-3, no shrinking, dense kernel matrix; seconds, best of 3"
    );
    println!("       n   kernel matrix MB        fit     SVs   predict    acc");
    for n in [1000usize, 2000, 4000, 8000, 16000] {
        let x = x_all.slice(ndarray::s![..n, ..]).to_owned();
        let y = y_all.slice(ndarray::s![..n]).to_owned();
        let mut best = f64::INFINITY;
        let mut model = None;
        for _ in 0..3 {
            let t0 = Instant::now();
            model = Some(fit(&x, &y, 0.05, 1e-3, false)?);
            best = best.min(t0.elapsed().as_secs_f64());
        }
        let m = model.expect("fitted three times");
        let mut t_pred = f64::INFINITY;
        let mut acc = 0.0;
        for _ in 0..3 {
            let t0 = Instant::now();
            let right = x_te
                .rows()
                .into_iter()
                .zip(&y_te)
                .filter(|(q, yt)| (m.weighted_sum(q) - m.rho).signum() == **yt)
                .count();
            t_pred = t_pred.min(t0.elapsed().as_secs_f64());
            acc = right as f64 / y_te.len() as f64;
        }
        let mb = (n * n * 8) as f64 / 1e6;
        println!(
            "  {n:6}  {mb:17.0}  {best:9.3}  {:6}  {t_pred:8.3}  {acc:.4}",
            m.nsupport()
        );
    }
    Ok(())
}

/// linfa-svm's shrinking loop iterates over `0..nactive` computed once, while it lowers
/// `nactive` inside the loop; libsvm re-checks `i < active_size` on every pass. The count
/// can then fall below zero, which wraps around in a release build.
fn shrinking() -> Result<(), Box<dyn Error>> {
    let (x_all, y_all) = load("../python/syn_train.csv")?;
    println!("\nlinfa-svm with shrinking(true), synthetic data, RBF, gamma = 0.05, C = 1");
    let default_hook = std::panic::take_hook();
    std::panic::set_hook(Box::new(|_| {}));
    for n in [300usize, 1000, 4000] {
        let x = x_all.slice(ndarray::s![..n, ..]).to_owned();
        let y = y_all.slice(ndarray::s![..n]).to_owned();
        let outcome =
            std::panic::catch_unwind(|| fit(&x, &y, 0.05, 1e-3, true).map(|m| m.nsupport()));
        match outcome {
            Ok(Ok(sv)) => println!("  n = {n:5}: fitted, {sv} support vectors"),
            Ok(Err(e)) => println!("  n = {n:5}: error {e}"),
            Err(p) => {
                let msg = p
                    .downcast_ref::<String>()
                    .cloned()
                    .unwrap_or_else(|| "unknown panic".to_string());
                println!("  n = {n:5}: panicked: {msg}");
            }
        }
    }
    std::panic::set_hook(default_hook);
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    against_sklearn()?;
    shrinking()?;
    timings()?;
    Ok(())
}
