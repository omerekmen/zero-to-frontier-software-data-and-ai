//! The published crates on the problems of the chapter. The files come from
//! python/export_for_rust.py.

use bio::stats::hmm::{self, univariate_continuous_emission::GaussianModel};
use egobox_gp::{
    GaussianProcess, ParamTuning, correlation_models::Matern52Corr, mean_models::ConstantMean,
};
use friedrich::{
    gaussian_process::GaussianProcess as Friedrich,
    kernel::{Exponential, Kernel, Matern1, Matern2, SquaredExp},
};
use linfa::traits::Fit;
use nalgebra::RowDVector;
use ndarray::{Array1, Array2};
use nuts_rs::{
    Chain, CpuLogpFunc, CpuMath, CpuMathError, DiagNutsSettings, HasDims, LogpError, Settings,
    WalnutsOptions,
    rand::{Rng as RandRng, SeedableRng, rngs::SmallRng},
};
use probmodels_rs::{
    Matrix, Rng,
    gp::{self, predict_all},
    models::{Radon, Schools},
    nuts::{Target, diagnose},
};
use statrs::distribution::Normal;
use std::{collections::HashMap, error::Error, thread, time::Instant};

const FOLDER: &str = "../python/for_rust";

type Result<T> = std::result::Result<T, Box<dyn Error + Send + Sync>>;

fn clock<T>(f: impl FnOnce() -> T) -> (T, f64) {
    let start = Instant::now();
    let result = f();
    (result, start.elapsed().as_secs_f64())
}

type Kriging = GaussianProcess<f64, ConstantMean, Matern52Corr>;

/// Lets nuts-rs see a target of probmodels-rs.
struct Density<'a, T>(&'a T);

#[derive(Debug, thiserror::Error)]
enum Never {}

impl LogpError for Never {
    fn is_recoverable(&self) -> bool {
        false
    }
}

impl<T: Target> HasDims for Density<'_, T> {
    fn dim_sizes(&self) -> HashMap<String, u64> {
        HashMap::from([("unconstrained_parameter".into(), self.0.size() as u64)])
    }
}

impl<T: Target> CpuLogpFunc for Density<'_, T> {
    type LogpError = Never;
    type FlowParameters = ();
    type ExpandedVector = Vec<f64>;

    fn dim(&self) -> usize {
        self.0.size()
    }

    fn logp(&mut self, x: &[f64], gradient: &mut [f64]) -> std::result::Result<f64, Never> {
        Ok(self.0.height(x, gradient))
    }

    fn expand_vector<R: RandRng + ?Sized>(
        &mut self,
        _: &mut R,
        x: &[f64],
    ) -> std::result::Result<Vec<f64>, CpuMathError> {
        Ok(x.to_vec())
    }
}

/// The draws of one chain, the paths that broke off, and the gradients per draw.
struct Run {
    draws: Vec<Vec<f64>>,
    broken: usize,
    gradients: f64,
}

/// Four chains of nuts-rs on two threads.
fn sample<T: Target>(target: &T, draws: usize, walnuts: bool) -> Result<Vec<Run>> {
    let run = move |chain: u64| -> Result<Run> {
        let settings = DiagNutsSettings {
            num_tune: 1_000,
            num_draws: draws as u64,
            walnuts: walnuts.then(WalnutsOptions::default),
            ..Default::default()
        };
        let mut rng = SmallRng::seed_from_u64(chain);
        let math = CpuMath::new(Density(target));
        let mut sampler = settings.new_chain(chain, math, &mut rng)?;
        let mut start = Rng(chain);
        let start: Vec<f64> = (0..target.size()).map(|_| 0.1 * start.normal()).collect();
        sampler.set_position(&start)?;
        for _ in 0..1_000 {
            sampler.draw()?;
        }
        let (mut kept, mut broken, mut gradients) = (vec![], 0, 0);
        for _ in 0..draws {
            let (x, progress) = sampler.draw()?;
            kept.push(x.to_vec());
            broken += usize::from(progress.diverging);
            gradients += progress.num_gradients;
        }
        Ok(Run {
            draws: kept,
            broken,
            gradients: gradients as f64 / draws as f64,
        })
    };
    thread::scope(|scope| {
        let pairs = [0, 2].map(|c| scope.spawn(move || [run(c), run(c + 1)]));
        let runs = pairs.into_iter().flat_map(|p| p.join().expect("no panic"));
        runs.collect()
    })
}

/// Eight schools with x = (effect_1, ..., effect_8, mu, log tau).
struct Centred(Matrix);

impl Target for Centred {
    fn size(&self) -> usize {
        10
    }

    fn height(&self, x: &[f64], gradient: &mut [f64]) -> f64 {
        let (mu, tau2) = (x[8], (2.0 * x[9]).exp());
        let ratio = tau2 / 25.0;
        let (mut height, mut pulls, mut by_tau) = (0.0, 0.0, 0.0);
        for (j, row) in self.0.iter().enumerate() {
            let data = (row[0] - x[j]) / (row[1] * row[1]);
            let prior = (x[j] - mu) / tau2;
            height -= 0.5 * ((row[0] - x[j]) * data + (x[j] - mu) * prior);
            gradient[j] = data - prior;
            pulls += prior;
            by_tau += (x[j] - mu) * prior;
        }
        gradient[8] = pulls - mu / 25.0;
        gradient[9] = by_tau - 7.0 - 2.0 * ratio / (1.0 + ratio);
        height - mu * mu / 50.0 - ratio.ln_1p() - 7.0 * x[9]
    }
}

fn judge(name: &str, seconds: f64, truth: &[f64], mean: &[f64], sd: &[f64]) {
    let errors = truth.iter().zip(mean).map(|(t, m)| t - m);
    let errors: Vec<f64> = errors.collect();
    let square = errors.iter().map(|e| e * e).sum::<f64>() / errors.len() as f64;
    let inside = errors.iter().zip(sd).filter(|(e, s)| e.abs() < 1.96 * **s);
    println!(
        "time gp {name:12} {seconds:7.2} s   error {:.4}   inside 95%: {:.1}%",
        square.sqrt(),
        100.0 * inside.count() as f64 / errors.len() as f64
    );
}

/// Compares the first entry of a kernel's gradient with finite differences.
fn slopes<K: Kernel>(name: &str, make: impl Fn(f64) -> K) {
    let origin = RowDVector::from_element(1, 0.0);
    print!("  {name:12}");
    for d in [0.0, 0.5, 1.0, 2.0] {
        let there = RowDVector::from_element(1, d);
        let value = |ls: f64| make(ls).kernel(&origin, &there);
        let numeric = (value(1.0 + 1e-6) - value(1.0 - 1e-6)) / 2e-6;
        let stated = make(1.0).gradient(&origin, &there)[0];
        print!("  distance {d}: {stated:7.4} {numeric:7.4}");
    }
    println!();
}

fn main() -> Result<()> {
    let read = |name: &str| Matrix::read_csv(format!("{FOLDER}/{name}.csv"));

    println!("The radon model with nuts-rs: 4 chains of 1,000 draws");
    let radon = Radon::read(FOLDER)?;
    let (runs, t) = clock(|| sample(&radon, 1_000, false));
    let runs = runs?;
    let (mut worst, mut hat) = (f64::INFINITY, 0.0_f64);
    let values: Vec<Vec<Vec<f64>>> = runs
        .iter()
        .map(|r| r.draws.iter().map(|x| radon.readable(x)).collect())
        .collect();
    for j in 0..90 {
        let one = values.iter().map(|c| c.iter().map(|v| v[j]).collect());
        let (r_hat, worth) = diagnose(&one.collect::<Vec<Vec<f64>>>());
        (worst, hat) = (worst.min(worth), hat.max(r_hat));
    }
    let gradients = runs.iter().map(|r| r.gradients).sum::<f64>() / 4.0;
    println!(
        "time nuts {t:.3} s   effective draws {worst:.0}, {:.0} per second, R-hat {hat:.3}",
        worst / t
    );
    println!("{gradients:.1} gradients per draw");

    println!("\nEight schools, 4 chains of 10,000 draws: the logarithm of the spread");
    println!("reference: mean 0.81, 5.0% below log 0.26");
    let table = read("schools")?;
    let (centred, schools) = (Centred(table.clone()), Schools(table));
    for (name, walnuts, centre) in [
        ("NUTS, centred", false, true),
        ("WALNUTS, centred", true, true),
        ("NUTS, not centred", false, false),
        ("WALNUTS, not centred", true, false),
    ] {
        let runs = if centre {
            sample(&centred, 10_000, walnuts)?
        } else {
            sample(&schools, 10_000, walnuts)?
        };
        let chains = runs.iter().map(|r| r.draws.iter().map(|x| x[9]).collect());
        let chains: Vec<Vec<f64>> = chains.collect();
        let (r_hat, worth) = diagnose(&chains);
        let all = chains.concat();
        let below = all.iter().filter(|&&t| t < 0.26_f64.ln()).count() as f64;
        println!(
            "{name:21} {:4} paths broke off, {:5.1} gradients, mean {:.2}, {:.1}% below, \
             R-hat {r_hat:.3}, effective draws {worth:.0}",
            runs.iter().map(|r| r.broken).sum::<usize>(),
            runs.iter().map(|r| r.gradients).sum::<f64>() / 4.0,
            all.iter().sum::<f64>() / all.len() as f64,
            100.0 * below / all.len() as f64,
        );
    }

    println!("\nGaussian processes: 300 samples of concrete, 730 others");
    let (table, new) = (read("concrete")?, read("concrete_new")?);
    let y: Vec<f64> = table.column(0).collect();
    let x = Matrix::new(table.iter().flat_map(|r| r[1..].to_vec()).collect(), 8);
    let truth = read("concrete_truth")?.data;
    let start = [0.0, 0.1_f64.ln(), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0];
    let (ours, t) = clock(|| {
        let (settings, _) = gp::fit(&x, &y, &start, 2).expect("positive definite");
        predict_all(&gp::Gp::new(&x, &y, &settings, 2).expect("known"), &new, 2)
    });
    let (mean, sd): (Vec<f64>, Vec<f64>) = ours.into_iter().unzip();
    judge("ours", t, &truth, &mean, &sd);

    let array = |m: &Matrix| Array2::from_shape_vec((m.rows(), m.cols), m.data.clone());
    let (x2, new2) = (array(&x)?, array(&new)?);
    let data = linfa::Dataset::new(x2, Array1::from(y.clone()));
    let (model, t) = clock(|| {
        Kriging::params(ConstantMean::default(), Matern52Corr::default())
            .noise_ratio(ParamTuning::default())
            .fit(&data)
    });
    let model = model?;
    let mean = model.predict(&new2)?.to_vec();
    let variance = model.predict_var(&new2)?;
    let noise = model.noise_variance();
    let sd: Vec<f64> = variance.iter().map(|v| (v + noise).sqrt()).collect();
    judge("egobox-gp", t, &truth, &mean, &sd);

    let rows = |m: &Matrix| m.iter().map(<[f64]>::to_vec).collect::<Vec<_>>();
    let start = || Friedrich::builder(rows(&x), y.clone()).set_noise(0.3);
    let report = |name: &str, predicted: (Vec<f64>, Vec<f64>), noise: f64, t: f64| {
        let sd = predicted.1.iter().map(|v| (v + noise * noise).sqrt());
        judge(name, t, &truth, &predicted.0, &sd.collect::<Vec<f64>>());
    };
    println!("friedrich, one length scale for all features, from length scale 3 and noise 0.3:");
    let (m, t) = clock(|| start().set_kernel(Matern2::new(3.0, 1.0)).train());
    report(
        "as started",
        m.predict_mean_variance(&rows(&new)),
        m.noise,
        t,
    );
    let (m, t) = clock(|| {
        start()
            .set_kernel(Matern2::new(3.0, 1.0))
            .fit_kernel()
            .train()
    });
    report(
        "Matern 5/2",
        m.predict_mean_variance(&rows(&new)),
        m.noise,
        t,
    );
    println!(
        "  fitted length scale {:.0}, noise {:.3}",
        m.kernel.ls, m.noise
    );
    let (m, t) = clock(|| {
        start()
            .set_kernel(SquaredExp::new(3.0, 1.0))
            .fit_kernel()
            .train()
    });
    report(
        "squared exp.",
        m.predict_mean_variance(&rows(&new)),
        m.noise,
        t,
    );
    println!(
        "  fitted length scale {:.3}, noise {:.3}",
        m.kernel.ls, m.noise
    );

    println!("\nfriedrich's kernels: the stated slope in the length scale at 1, and the true one");
    slopes("squared exp.", |ls| SquaredExp::new(ls, 1.0));
    slopes("exponential", |ls| Exponential::new(ls, 1.0));
    slopes("Matern 3/2", |ls| Matern1::new(ls, 1.0));
    slopes("Matern 5/2", |ls| Matern2::new(ls, 1.0));

    println!("\nThe geyser with bio");
    let g = read("geyser_model")?;
    let normals = g.iter().map(|r| Normal::new(r[3], r[4]));
    let normals: std::result::Result<Vec<Normal>, _> = normals.collect();
    let tiny = |p: f64| p.max(1e-300);
    let moves = ndarray17::Array2::from_shape_fn((2, 2), |(i, j)| tiny(g.row(i)[1 + j]));
    let begin = ndarray17::Array1::from_shape_fn(2, |i| tiny(g.row(i)[0]));
    let model = GaussianModel::with_float(&moves, normals?, &begin)?;
    let x = read("geyser")?.data;
    let (path, _) = hmm::viterbi(&model, &x);
    let known = read("geyser_states")?;
    let wrong = path
        .iter()
        .zip(known.column(2))
        .filter(|(a, b)| a.0 as f64 != *b);
    let (_, total) = hmm::forward(&model, &x);
    println!(
        "  log-likelihood {:.3}, states that differ {}",
        *total,
        wrong.count()
    );
    let long: Vec<f64> = x.iter().copied().cycle().take(1_000_000).collect();
    let (_, a) = clock(|| hmm::forward(&model, &long));
    let (_, b) = clock(|| hmm::viterbi(&model, &long));
    println!("time bio  2 states, 1,000,000 steps: filter {a:.3} s, path {b:.3} s");
    Ok(())
}
