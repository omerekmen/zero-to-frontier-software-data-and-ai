use std::time::Instant;

use infotheory::{Huffman, compress, decompress, entropy, markov_chain};

fn main() {
    let p = vec![
        vec![0.90, 0.05, 0.03, 0.02],
        vec![0.10, 0.80, 0.05, 0.05],
        vec![0.05, 0.05, 0.85, 0.05],
        vec![0.20, 0.10, 0.10, 0.60],
    ];
    let n = 10_000_000;
    let mut rng = prob::Rng::seed(10);
    let data = markov_chain(&p, n, &mut rng);

    // empirical entropies: order 0 from symbol counts, order 1 from pair counts
    let mut counts = [0u64; 4];
    let mut pairs = [[0u64; 4]; 4];
    data.iter().for_each(|&s| counts[s] += 1);
    data.windows(2).for_each(|w| pairs[w[0]][w[1]] += 1);
    let marginal: Vec<f64> = counts.iter().map(|&c| c as f64 / n as f64).collect();
    let pair_total = (n - 1) as f64;
    let cond: f64 = pairs
        .iter()
        .map(|row| {
            let r: u64 = row.iter().sum();
            let probs: Vec<f64> = row.iter().map(|&c| c as f64 / r as f64).collect();
            r as f64 / pair_total * entropy(&probs)
        })
        .sum();
    println!("{n} symbols from the 4-state Markov chain of the Python layer (bits per symbol)");
    println!(
        "   empirical order-0 entropy H(X)            {:.4}",
        entropy(&marginal)
    );
    println!("   empirical order-1 entropy H(X_t | X_t-1)  {cond:.4}");

    let h = Huffman::from_counts(&counts);
    let t0 = Instant::now();
    let (bytes, _) = h.encode(&data);
    let enc = t0.elapsed().as_secs_f64();
    let t0 = Instant::now();
    let back = h.decode(&bytes, n);
    let dec = t0.elapsed().as_secs_f64();
    assert_eq!(back, data);
    println!("   coder                       bits/symbol   encode       decode       (lengths)");
    println!(
        "   Huffman, order 0            {:11.4}   {:5.1} Msym/s   {:5.1} Msym/s   {:?}",
        8.0 * bytes.len() as f64 / n as f64,
        n as f64 / enc / 1e6,
        n as f64 / dec / 1e6,
        h.lengths()
    );
    for order in [0, 1] {
        let t0 = Instant::now();
        let (bytes, ideal) = compress(&data, 4, order);
        let enc = t0.elapsed().as_secs_f64();
        let t0 = Instant::now();
        let back = decompress(&bytes, n, 4, order);
        let dec = t0.elapsed().as_secs_f64();
        assert_eq!(back, data);
        println!(
            "   arithmetic, adaptive order {order} {:11.4}   {:5.1} Msym/s   {:5.1} Msym/s   (ideal {:.4}; output exceeds it by {:.1} bits in total)",
            8.0 * bytes.len() as f64 / n as f64,
            n as f64 / enc / 1e6,
            n as f64 / dec / 1e6,
            ideal / n as f64,
            8.0 * bytes.len() as f64 - ideal
        );
    }
}
