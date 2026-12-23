//! Generator speed, alias method vs binary search on a Zipf vocabulary, and Welford vs the naive formula.
//! Run with: cargo run --release

use std::hint::black_box;
use std::time::Instant;

use prob::{AliasTable, CumulativeTable, Rng, Welford};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut rng = Rng::seed(2026);

    // 1. Raw speed of the generator.
    let n = 100_000_000;
    let start = Instant::now();
    let mut acc = 0u64;
    for _ in 0..n {
        acc ^= rng.next_u64();
    }
    black_box(acc);
    println!(
        "xoshiro256**: {:.2} ns per 64-bit word",
        start.elapsed().as_secs_f64() * 1e9 / n as f64
    );

    // 2. Sampling tokens from a Zipf distribution over a 100,000-word vocabulary.
    let k = 100_000;
    let weights: Vec<f64> = (1..=k).map(|r| 1.0 / r as f64).collect();
    let total: f64 = weights.iter().sum();
    let t0 = Instant::now();
    let cumulative = CumulativeTable::new(&weights)?;
    let t_build_cum = t0.elapsed().as_secs_f64();
    let t0 = Instant::now();
    let alias = AliasTable::new(&weights)?;
    let t_build_alias = t0.elapsed().as_secs_f64();
    let draws = 10_000_000;
    let mut counts_cum = vec![0u32; k];
    let mut counts_alias = vec![0u32; k];
    let t0 = Instant::now();
    for _ in 0..draws {
        counts_cum[cumulative.sample(&mut rng)] += 1;
    }
    let t_cum = t0.elapsed().as_secs_f64();
    let t0 = Instant::now();
    for _ in 0..draws {
        counts_alias[alias.sample(&mut rng)] += 1;
    }
    let t_alias = t0.elapsed().as_secs_f64();
    println!("\nZipf vocabulary of {k} words, {draws} draws each:");
    println!(
        "  binary search: setup {:6.2} ms, {:5.1} ns per draw",
        t_build_cum * 1e3,
        t_cum * 1e9 / draws as f64
    );
    println!(
        "  alias method:  setup {:6.2} ms, {:5.1} ns per draw",
        t_build_alias * 1e3,
        t_alias * 1e9 / draws as f64
    );
    println!("  rank   exact p    binary search   alias");
    for r in [0, 1, 2, 99, 9_999] {
        println!(
            "  {:5}   {:.6}   {:.6}        {:.6}",
            r + 1,
            weights[r] / total,
            counts_cum[r] as f64 / draws as f64,
            counts_alias[r] as f64 / draws as f64
        );
    }

    // 3. Variance of values near 1e9: the naive one-pass formula against Welford.
    let m = 1_000_000;
    let xs: Vec<f64> = (0..m).map(|_| 1e9 + rng.uniform()).collect();
    let (mut sum, mut sum_sq) = (0.0, 0.0);
    for &x in &xs {
        sum += x;
        sum_sq += x * x;
    }
    let naive = sum_sq / m as f64 - (sum / m as f64).powi(2);
    let mut whole = Welford::default();
    xs.iter().for_each(|&x| whole.push(x));
    let mut merged = Welford::default();
    for chunk in xs.chunks(m / 4) {
        let mut part = Welford::default();
        chunk.iter().for_each(|&x| part.push(x));
        merged.merge(&part);
    }
    println!(
        "\nvariance of 1e9 + Uniform(0, 1), {m} values (exact 1/12 = {:.6}):",
        1.0 / 12.0
    );
    println!("  naive E[x^2] - E[x]^2:      {naive:.6}");
    println!("  Welford, one pass:          {:.6}", whole.variance());
    println!("  Welford, 4 chunks merged:   {:.6}", merged.variance());
    Ok(())
}
