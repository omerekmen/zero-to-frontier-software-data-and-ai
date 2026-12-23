//! Chapter 2.8: numerical Rust. Shared code for the programs in `src/bin/`.

pub mod data;
pub mod kernels;
pub mod matmul;
pub mod rng;

use std::time::Instant;

/// Runs `f` `reps` times and returns the fastest time in milliseconds, with the last result.
pub fn best_ms<T>(reps: usize, mut f: impl FnMut() -> T) -> (f64, T) {
    let mut best = f64::INFINITY;
    let mut out = None;
    for _ in 0..reps {
        let t = Instant::now();
        let r = std::hint::black_box(f());
        best = best.min(t.elapsed().as_secs_f64() * 1e3);
        out = Some(r);
    }
    (best, out.expect("reps must be at least 1"))
}
