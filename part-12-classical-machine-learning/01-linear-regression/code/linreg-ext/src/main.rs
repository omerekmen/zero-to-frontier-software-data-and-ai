use linfa::prelude::*;
use linfa_linear::LinearRegression;
use linreg_rs::Accumulator;
use ndarray::{Array2, array};
use rayon::prelude::*;
use std::time::Instant;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // 1) The library route: linfa-linear on the worked example.
    let x: Array2<f64> = array![[1.0], [2.0], [3.0], [4.0], [5.0]];
    let y = array![2.0, 4.0, 5.0, 4.0, 5.0];
    let model = LinearRegression::new().fit(&Dataset::new(x, y))?;
    println!(
        "linfa: intercept = {:.4}, slope = {:.4}",
        model.intercept(),
        model.params()[0]
    );

    // 2) Parallel one-pass fit: every thread accumulates its own chunk, then the
    //    partial X^T X and X^T y are merged. Same synthetic data as before.
    let (n, d, chunk) = (1_000_000, 10, 10_000);
    let mut state: u64 = 42;
    let mut uniform = move || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        (state >> 11) as f64 / (1u64 << 53) as f64 - 0.5
    };
    let true_w: Vec<f64> = (0..=d).map(|j| j as f64).collect();
    let data: Vec<f64> = (0..n * d).map(|_| uniform()).collect();
    let targets: Vec<f64> = data
        .chunks_exact(d)
        .map(|r| {
            true_w[0]
                + r.iter().zip(&true_w[1..]).map(|(a, b)| a * b).sum::<f64>()
                + 0.1 * uniform()
        })
        .collect();

    let start = Instant::now();
    let acc = data
        .par_chunks(chunk * d)
        .zip(targets.par_chunks(chunk))
        .map(|(rows, ts)| {
            let mut local = Accumulator::new(d);
            for (row, &t) in rows.chunks_exact(d).zip(ts) {
                local.add(row, t).expect("every row has d features");
            }
            local
        })
        .reduce(
            || Accumulator::new(d),
            |mut a, b| {
                a.merge(&b).expect("same number of features");
                a
            },
        );
    let fitted = acc.solve()?;
    println!(
        "parallel ({} threads): 1,000,000 x 10 fitted in {:.1} ms",
        rayon::current_num_threads(),
        start.elapsed().as_secs_f64() * 1e3
    );
    let max_err = fitted
        .weights
        .iter()
        .zip(&true_w)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max);
    println!("max |w - w_true| = {max_err:.4}");
    Ok(())
}
