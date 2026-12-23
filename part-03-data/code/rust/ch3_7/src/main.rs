//! Read the five annotators' labels written by ch3_7_agreement.py, combine them, and time it.

use std::fs;
use std::time::Instant;

use ch3_7::{dawid_skene, fleiss_kappa};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let text = fs::read_to_string("../../python/data/labels_5.csv")?;
    let labels: Vec<Vec<usize>> = text
        .lines()
        .map(|line| line.split(',').map(|v| v.trim().parse()).collect())
        .collect::<Result<_, _>>()?;
    let table = |raters: usize| -> Vec<Vec<u32>> {
        labels
            .iter()
            .map(|row| {
                let mut counts = vec![0; 3];
                for &l in &row[..raters] {
                    counts[l] += 1;
                }
                counts
            })
            .collect()
    };
    println!("{} items, {} raters", labels.len(), labels[0].len());
    println!(
        "Fleiss' kappa, all five: {:.3}; without E: {:.3}",
        fleiss_kappa(&table(5)),
        fleiss_kappa(&table(4))
    );
    let start = Instant::now();
    let t = dawid_skene(&labels, 3, 50);
    let ms = start.elapsed().as_secs_f64() * 1e3;
    let out: String = t
        .iter()
        .map(|p| {
            p.iter()
                .map(|v| format!("{v:.17e}"))
                .collect::<Vec<_>>()
                .join(",")
        })
        .collect::<Vec<_>>()
        .join("\n");
    fs::write("../../python/data/ds_rust.csv", out + "\n")?;
    println!("Dawid-Skene, 50 rounds: {ms:.1} ms");
    Ok(())
}
