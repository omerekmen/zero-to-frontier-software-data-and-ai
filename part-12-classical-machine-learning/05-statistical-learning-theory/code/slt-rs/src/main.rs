use slt_rs::{
    SplitMix64, finite_class_agnostic, finite_class_realizable, interval_sup, linear_sup, massart,
    rademacher, rademacher_exact, threshold_sup, vc_gap,
};
use std::time::Instant;

fn main() {
    // 1. The worked example: thresholds on three points, and the sample-size bounds.
    let thresholds = vec![
        vec![-1, -1, -1],
        vec![-1, -1, 1],
        vec![-1, 1, 1],
        vec![1, 1, 1],
    ];
    println!("worked example");
    println!(
        "  Rademacher complexity of thresholds on 3 points: {:.4} (Massart's bound {:.4})",
        rademacher_exact(&thresholds),
        massart(4.0, 3.0)
    );
    println!(
        "  |H| = 101, epsilon = delta = 0.05: realizable m = {}, agnostic m = {}",
        finite_class_realizable(101.0, 0.05, 0.05),
        finite_class_agnostic(101.0, 0.05, 0.05)
    );
    println!(
        "  VC gap, d = 1, m = 1661: {:.4}",
        vc_gap(1.0, 1661.0, 0.05)
    );

    // 2. How large the VC bound is: the gap guaranteed with probability 0.95.
    println!("\nVC bound on the gap, delta = 0.05");
    println!("         m     d = 3    d = 10   d = 100");
    for m in [1_000.0, 10_000.0, 100_000.0, 1_000_000.0] {
        println!(
            "  {:>8}  {:8.4}  {:8.4}  {:8.4}",
            m as u64,
            vc_gap(3.0, m, 0.05),
            vc_gap(10.0, m, 0.05),
            vc_gap(100.0, m, 0.05)
        );
    }

    // 3. Monte Carlo estimates, 2,000 sign vectors each.
    println!("\nempirical Rademacher complexity, 2,000 sign vectors (estimate +/- standard error)");
    println!("      n  thresholds           intervals            linear, unit norm in R^10");
    let mut rng = SplitMix64::new(2026);
    for n in [10usize, 100, 1_000, 10_000] {
        let mut points = vec![0.0; n * 10];
        for x in points.as_chunks_mut::<10>().0 {
            for v in x.iter_mut() {
                *v = rng.next_gaussian();
            }
            let norm = x.iter().map(|v| v * v).sum::<f64>().sqrt();
            x.iter_mut().for_each(|v| *v /= norm);
        }
        let thr = rademacher(n, 2000, &mut rng, |s| threshold_sup(s, true) as f64);
        let itv = rademacher(n, 2000, &mut rng, |s| interval_sup(s) as f64);
        let lin = rademacher(n, 2000, &mut rng, |s| linear_sup(s, &points, 10));
        println!(
            "  {n:>5}  {:.4} +/- {:.5}   {:.4} +/- {:.5}   {:.4} +/- {:.5}",
            thr.mean, thr.std_error, itv.mean, itv.std_error, lin.mean, lin.std_error
        );
    }

    // 4. Timing: intervals on 100,000 points, 1,000 sign vectors, best of three.
    let mut best = f64::INFINITY;
    let mut estimate = 0.0;
    for _ in 0..3 {
        let mut rng = SplitMix64::new(7);
        let start = Instant::now();
        estimate = rademacher(100_000, 1000, &mut rng, |s| interval_sup(s) as f64).mean;
        best = best.min(start.elapsed().as_secs_f64() * 1000.0);
    }
    println!("\nintervals, n = 100,000, 1,000 sign vectors: estimate {estimate:.5}; {best:.1} ms");
}
