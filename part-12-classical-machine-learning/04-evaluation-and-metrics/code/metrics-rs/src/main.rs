use metrics_rs::{BinnedAuc, Counts, average_precision, brier, delong, log_loss, roc_auc};
use std::time::Instant;

type Scores = (Vec<bool>, Vec<f64>, Vec<f64>);

/// Labels and the two models' scores written by python/uncertainty.py.
fn read_scores(path: &str) -> Result<Scores, Box<dyn std::error::Error>> {
    let text = std::fs::read_to_string(path)?;
    let (mut y, mut a, mut b) = (Vec::new(), Vec::new(), Vec::new());
    for line in text.lines().skip(1).filter(|l| !l.is_empty()) {
        let mut parts = line.split(',');
        let mut next = || parts.next().ok_or("short line");
        y.push(next()? == "1");
        a.push(next()?.parse()?);
        b.push(next()?.parse()?);
    }
    Ok((y, a, b))
}

/// xorshift64* uniform numbers on [0, 1) and Box-Muller normals, so the crate needs no rand.
struct Rng(u64);

impl Rng {
    fn uniform(&mut self) -> f64 {
        self.0 ^= self.0 >> 12;
        self.0 ^= self.0 << 25;
        self.0 ^= self.0 >> 27;
        (self.0.wrapping_mul(0x2545_F491_4F6C_DD1D) >> 11) as f64 / (1u64 << 53) as f64
    }

    fn normal(&mut self) -> f64 {
        let (u, v) = (1.0 - self.uniform(), self.uniform());
        (-2.0 * u.ln()).sqrt() * (std::f64::consts::TAU * v).cos()
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    // 1. The worked example
    let s = [0.95, 0.85, 0.80, 0.70, 0.55, 0.45, 0.40, 0.30, 0.20, 0.10];
    let y = [
        true, true, false, true, false, true, false, false, false, false,
    ];
    let pred: Vec<bool> = s.iter().map(|&v| v >= 0.5).collect();
    let c = Counts::new(&y, &pred);
    println!(
        "worked example: TP {}, FP {}, FN {}, TN {}; precision {:.4}, recall {:.4}, F1 {:.4}, MCC {:.4}",
        c.tp,
        c.fp,
        c.fn_,
        c.tn,
        c.precision(),
        c.recall(),
        c.f1(),
        c.mcc()
    );
    let (aucs, cov) = delong(&y, &[&s]);
    println!(
        "  ROC AUC {:.4} (DeLong s.e. {:.4}), average precision {:.4}, log loss {:.4}, Brier {:.4}",
        roc_auc(&y, &s),
        cov[0][0].sqrt(),
        average_precision(&y, &s),
        log_loss(&y, &s),
        brier(&y, &s)
    );
    assert!((aucs[0] - roc_auc(&y, &s)).abs() < 1e-12);

    // 2. Two models on the RAND test set: DeLong's paired comparison, as in uncertainty.py
    let (y, a, b) = read_scores("../python/rand_test_scores.csv")?;
    let (aucs, cov) = delong(&y, &[&a, &b]);
    let diff = aucs[0] - aucs[1];
    let se_diff = (cov[0][0] + cov[1][1] - 2.0 * cov[0][1]).sqrt();
    println!("\nRAND test set: {} person-years", y.len());
    println!(
        "  model A: AUC {:.4} (s.e. {:.4}); model B: AUC {:.4} (s.e. {:.4})",
        aucs[0],
        cov[0][0].sqrt(),
        aucs[1],
        cov[1][1].sqrt()
    );
    println!(
        "  difference {:.4}, paired s.e. {:.4}, z = {:.2}; average precision A {:.4}, B {:.4}",
        diff,
        se_diff,
        diff / se_diff,
        average_precision(&y, &a),
        average_precision(&y, &b)
    );

    // 3. Scale: 10,000,000 scores, exact by sorting and approximate by binning
    let n = 10_000_000;
    let mut rng = Rng(42);
    let mut labels = Vec::with_capacity(n);
    let mut scores = Vec::with_capacity(n);
    for _ in 0..n {
        let t = rng.uniform() < 0.05;
        let z = rng.normal() + if t { 1.0 } else { 0.0 } - 3.0;
        labels.push(t);
        scores.push(1.0 / (1.0 + (-z).exp()));
    }
    let n_pos = labels.iter().filter(|&&t| t).count();
    println!("\n{n} scores, {n_pos} positive");
    let t0 = Instant::now();
    let exact = roc_auc(&labels, &scores);
    println!(
        "  exact AUC (sort and sweep)      {exact:.6}  {:8.1} ms",
        t0.elapsed().as_secs_f64() * 1e3
    );
    for bins in [100, 1_000, 100_000] {
        let t0 = Instant::now();
        let mut h = BinnedAuc::new(bins);
        for (&t, &v) in labels.iter().zip(&scores) {
            h.update(t, v);
        }
        let approx = h.auc();
        println!(
            "  binned, {bins:>7} bins           {approx:.6}  {:8.1} ms   error {:+.1e}",
            t0.elapsed().as_secs_f64() * 1e3,
            approx - exact
        );
    }
    // eight shards, as eight machines would see them, merged into one histogram
    let mut whole = BinnedAuc::new(1_000);
    let shard = n / 8;
    for k in 0..8 {
        let mut part = BinnedAuc::new(1_000);
        for i in k * shard..(k + 1) * shard {
            part.update(labels[i], scores[i]);
        }
        whole.merge(&part);
    }
    let mut single = BinnedAuc::new(1_000);
    for (&t, &v) in labels.iter().zip(&scores) {
        single.update(t, v);
    }
    println!(
        "  eight shards merged give the same histogram as one pass: {}",
        whole == single
    );
    Ok(())
}
