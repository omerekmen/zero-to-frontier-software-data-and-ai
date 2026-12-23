//! The library route: linfa-elasticnet 0.9 on the same problems as the regularize-rs crate.
//! linfa-elasticnet uses the same objective scaling, with naive coordinate descent over the rows.

use linfa::prelude::*;
use linfa_elasticnet::ElasticNet;
use ndarray::{Array1, Array2};
use regularize_rs::{GramBuilder, Scaling, Solver, elastic_net, ridge};
use std::time::Instant;

type Data = (Array2<f64>, Array1<f64>);

fn read_csv(path: &str) -> Result<Data, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?;
    let rows: Vec<Vec<f64>> = text
        .lines()
        .skip(1)
        .filter(|l| !l.is_empty())
        .map(|l| l.split(',').map(str::parse).collect())
        .collect::<Result<_, _>>()?;
    let p = rows[0].len() - 1;
    let x = Array2::from_shape_fn((rows.len(), p), |(i, j)| rows[i][j]);
    let y = rows.iter().map(|r| r[p]).collect();
    Ok((x, y))
}

fn mse(x: &Array2<f64>, y: &Array1<f64>, w: &Array1<f64>, b: f64) -> f64 {
    let r = y - &(x.dot(w) + b);
    r.dot(&r) / y.len() as f64
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // 1. Diabetes, standardized: linfa against the Gram-based crate at lambda = 1.
    let (x_raw, y) = read_csv("../python/diabetes.csv")?;
    let (n, p) = x_raw.dim();
    let mut b = GramBuilder::new(p);
    for (row, &t) in x_raw.rows().into_iter().zip(&y) {
        b.add(&row.to_vec(), t)?;
    }
    let g = b.finish(Scaling::Standardize)?;
    let xs = Array2::from_shape_fn((n, p), |(i, j)| (x_raw[[i, j]] - g.mean[j]) / g.scale[j]);
    let yc = y.mapv(|v| v - g.y_mean);
    let data = Dataset::new(xs.clone(), yc.clone());
    for (name, alpha) in [("ridge", 0.0), ("elastic net", 0.5), ("lasso", 1.0)] {
        let model = ElasticNet::params()
            .penalty(1.0)
            .l1_ratio(alpha)
            .with_intercept(false)
            .tolerance(1e-12)
            .max_iterations(100_000)
            .fit(&data)?;
        let ours = if alpha == 0.0 {
            ridge(&g, 1.0)?
        } else {
            let mut w = vec![0.0; p];
            let tight = Solver {
                tol: 1e-13,
                ..Solver::default()
            };
            elastic_net(&g, 1.0, alpha, &mut w, tight)?;
            w
        };
        let diff = model
            .hyperplane()
            .iter()
            .zip(&ours)
            .map(|(a, b)| (a - b).abs())
            .fold(0.0, f64::max);
        println!(
            "{name:11} lambda = 1: max |linfa - regularize-rs| = {diff:.1e} ({} sweeps)",
            model.n_steps()
        );
    }

    let r = ElasticNet::ridge()
        .penalty(1.0)
        .with_intercept(false)
        .fit(&data)?;
    println!(
        "ridge with default settings: {} sweeps (max_iterations defaults to 1,000), duality gap {:.1e}",
        r.n_steps(),
        r.duality_gap()
    );

    // 2. An intercept with uncentered features: linfa centers y but uses X as given.
    let xc = Array2::from_shape_fn((n, p), |(i, j)| x_raw[[i, j]] - g.mean[j]);
    for (label, x) in [("uncentered", &x_raw), ("centered", &xc)] {
        let m = ElasticNet::params()
            .penalty(1e-6)
            .l1_ratio(1.0)
            .tolerance(1e-12)
            .max_iterations(1_000_000)
            .fit(&Dataset::new(x.clone(), y.clone()))?;
        println!(
            "with_intercept(true), {label:10} features, lambda = 1e-6: training MSE {:.1}",
            mse(x, &y, m.hyperplane(), m.intercept())
        );
    }

    // 3. Scale: the crate's 1,000,000 x 10 problem, one lasso fit at the path's 61st lambda.
    let (rows, d) = (1_000_000, 10);
    let mut state: u64 = 42;
    let mut uniform = move || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        (state >> 11) as f64 / (1u64 << 53) as f64 - 0.5
    };
    let true_w = [3.0, -2.0, 0.0, 0.0, 1.5, 0.0, 0.0, 0.0, 0.5, 0.0];
    let flat: Vec<f64> = (0..rows * d).map(|_| uniform()).collect();
    let targets: Vec<f64> = flat
        .chunks_exact(d)
        .map(|row| 1.0 + row.iter().zip(&true_w).map(|(a, b)| a * b).sum::<f64>() + uniform())
        .collect();

    let t = Instant::now();
    let mut b = GramBuilder::new(d);
    for (row, &yv) in flat.chunks_exact(d).zip(&targets) {
        b.add(row, yv)?;
    }
    let g = b.finish(Scaling::Standardize)?;
    let lam = g.lambda_max(1.0)? * 1e-3f64.powf(60.0 / 99.0);
    let mut w = vec![0.0; d];
    let sweeps = elastic_net(&g, lam, 1.0, &mut w, Solver::default())?;
    let t_ours = t.elapsed().as_secs_f64();

    let xs = Array2::from_shape_fn((rows, d), |(i, j)| {
        (flat[i * d + j] - g.mean[j]) / g.scale[j]
    });
    let yc: Array1<f64> = targets.iter().map(|v| v - g.y_mean).collect();
    let data = Dataset::new(xs, yc);
    let t = Instant::now();
    let model = ElasticNet::params()
        .penalty(lam)
        .l1_ratio(1.0)
        .with_intercept(false)
        .fit(&data)?;
    let t_linfa = t.elapsed().as_secs_f64();
    let diff = model
        .hyperplane()
        .iter()
        .zip(&w)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max);
    println!("\n1,000,000 x 10, lasso at lambda = {lam:.4}:");
    println!(
        "  regularize-rs, Gram pass + fit: {:.1} ms ({sweeps} sweeps)",
        t_ours * 1e3
    );
    println!(
        "  linfa-elasticnet, default tolerance: {:.1} ms ({} sweeps over the rows)",
        t_linfa * 1e3,
        model.n_steps()
    );
    println!("  max |linfa - regularize-rs| = {diff:.1e}");
    Ok(())
}
