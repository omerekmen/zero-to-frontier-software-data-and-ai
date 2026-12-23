//! Chapter 2.7: debug against release builds, and what bounds checks cost.

use std::hint::black_box;
use std::time::Instant;

type Kernel = fn(&[f64]) -> f64;

#[allow(clippy::needless_range_loop)] // the index loop is the point of this example
fn by_index(xs: &[f64]) -> f64 {
    let mut s = 0.0;
    for i in 0..xs.len() {
        s += xs[i] * xs[i]; // checked: panics if i were out of range
    }
    s
}

fn by_iterator(xs: &[f64]) -> f64 {
    xs.iter().map(|x| x * x).sum()
}

#[allow(clippy::needless_range_loop)]
fn unchecked(xs: &[f64]) -> f64 {
    let mut s = 0.0;
    for i in 0..xs.len() {
        // SAFETY: i < xs.len() by the loop bound
        let x = unsafe { *xs.get_unchecked(i) };
        s += x * x;
    }
    s
}

#[allow(clippy::needless_range_loop)]
fn eight_lanes(xs: &[f64]) -> f64 {
    let mut acc = [0.0f64; 8]; // independent sums the compiler can keep in vector registers
    let (chunks, tail) = xs.as_chunks::<8>(); // [f64; 8] blocks, then the leftover elements
    for c in chunks {
        for k in 0..8 {
            acc[k] += c[k] * c[k];
        }
    }
    acc.iter().sum::<f64>() + tail.iter().map(|x| x * x).sum::<f64>()
}

fn main() {
    let profile = if cfg!(debug_assertions) {
        "debug"
    } else {
        "release"
    };
    let xs: Vec<f64> = (0..10_000_000).map(|i| (i % 1000) as f64 * 0.001).collect();
    let fns: [(&str, Kernel); 4] = [
        ("index loop", by_index),
        ("iterator", by_iterator),
        ("get_unchecked", unchecked),
        ("eight accumulators", eight_lanes),
    ];
    for (name, f) in fns {
        let mut best = f64::INFINITY;
        let mut out = 0.0;
        for _ in 0..5 {
            let t0 = Instant::now();
            out = black_box(f(black_box(&xs)));
            best = best.min(t0.elapsed().as_secs_f64() * 1000.0);
        }
        println!("{profile:<7} {name:<19} sum {out:.1}  {best:7.2} ms");
    }
}
