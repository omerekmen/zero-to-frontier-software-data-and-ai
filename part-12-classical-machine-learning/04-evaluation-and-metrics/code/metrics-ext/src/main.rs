//! The library route: linfa 0.9's classification metrics on the same cases as metrics-rs.
//! linfa computes in f32 and keeps its ROC counts in f32 as well.

use linfa::prelude::*;
use metrics_rs::{Counts, roc_auc};
use ndarray::Array1;
use std::time::Instant;

type Scores = (Vec<bool>, Vec<f64>, Vec<f64>);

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

/// linfa's ROC AUC for f64 scores (converted to its f32 probability type).
fn linfa_auc(y: &[bool], s: &[f64]) -> Result<f32, linfa::Error> {
    let probs: Array1<Pr> = s.iter().map(|&v| Pr::new(v as f32)).collect();
    Ok(probs.roc(y)?.area_under_curve())
}

/// The same xorshift64* and Box-Muller generator as metrics-rs, so the data match.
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
    // 1. The worked example: confusion matrix and its rates, both libraries
    let s = [0.95, 0.85, 0.80, 0.70, 0.55, 0.45, 0.40, 0.30, 0.20, 0.10];
    let y = [
        true, true, false, true, false, true, false, false, false, false,
    ];
    let pred: Vec<bool> = s.iter().map(|&v| v >= 0.5).collect();
    let ours = Counts::new(&y, &pred);
    let truth: Array1<usize> = y.iter().map(|&t| usize::from(t)).collect();
    let decided: Array1<usize> = pred.iter().map(|&p| usize::from(p)).collect();
    let cm = decided.confusion_matrix(&truth)?; // the call order linfa's documentation shows
    println!("worked example, linfa: predictions.confusion_matrix(&truth)");
    println!("{cm:?}");
    println!("            ours    linfa");
    println!("precision   {:.4}  {:.4}", ours.precision(), cm.precision());
    println!("recall      {:.4}  {:.4}", ours.recall(), cm.recall());
    println!("F1          {:.4}  {:.4}", ours.f1(), cm.f1_score());
    println!("accuracy    {:.4}  {:.4}", ours.accuracy(), cm.accuracy());
    println!("MCC         {:.4}  {:.4}", ours.mcc(), cm.mcc());
    let swapped = truth.confusion_matrix(&decided)?;
    println!(
        "truth.confusion_matrix(&predictions) instead: precision {:.4}, recall {:.4}",
        swapped.precision(),
        swapped.recall()
    );
    println!(
        "ROC AUC: ours {:.4}, linfa {:.4}",
        roc_auc(&y, &s),
        linfa_auc(&y, &s)?
    );

    // 2. The RAND test set
    let (y, a, b) = read_scores("../python/rand_test_scores.csv")?;
    println!("\nRAND test set, {} person-years", y.len());
    for (name, sc) in [("A", &a), ("B", &b)] {
        println!(
            "  model {name}: ROC AUC ours {:.6}, linfa {:.6}",
            roc_auc(&y, sc),
            linfa_auc(&y, sc)?
        );
    }

    // 3. Scale: f32 counts stop at 2^24 = 16,777,216
    for n in [10_000_000usize, 20_000_000] {
        let mut rng = Rng(42);
        let mut labels = Vec::with_capacity(n);
        let mut scores = Vec::with_capacity(n);
        for _ in 0..n {
            let t = rng.uniform() < 0.05;
            let z = rng.normal() + if t { 1.0 } else { 0.0 } - 3.0;
            labels.push(t);
            scores.push(1.0 / (1.0 + (-z).exp()));
        }
        let n_neg = labels.iter().filter(|&&t| !t).count();
        let t0 = Instant::now();
        let exact = roc_auc(&labels, &scores);
        let t_ours = t0.elapsed().as_secs_f64() * 1e3;
        let t0 = Instant::now();
        let lin = linfa_auc(&labels, &scores)?;
        let t_lin = t0.elapsed().as_secs_f64() * 1e3;
        println!(
            "\n{n} scores ({n_neg} negative): ours {exact:.6} ({t_ours:.1} ms), \
             linfa {lin:.6} ({t_lin:.1} ms), difference {:+.1e}",
            f64::from(lin) - exact
        );
    }
    Ok(())
}
