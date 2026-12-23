use std::time::Instant;

use numerics::{
    bf16_to_f32, f32_to_bf16, kahan_sum, naive_sum, neumaier_sum, pairwise_sum, reference_sum,
};
use prob::Rng;

/// A summation method.
type SumFn = fn(&[f32]) -> f32;

fn main() {
    let n = 10_000_000;
    let mut rng = Rng::seed(12);
    let xs: Vec<f32> = (0..n).map(|_| rng.uniform() as f32).collect();
    let exact = reference_sum(&xs);
    println!("1. Sum of {n} uniform f32 values in [0, 1) (reference computed in f64)");
    println!("   method        relative error   time       throughput");
    let methods: [(&str, SumFn); 4] = [
        ("naive", naive_sum),
        ("pairwise", pairwise_sum),
        ("Kahan", kahan_sum),
        ("Neumaier", neumaier_sum),
    ];
    for (name, f) in methods {
        let t0 = Instant::now();
        let s = f(&xs);
        let secs = t0.elapsed().as_secs_f64();
        println!(
            "   {name:<12} {:15.2e}   {:6.1} ms   {:6.0} M values/s",
            (s as f64 - exact).abs() / exact,
            secs * 1e3,
            n as f64 / secs / 1e6
        );
    }

    let m = 1_000_000;
    let (mut max_rel, mut mean_rel) = (0.0f64, 0.0f64);
    for _ in 0..m {
        let x = rng.normal() as f32;
        let r = ((bf16_to_f32(f32_to_bf16(x)) - x) / x).abs() as f64;
        max_rel = max_rel.max(r);
        mean_rel += r / m as f64;
    }
    println!("\n2. Rounding {m} standard normal f32 values to bfloat16");
    println!(
        "   largest relative error {max_rel:.3e} (bound 2^-8 = {:.3e}), mean {mean_rel:.3e}",
        2f64.powi(-8)
    );
}
