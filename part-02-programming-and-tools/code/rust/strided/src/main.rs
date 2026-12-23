use std::hint::black_box;
use std::time::Instant;

use strided::{View, sum_col_order, sum_row_order, sum_squares, sum_squares_lanes};

fn best_ms(mut work: impl FnMut() -> f64, repeats: usize) -> (f64, f64) {
    let mut best = f64::INFINITY;
    let mut result = 0.0;
    for _ in 0..repeats {
        let start = Instant::now();
        result = black_box(work());
        best = best.min(start.elapsed().as_secs_f64() * 1e3);
    }
    (best, result)
}

fn main() {
    let n = 4000;
    let data: Vec<f64> = (0..n * n)
        .map(|k| ((k * 7919) % 1000) as f64 / 1000.0)
        .collect();
    let v = View::row_major(&data, n, n);
    println!(
        "{n} x {n} f64 matrix, {} MB, strides {:?} (elements)",
        n * n * 8 / 1_000_000,
        v.strides()
    );

    let (t_row, s_row) = best_ms(|| sum_row_order(&v), 5);
    let (t_col, s_col) = best_ms(|| sum_col_order(&v), 5);
    println!("sum, row order:    {t_row:7.1} ms  (total {s_row:.1})");
    println!(
        "sum, column order: {t_col:7.1} ms  (total {s_col:.1}), {:.1}x slower",
        t_col / t_row
    );

    let (t_copy, _) = best_ms(|| v.t().to_contiguous()[0], 5);
    println!("contiguous copy of the transpose: {t_copy:.1} ms");

    let xs: Vec<f64> = data[..10_000_000].to_vec();
    let (t_sq, s_sq) = best_ms(|| sum_squares(&xs), 5);
    let (t_lanes, s_lanes) = best_ms(|| sum_squares_lanes(&xs), 5);
    println!(
        "sum of squares, one total:     {t_sq:.2} ms = {:.2} ns per element (total {s_sq:.1})",
        t_sq * 1e6 / 1e7
    );
    println!(
        "sum of squares, eight totals:  {t_lanes:.2} ms = {:.2} ns per element (total {s_lanes:.1})",
        t_lanes * 1e6 / 1e7
    );
}
