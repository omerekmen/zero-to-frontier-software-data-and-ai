//! Top eigenpairs of the digits covariance matrix (exported by ch1_3_linear_algebra.py),
//! then of a 1000 x 1000 Gram matrix whose top eigenvalues are close together.
//! Run with: cargo run --release -- ../../python/digits_cov.csv

use matrix::Matrix;
use spectral::top_k;
use std::time::Instant;

fn read_csv(path: &str) -> Result<Matrix, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?;
    let mut data = Vec::new();
    let mut rows = 0;
    for line in text.lines().filter(|l| !l.trim().is_empty()) {
        for field in line.split(',') {
            data.push(field.trim().parse::<f64>()?);
        }
        rows += 1;
    }
    let cols = data.len() / rows;
    Ok(Matrix::from_vec(rows, cols, data)?)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let path = std::env::args()
        .nth(1)
        .unwrap_or_else(|| "../../python/digits_cov.csv".into());
    let cov = read_csv(&path)?;
    let t = Instant::now();
    let pairs = top_k(&cov, 3, 1e-10, 100_000)?;
    let elapsed = t.elapsed();
    println!(
        "digits covariance {:?}: top 3 eigenvalues in {:.1} ms",
        cov.shape(),
        elapsed.as_secs_f64() * 1e3
    );
    for (i, p) in pairs.iter().enumerate() {
        println!(
            "  lambda_{} = {:.6}  ({} iterations)",
            i + 1,
            p.value,
            p.iterations
        );
    }

    // A 1000 x 1000 Gram matrix G G^T with G of shape 1000 x 100 (so its rank is 100).
    let (n, r) = (1000, 100);
    let mut state: u64 = 42;
    let g_data: Vec<f64> = (0..n * r)
        .map(|_| {
            state = state
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            ((state >> 11) as f64 / (1u64 << 53) as f64) - 0.5
        })
        .collect();
    let g = Matrix::from_vec(n, r, g_data)?;
    let t = Instant::now();
    let gram = g.matmul(&g.transpose())?;
    println!(
        "built a {}x{} Gram matrix in {:.0} ms",
        n,
        n,
        t.elapsed().as_secs_f64() * 1e3
    );
    let t = Instant::now();
    let pairs = top_k(&gram, 3, 1e-8, 100_000)?;
    println!(
        "top 3 eigenvalues of the Gram matrix in {:.0} ms:",
        t.elapsed().as_secs_f64() * 1e3
    );
    for (i, p) in pairs.iter().enumerate() {
        println!(
            "  lambda_{} = {:.4}  ({} iterations)",
            i + 1,
            p.value,
            p.iterations
        );
    }
    println!(
        "gap ratios: lambda2/lambda1 = {:.4}, lambda3/lambda2 = {:.4}",
        pairs[1].value / pairs[0].value,
        pairs[2].value / pairs[1].value
    );
    Ok(())
}
