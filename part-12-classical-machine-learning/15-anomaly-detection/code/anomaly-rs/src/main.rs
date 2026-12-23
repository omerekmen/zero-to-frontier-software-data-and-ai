//! The detectors at work: the same answers as in Python, and how fast they come.

use anomaly_rs::{
    few,
    forest::{Forest, usual},
    metrics, parallel,
    rows::{Rows, read_f64},
    seasonal::{Seasonal, incidents},
    threshold::{Calibration, alarms, pareto},
};
use std::{error::Error, fs, hint::black_box, path::Path, time::Instant};

const RUNS: usize = 5;

/// The shortest of several runs in milliseconds, and the last result.
fn timed<T>(mut work: impl FnMut() -> T) -> (f64, T) {
    let mut run = || {
        let start = Instant::now();
        let result = black_box(work());
        (start.elapsed().as_secs_f64() * 1e3, result)
    };
    (1..RUNS).fold(run(), |best, _| {
        let next = run();
        (best.0.min(next.0), next.1)
    })
}

fn labels(path: &Path) -> std::io::Result<Vec<bool>> {
    Ok(fs::read(path)?.into_iter().map(|byte| byte == 1).collect())
}

fn main() -> Result<(), Box<dyn Error>> {
    let folder = Path::new("../python/data/rust");
    let cores = parallel::cores();

    println!("AUC on three tables    8 random rows   isolation forest");
    for (name, width) in [("6_cardio", 21), ("32_shuttle", 9), ("38_thyroid", 6)] {
        let rows = Rows::read(&folder.join(format!("{name}.rows")), width)?;
        let strange = labels(&folder.join(format!("{name}.labels")))?;
        let near = few::score(&rows, &rows, 100, 0, cores);
        let deep = Forest::fit(&rows, 300, 256, 0, cores).score(&rows, cores);
        let [near, deep] = [near, deep].map(|scores| metrics::auc(&scores, &strange));
        println!("  {name:19}{near:15.4}{deep:19.4}");
    }

    let taxis = read_f64(&folder.join("taxis.values"))?;
    let expected = read_f64(&folder.join("taxis.surprise"))?;
    let (ms, verdicts) = timed(|| {
        let mut detector = Seasonal::new(7 * 48, 8);
        taxis.iter().map(|&value| detector.push(value)).collect::<Vec<_>>()
    });
    let gap = verdicts.iter().zip(&expected).filter_map(|(&z, y)| z.map(|z| (z - y).abs()));
    println!("\ntaxis: largest difference from Python {:.0e}", gap.fold(0.0, f64::max));
    let alarm = verdicts.iter().enumerate().filter(|(_, z)| z.is_some_and(|z| z.abs() > 4.0));
    let calls = incidents(alarm.map(|(place, _)| place), 48);
    let alarms_in_all: usize = calls.iter().map(|(_, _, count)| count).sum();
    println!("  {alarms_in_all} alarms in {} incidents", calls.len());
    println!("  {:.0} ns per value", ms * 1e6 / taxis.len() as f64);

    let mut scores = read_f64(&folder.join("scores.values"))?;
    let batch = scores.split_off(10_000);
    let answers = read_f64(&folder.join("answers.values"))?;
    let known = Calibration::new(scores.clone());
    let p: Vec<f64> = batch.iter().map(|&score| known.p_value(score)).collect();
    let mut excess: Vec<f64> = scores.iter().filter(|&&s| s > 2.0).map(|s| s - 2.0).collect();
    excess.sort_unstable_by(f64::total_cmp);
    let (shape, scale) = pareto(&excess);
    let found = alarms(&p, 0.1).len() as f64;
    let ours = [p.iter().sum(), found, shape, scale, known.beyond(1e-5), usual(256)];
    let gap = ours.iter().zip(&answers).map(|(a, b): (&f64, _)| (a - b).abs());
    println!("\nsix numbers about thresholds: largest difference {:.0e}", gap.fold(0.0, f64::max));

    let known = Rows::read(&folder.join("fraud_known.rows"), 29)?;
    let new = Rows::read(&folder.join("fraud_new.rows"), 29)?;
    let fraud = labels(&folder.join("fraud_new.labels"))?;
    println!("\n{} card payments with 29 columns, {} known", new.len(), known.len());
    println!(
        "                         threads   fit ms   score ms   ns per row    AUC   first 1,000"
    );
    for threads in [1, cores] {
        let (ms, scores) = timed(|| few::score(&known, &new, 100, 0, threads));
        report("8 random rows", threads, 0.0, ms, &scores, &fraud);
        let (fit, forest) = timed(|| Forest::fit(&known, 100, 256, 0, threads));
        let (ms, scores) = timed(|| forest.score(&new, threads));
        report("isolation forest", threads, fit, ms, &scores, &fraud);
    }
    Ok(())
}

fn report(name: &str, threads: usize, fit: f64, ms: f64, scores: &[f32], fraud: &[bool]) {
    let each = ms * 1e6 / scores.len() as f64;
    let (auc, first) = (metrics::auc(scores, fraud), metrics::found(scores, fraud, 1000));
    println!("  {name:20}{threads:10}{fit:9.1}{ms:11.1}{each:13.0}{auc:7.3}{first:14}");
}
