use ensembles_rs::Matrix;
use ensembles_rs::boosting::{self, Bins, Booster, Loss};
use ensembles_rs::forest::{self, Forest};
use std::error::Error;
use std::time::Instant;

/// Rows of features with the label in the last column; "nan" marks a missing value.
struct Table {
    x: Vec<f32>,
    cols: usize,
    y: Vec<f32>,
}

impl Table {
    fn from_csv(path: &str) -> Result<Self, Box<dyn Error>> {
        let text = std::fs::read_to_string(path)?;
        let (mut x, mut y, mut cols) = (Vec::new(), Vec::new(), 0);
        for line in text.lines() {
            let mut row: Vec<f32> = line.split(',').map(str::parse).collect::<Result<_, _>>()?;
            y.push(row.pop().ok_or("an empty line")?);
            cols = row.len();
            x.extend(row);
        }
        Ok(Self { x, cols, y })
    }

    /// The first `n` rows of the synthetic data of timings.py, from row `from` on.
    fn synthetic(from: usize, n: usize) -> Result<Self, Box<dyn Error>> {
        let cols = 20;
        let bytes = std::fs::read("../python/syn_x.f32")?;
        let bytes = &bytes[from * cols * 4..(from + n) * cols * 4];
        let x = bytes.as_chunks().0.iter().map(|b| f32::from_le_bytes(*b));
        let y = std::fs::read("../python/syn_y.u8")?;
        Ok(Self {
            x: x.collect(),
            cols,
            y: y[from..from + n].iter().map(|&v| f32::from(v)).collect(),
        })
    }

    fn rows(&self) -> impl Iterator<Item = &[f32]> {
        self.x.chunks_exact(self.cols)
    }

    fn matrix(&self) -> Matrix {
        Matrix::from_rows(&self.x, self.cols)
    }

    fn labels(&self) -> Vec<bool> {
        self.y.iter().map(|&v| v > 0.5).collect()
    }
}

const BOOST: boosting::Params = boosting::Params {
    loss: Loss::Logistic,
    trees: 100,
    learning_rate: 0.1,
    max_depth: 6,
    lambda: 1.0,
    gamma: 0.0,
    min_child_weight: 1.0,
    start: None,
};

const FOREST: forest::Params = forest::Params {
    trees: 100,
    features: 4,
    min_leaf: 1,
    seed: 0,
    threads: 1,
};

fn against_xgboost() -> Result<(), Box<dyn Error>> {
    println!("Boosting against XGBoost's exact method: is the digit even? 100 trees, depth 6");
    for (name, file) in [
        ("complete", "digits"),
        ("20% of pixels missing", "digits_gaps"),
    ] {
        let train = Table::from_csv(&format!("../python/{file}_train.csv"))?;
        let test = Table::from_csv(&format!("../python/{file}_test.csv"))?;
        let text = std::fs::read_to_string(format!("../python/{file}_xgboost.csv"))?;
        let theirs: Vec<f32> = text.lines().map(str::parse).collect::<Result<_, _>>()?;
        let p = boosting::Params {
            start: Some(0.0),
            ..BOOST
        };
        let booster = Booster::fit(&Bins::new(&train.matrix()), &train.y, &p);
        let ours = booster.margins(&test.x, test.cols);
        let gaps = ours.iter().zip(&theirs).map(|(a, b)| (a - b).abs());
        println!(
            "  {name:21}: {} leaves, largest gap in the margins of {} test images {:.1e}, accuracy {:.4}",
            booster.trees.iter().map(|t| t.leaves()).sum::<usize>(),
            ours.len(),
            gaps.fold(0.0, f32::max),
            accuracy(&ours, 0.0, &test.y)
        );
    }
    Ok(())
}

fn mean_and_sd(values: &[f64]) -> String {
    let mean = values.iter().sum::<f64>() / values.len() as f64;
    let variance = values.iter().map(|v| (v - mean).powi(2)).sum::<f64>() / values.len() as f64;
    format!("{mean:.4} (sd {:.4})", variance.sqrt())
}

fn forests() -> Result<(), Box<dyn Error>> {
    println!("\nForests of 200 trees on breast cancer, 10 seeds: accuracy (compare forest.py)");
    let train = Table::from_csv("../python/bc_train.csv")?;
    let test = Table::from_csv("../python/bc_test.csv")?;
    let (x, y) = (train.matrix(), train.labels());
    for (name, features) in [("bagging, 30 features", 30), ("forest, 5 features", 5)] {
        let (mut on_test, mut out_of_bag) = (Vec::new(), Vec::new());
        for seed in 0..10 {
            let p = forest::Params {
                trees: 200,
                features,
                seed,
                threads: 2,
                ..FOREST
            };
            let forest = Forest::fit(&x, &y, &p);
            let shares = forest.probabilities(&test.x, test.cols);
            on_test.push(accuracy(&shares, 0.5, &test.y));
            let hits = forest.out_of_bag.iter().zip(&y);
            let hits = hits.filter(|(share, y)| (share.unwrap_or(0.5) > 0.5) == **y);
            out_of_bag.push(hits.count() as f64 / y.len() as f64);
        }
        println!(
            "  {name:21} test {}   out of bag {}",
            mean_and_sd(&on_test),
            mean_and_sd(&out_of_bag)
        );
    }
    Ok(())
}

/// The fastest of three runs in seconds, or of as many as start within 20 seconds, and the
/// last run's result.
fn best_of<T>(mut f: impl FnMut() -> T) -> (f64, T) {
    let (mut best, mut spent, mut runs) = (f64::INFINITY, 0.0, 0);
    loop {
        let start = Instant::now();
        let out = f();
        let seconds = start.elapsed().as_secs_f64();
        (best, spent, runs) = (best.min(seconds), spent + seconds, runs + 1);
        if runs == 3 || spent >= 20.0 {
            return (best, out);
        }
    }
}

/// The share of predictions on the right side of `cut`.
fn accuracy(predictions: &[f32], cut: f32, labels: &[f32]) -> f64 {
    let pairs = predictions.iter().zip(labels);
    pairs.filter(|(p, y)| (**p > cut) == (**y > 0.5)).count() as f64 / labels.len() as f64
}

fn timings() -> Result<(), Box<dyn Error>> {
    let test = Table::synthetic(1_000_000, 100_000)?;
    println!("\n100 trees on the synthetic data of timings.py, one thread; seconds, best of 3");
    println!("           boosting, depth 6                  random forest, 4 features per split");
    println!("        n     bin     fit   score     acc       fit   score     acc");
    for n in [10_000, 30_000, 100_000, 300_000, 1_000_000] {
        let train = Table::synthetic(0, n)?;
        let x = train.matrix();
        let (t_bin, bins) = best_of(|| Bins::new(&x));
        let (t_fit, booster) = best_of(|| Booster::fit(&bins, &train.y, &BOOST));
        let (t_score, margins) = best_of(|| booster.margins(&test.x, test.cols));
        let acc = accuracy(&margins, 0.0, &test.y);
        print!("  {n:7}  {t_bin:6.3}  {t_fit:6.3}  {t_score:6.3}  {acc:.4}");
        if n <= 100_000 {
            let y = train.labels();
            let (t_fit, forest) = best_of(|| Forest::fit(&x, &y, &FOREST));
            let (t_score, shares) = best_of(|| forest.probabilities(&test.x, test.cols));
            let acc = accuracy(&shares, 0.5, &test.y);
            print!("    {t_fit:6.3}  {t_score:6.3}  {acc:.4}");
        }
        println!();
        if n == 100_000 {
            let one_by_one = || test.rows().map(|row| booster.margin(row)).sum::<f32>();
            let (seconds, _) = best_of(one_by_one);
            let two = forest::Params {
                threads: 2,
                ..FOREST
            };
            let y = train.labels();
            let (parallel, _) = best_of(|| Forest::fit(&x, &y, &two));
            println!(
                "           (row by row, boosting scores in {:.2} microseconds per row;\
                 \x20the forest grows in {parallel:.3} s on 2 threads)",
                1e6 * seconds / 1e5
            );
        }
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    against_xgboost()?;
    forests()?;
    timings()
}
