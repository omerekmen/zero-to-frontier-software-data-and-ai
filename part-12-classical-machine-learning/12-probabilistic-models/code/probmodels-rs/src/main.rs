//! Compares the crate with the Python scripts and measures its speed. The files come from
//! python/export_for_rust.py.

use probmodels_rs::{
    Matrix, Rng,
    gp::{self, Gp},
    hmm::{Chain, NormalHmm},
    models::Radon,
    net::Network,
    nuts::{diagnose, four_chains},
};
use std::{io, time::Instant};

const FOLDER: &str = "../python/for_rust";

fn clock<T>(f: impl FnOnce() -> T) -> (T, f64) {
    let start = Instant::now();
    let result = f();
    (result, start.elapsed().as_secs_f64())
}

fn random_start(k: usize, spread: f64, rng: &mut Rng) -> NormalHmm {
    let mut moves = Matrix::zeros(k, k);
    for i in 0..k {
        let row = moves.row_mut(i);
        row.fill_with(|| 0.1 * rng.uniform() / k as f64);
        row[i] += 0.9;
        let sum: f64 = row.iter().sum();
        row.iter_mut().for_each(|p| *p /= sum);
    }
    NormalHmm {
        chain: Chain {
            start: vec![1.0 / k as f64; k],
            moves,
        },
        mean: vec![0.0; k],
        sd: (0..k)
            .map(|_| spread * (0.3 + 1.7 * rng.uniform()))
            .collect(),
    }
}

fn main() -> io::Result<()> {
    let read = |name: &str| Matrix::read_csv(format!("{FOLDER}/{name}.csv"));

    println!("Bayesian networks: every variable, given three others");
    for name in ["alarm", "hailfinder", "andes", "pigs"] {
        let net = Network::read(format!("{FOLDER}/{name}.txt"))?;
        let seen = read(&format!("{name}_seen"))?;
        let seen: Vec<_> = seen
            .iter()
            .map(|r| (r[0] as usize, r[1] as usize))
            .collect();
        let known = read(&format!("{name}_answers"))?;
        let ask = |row: &[f64]| (net.ask(row[0] as usize, &seen)[0] - row[1]).abs();
        let (gap, t) = clock(|| known.iter().map(ask).fold(0.0, f64::max));
        let n = known.rows();
        println!("time net {name:10} {n:3} answers {t:.4} s   gap to Python {gap:.0e}");
    }

    println!("\nHidden Markov models");
    let returns = read("returns")?.data;
    let mut rng = Rng(1);
    let (fits, t) = clock(|| {
        let fits = (0..20).map(|_| random_start(3, 0.948, &mut rng).fit(&returns, 1e-9));
        fits.map(|(_, total)| total).collect::<Vec<f64>>()
    });
    let best = fits.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let near = fits.iter().filter(|&&f| best - f < 1.0).count();
    println!("time fit 20 starts on 2,780 returns {t:.2} s   best {best:.2}, found {near} times");
    for k in [3, 10] {
        let model = random_start(k, 1.0, &mut rng);
        let x: Vec<f64> = (0..1_000_000).map(|_| rng.normal()).collect();
        let log_b = model.log_b(&x);
        let (_, a) = clock(|| model.chain.forward(&log_b));
        let (_, b) = clock(|| model.chain.smooth(&log_b));
        let (_, c) = clock(|| model.chain.best_path(&log_b));
        println!(
            "time hmm {k:2} states, 1,000,000 steps: filter {a:.3} s, smooth {b:.3} s, path {c:.3} s"
        );
    }

    println!("\nGaussian processes");
    let split = |table: &Matrix, n: usize| {
        let y: Vec<f64> = table.column(0).take(n).collect();
        let rows = table.iter().take(n).flat_map(|r| r[1..].to_vec());
        (Matrix::new(rows.collect(), table.cols - 1), y)
    };
    let (x, y) = split(&read("concrete")?, 300);
    let start = [0.0, 0.1_f64.ln(), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0];
    let (found, t) = clock(|| gp::fit(&x, &y, &start, 2).expect("positive definite"));
    println!(
        "time fit 300 samples of concrete {t:.2} s   evidence {:.3}",
        found.1
    );
    let table = read("diamonds")?;
    for n in [1_000, 2_000, 4_000, 8_000] {
        let (x, y) = split(&table, n);
        let settings = [
            0.0,
            0.01_f64.ln(),
            0.5,
            0.5,
            0.5,
            0.5,
            0.5,
            0.5,
            0.5,
            0.5,
            0.5,
        ];
        for threads in [1, 2] {
            let (gp, t) = clock(|| Gp::new(&x, &y, &settings, threads));
            assert!(gp.is_some());
            println!("time gp {n:5} rows, {threads} threads {t:.3} s");
        }
    }

    println!("\nNUTS on the radon model: 4 chains of 1,000 draws");
    let radon = Radon::read(FOLDER)?;
    let (chains, t) = clock(|| four_chains(&radon, 1_000, 1));
    let values: Vec<Vec<Vec<f64>>> = chains
        .iter()
        .map(|c| c.draws.iter().map(|x| radon.readable(x)).collect())
        .collect();
    let (mut worst, mut hat) = (f64::INFINITY, 0.0_f64);
    for j in 0..90 {
        let one: Vec<Vec<f64>> = values
            .iter()
            .map(|c| c.iter().map(|v| v[j]).collect())
            .collect();
        let (r_hat, worth) = diagnose(&one);
        (worst, hat) = (worst.min(worth), hat.max(r_hat));
    }
    let gradients: usize = chains.iter().map(|c| c.gradients).sum();
    let broken: usize = chains.iter().map(|c| c.broken).sum();
    println!(
        "time nuts {t:.3} s   effective draws {worst:.0}, {:.0} per second, R-hat {hat:.3}",
        worst / t
    );
    println!(
        "{:.1} gradients per draw, {broken} paths broke off",
        gradients as f64 / 4_000.0
    );
    let mean = |j: usize| values.iter().flatten().map(|v| v[j]).sum::<f64>() / 4_000.0;
    println!(
        "level {:.2}, uranium {:.2}, spread {:.2}",
        mean(0),
        mean(1),
        mean(3)
    );
    Ok(())
}
