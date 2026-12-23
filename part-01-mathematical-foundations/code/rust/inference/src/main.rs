//! One simulated A/B test analysed four ways: z-test, bootstrap, permutation test and Bayes.
//! Run with: cargo run --release

use std::time::Instant;

use inference::{
    BetaPosterior, mean, metropolis, permutation_test, prob_greater, quantile, resample,
    two_proportion_z,
};
use prob::Rng;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut rng = Rng::seed(2026);
    let n = 5_000;
    let arm = |p: f64, rng: &mut Rng| -> Vec<f64> {
        (0..n)
            .map(|_| if rng.uniform() < p { 1.0 } else { 0.0 })
            .collect()
    };
    let a = arm(0.10, &mut rng);
    let b = arm(0.11, &mut rng);
    let (xa, xb) = (a.iter().sum::<f64>() as u64, b.iter().sum::<f64>() as u64);
    println!(
        "A/B test, true rates 10% vs 11%, {n} users per arm: observed {xa} vs {xb} conversions"
    );

    // 1. Classical z-test.
    let (z, p) = two_proportion_z(xa, n as u64, xb, n as u64)?;
    println!("  z-test:            z = {z:.3}, p = {p:.4}");

    // 2. Bootstrap interval for the difference in conversion rates.
    let t0 = Instant::now();
    let diffs: Vec<f64> = (0..10_000)
        .map(|_| mean(&resample(&b, &mut rng)).unwrap() - mean(&resample(&a, &mut rng)).unwrap())
        .collect();
    let (lo, hi) = (quantile(&diffs, 0.025)?, quantile(&diffs, 0.975)?);
    println!(
        "  bootstrap:         difference {:.4}, 95% interval [{lo:.4}, {hi:.4}] ({:.2} s for 10,000 resamples)",
        mean(&b)? - mean(&a)?,
        t0.elapsed().as_secs_f64()
    );

    // 3. Permutation test.
    let t0 = Instant::now();
    let p_perm = permutation_test(&a, &b, 10_000, &mut rng)?;
    println!(
        "  permutation test:  p = {p_perm:.4} ({:.2} s for 10,000 permutations)",
        t0.elapsed().as_secs_f64()
    );

    // 4. Bayesian analysis with uniform priors.
    let prior = BetaPosterior::new(1.0, 1.0)?;
    let post_a = prior.update(xa, n as u64 - xa);
    let post_b = prior.update(xb, n as u64 - xb);
    let p_better = prob_greater(&post_a, &post_b, 200_000, &mut rng);
    println!(
        "  Bayes:             posterior means {:.4} and {:.4}, P(B > A | data) = {p_better:.4}",
        post_a.mean(),
        post_b.mean()
    );

    // 5. The same posterior for B, sampled by Metropolis-Hastings from its unnormalized density.
    let (alpha, beta) = (post_b.a, post_b.b);
    let log_target = |t: f64| {
        if t > 0.0 && t < 1.0 {
            (alpha - 1.0) * t.ln() + (beta - 1.0) * (1.0 - t).ln()
        } else {
            f64::NEG_INFINITY
        }
    };
    let (chain, acc) = metropolis(log_target, 0.5, 0.01, 200_000, 20_000, &mut rng);
    println!(
        "  Metropolis-Hastings for B: acceptance {acc:.3}, chain mean {:.4} (exact {:.4})",
        mean(&chain)?,
        post_b.mean()
    );
    Ok(())
}
