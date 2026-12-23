//! Times the two loop orders on a 512 x 512 product.
//! Run with: cargo run --release

use matrix::Matrix;
use std::time::Instant;

/// A tiny linear congruential generator, so the example needs no crates.
fn pseudo_random(rows: usize, cols: usize, seed: u64) -> Matrix {
    let mut state = seed;
    let data = (0..rows * cols)
        .map(|_| {
            state = state
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            ((state >> 11) as f64 / (1u64 << 53) as f64) - 0.5
        })
        .collect();
    Matrix::from_vec(rows, cols, data).expect("length matches shape")
}

fn best_of<F: FnMut() -> Matrix>(runs: usize, mut f: F) -> (f64, Matrix) {
    let mut best = f64::INFINITY;
    let mut out = f();
    for _ in 0..runs {
        let t = Instant::now();
        out = f();
        best = best.min(t.elapsed().as_secs_f64());
    }
    (best, out)
}

fn main() {
    let n = 512;
    let a = pseudo_random(n, n, 1);
    let b = pseudo_random(n, n, 2);
    let flops = 2.0 * (n as f64).powi(3);

    let (t_ijk, c1) = best_of(3, || a.matmul_ijk(&b).unwrap());
    let (t_ikj, c2) = best_of(3, || a.matmul(&b).unwrap());
    println!("n = {n}, one thread, best of 3 runs");
    println!(
        "i-j-k order: {:7.1} ms  ({:.2} GFLOP/s)",
        t_ijk * 1e3,
        flops / t_ijk / 1e9
    );
    println!(
        "i-k-j order: {:7.1} ms  ({:.2} GFLOP/s)",
        t_ikj * 1e3,
        flops / t_ikj / 1e9
    );
    println!("speed-up from loop order alone: {:.1}x", t_ijk / t_ikj);
    println!(
        "max |difference| between results: {:.1e}",
        c1.max_abs_diff(&c2)
    );
    println!("checksum (sum of entries): {:.6}", c2.sum());
}
