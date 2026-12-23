//! Chapter 2.8, layer 8: matrix multiplication, from three loops to a tuned library.
//! Run with MATMUL_NUM_THREADS=1 (or 2) to fix the threads that ndarray and nalgebra use.
//! Pass `libs` to time only the two libraries.

use ch2_8::matmul::{ijk, ikj, tiled};
use ch2_8::rng::SplitMix64;
use nalgebra::DMatrix;
use ndarray::Array2;
use std::fs::OpenOptions;
use std::io::Write;
use std::time::Instant;

/// GFLOP/s of the best of 3 timings; each timing runs `f` until 0.2 s or 50 calls pass.
fn gflops(n: usize, mut f: impl FnMut()) -> f64 {
    let flops = 2.0 * (n as f64).powi(3);
    let mut best = f64::INFINITY;
    for _ in 0..3 {
        let t = Instant::now();
        let mut calls = 0;
        while calls == 0 || (t.elapsed().as_secs_f64() < 0.2 && calls < 50) {
            f();
            calls += 1;
        }
        best = best.min(t.elapsed().as_secs_f64() / calls as f64);
    }
    flops / best / 1e9
}

fn main() -> std::io::Result<()> {
    let libs_only = std::env::args().any(|a| a == "libs");
    let threads = std::env::var("MATMUL_NUM_THREADS").unwrap_or_else(|_| "default".into());
    let mut csv = OpenOptions::new()
        .create(true)
        .append(true)
        .open("ch2_8_matmul.csv")?;
    let mut rng = SplitMix64::new(5);
    println!("GFLOP/s, f64, MATMUL_NUM_THREADS={threads}");
    println!(
        "{:>5} {:>7} {:>7} {:>9} {:>9} {:>9}",
        "n", "ijk", "ikj", "tiled 64", "ndarray", "nalgebra"
    );
    for n in [64, 128, 256, 512, 1024] {
        let (a, b) = (rng.vec_f64(n * n), rng.vec_f64(n * n));
        let mut c = vec![0.0; n * n];
        let mut row = Vec::new();
        if !libs_only {
            row.push(("ijk", gflops(n, || ijk(&a, &b, &mut c, n))));
            row.push(("ikj", gflops(n, || ikj(&a, &b, &mut c, n))));
            row.push(("tiled 64", gflops(n, || tiled(&a, &b, &mut c, n, 64))));
        }
        let (aa, bb) = (
            Array2::from_shape_vec((n, n), a.clone()).expect("n*n values"),
            Array2::from_shape_vec((n, n), b.clone()).expect("n*n values"),
        );
        let mut cc = Array2::<f64>::zeros((n, n));
        row.push(("ndarray", gflops(n, || cc = aa.dot(&bb))));
        // nalgebra is column-major: filling it from row-major data stores the same matrix.
        let (na, nb) = (
            DMatrix::from_row_slice(n, n, &a),
            DMatrix::from_row_slice(n, n, &b),
        );
        let mut nc = DMatrix::<f64>::zeros(n, n);
        row.push(("nalgebra", gflops(n, || na.mul_to(&nb, &mut nc))));

        if !libs_only {
            let gap = c
                .iter()
                .zip(cc.iter())
                .fold(0.0f64, |m, (x, y)| m.max((x - y).abs()));
            assert!(gap < 1e-9, "tiled and ndarray disagree by {gap}");
        }
        let cells: Vec<String> = row.iter().map(|(_, g)| format!("{g:>9.2}")).collect();
        let pad = if libs_only {
            " ".repeat(27)
        } else {
            String::new()
        };
        println!("{n:>5} {pad}{}", cells.join(""));
        for (name, g) in &row {
            let label = if libs_only {
                format!("{name} ({threads} threads)")
            } else {
                name.to_string()
            };
            writeln!(csv, "{label},{n},{g:.3}")?;
        }
    }
    Ok(())
}
