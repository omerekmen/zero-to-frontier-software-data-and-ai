//! Exercise 6 of chapter 2.3: copy a transposed view in square tiles.
use std::hint::black_box;
use std::time::Instant;

use strided::View;

/// Copy `v` into a row-major buffer, one `b` x `b` tile at a time, so that
/// both the rows read and the rows written stay in cache within a tile.
fn to_contiguous_blocked(v: &View, b: usize) -> Vec<f64> {
    let (rows, cols) = v.shape();
    let mut out = vec![0.0; rows * cols];
    for i0 in (0..rows).step_by(b) {
        for j0 in (0..cols).step_by(b) {
            for i in i0..(i0 + b).min(rows) {
                for j in j0..(j0 + b).min(cols) {
                    out[i * cols + j] = v.get(i, j);
                }
            }
        }
    }
    out
}

fn main() {
    let n = 4000;
    let data: Vec<f64> = (0..n * n).map(|k| k as f64).collect();
    let t = View::row_major(&data, n, n).t();
    assert_eq!(to_contiguous_blocked(&t, 64), t.to_contiguous());
    for b in [0, 16, 64, 256] {
        let mut best = f64::INFINITY;
        for _ in 0..5 {
            let start = Instant::now();
            let out = if b == 0 {
                t.to_contiguous()
            } else {
                to_contiguous_blocked(&t, b)
            };
            black_box(out);
            best = best.min(start.elapsed().as_secs_f64() * 1e3);
        }
        let label = if b == 0 {
            "naive".to_string()
        } else {
            format!("tiles of {b}")
        };
        println!("{label:>12}: {best:6.1} ms");
    }
}
