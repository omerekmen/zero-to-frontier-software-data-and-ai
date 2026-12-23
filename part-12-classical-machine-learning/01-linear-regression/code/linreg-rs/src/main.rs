use linreg_rs::{Accumulator, LinearModel, r2_score};
use std::time::Instant;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // The worked example: hours studied -> test score.
    let x = vec![vec![1.0], vec![2.0], vec![3.0], vec![4.0], vec![5.0]];
    let y = vec![2.0, 4.0, 5.0, 4.0, 5.0];
    let model = LinearModel::fit(&x, &y)?;
    println!(
        "intercept = {:.4}, slope = {:.4}, R2 = {:.4}",
        model.weights[0],
        model.weights[1],
        r2_score(&y, &model.predict(&x))
    );

    // One pass over 1,000,000 rows x 10 features, stored contiguously (row-major).
    let (n, d) = (1_000_000, 10);
    let mut state: u64 = 42;
    let mut uniform = move || {
        // xorshift64: a tiny pseudo-random generator, good enough for a demo
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        (state >> 11) as f64 / (1u64 << 53) as f64 - 0.5
    };
    let true_w: Vec<f64> = (0..=d).map(|j| j as f64).collect(); // 0, 1, ..., 10
    let data: Vec<f64> = (0..n * d).map(|_| uniform()).collect();
    let targets: Vec<f64> = data
        .chunks_exact(d)
        .map(|row| {
            true_w[0]
                + row
                    .iter()
                    .zip(&true_w[1..])
                    .map(|(a, b)| a * b)
                    .sum::<f64>()
                + 0.1 * uniform()
        })
        .collect();

    let start = Instant::now();
    let mut acc = Accumulator::new(d);
    for (row, &t) in data.chunks_exact(d).zip(&targets) {
        acc.add(row, t)?;
    }
    let big = acc.solve()?;
    println!(
        "1,000,000 x 10 fitted in {:.1} ms",
        start.elapsed().as_secs_f64() * 1e3
    );
    let max_err = big
        .weights
        .iter()
        .zip(&true_w)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max);
    println!("max |w - w_true| = {max_err:.4}");
    Ok(())
}
