//! Tests of the public interface; the reference answers come from python/export_for_rust.py.

use probmodels_rs::{
    Matrix, Rng,
    gp::{self, Gp},
    hmm::{Chain, NormalHmm},
    models::{Radon, Schools},
    net::{Network, Table},
    nuts::{Sampler, Target, diagnose, four_chains},
};

const FOLDER: &str = "../python/for_rust";

fn read(name: &str) -> Matrix {
    Matrix::read_csv(format!("{FOLDER}/{name}.csv")).expect("run python/export_for_rust.py")
}

fn gap(a: impl IntoIterator<Item = f64>, b: impl IntoIterator<Item = f64>) -> f64 {
    let (a, b): (Vec<_>, Vec<_>) = (a.into_iter().collect(), b.into_iter().collect());
    assert_eq!(a.len(), b.len());
    a.iter()
        .zip(&b)
        .map(|(a, b)| (a - b).abs())
        .fold(0.0, f64::max)
}

#[test]
fn a_traffic_peak_explains_the_alarm_away() {
    let table = |names: &[usize], values: &[f64]| Table {
        names: names.to_vec(),
        values: values.to_vec(),
    };
    let alarm = [0.95, 0.05, 0.7, 0.3, 0.1, 0.9, 0.05, 0.95];
    let net = Network {
        sizes: vec![2, 2, 2],
        tables: vec![
            table(&[0], &[0.9, 0.1]),
            table(&[1], &[0.8, 0.2]),
            table(&[0, 1, 2], &alarm),
        ],
    };
    assert!((net.ask(0, &[])[1] - 0.1).abs() < 1e-12);
    assert!((net.ask(0, &[(2, 1)])[1] - 0.091 / 0.181).abs() < 1e-12);
    assert!((net.ask(0, &[(2, 1), (1, 1)])[1] - 0.019 / 0.073).abs() < 1e-12);
}

#[test]
fn networks_match_python() {
    for name in ["asia", "alarm", "hailfinder"] {
        let net = Network::read(format!("{FOLDER}/{name}.txt")).expect("run the export");
        let seen = read(&format!("{name}_seen"));
        let seen: Vec<_> = seen
            .iter()
            .map(|r| (r[0] as usize, r[1] as usize))
            .collect();
        for row in read(&format!("{name}_answers")).iter() {
            assert!((net.ask(row[0] as usize, &seen)[0] - row[1]).abs() < 1e-12);
        }
    }
}

#[test]
fn the_machine_of_the_worked_example() {
    let chain = Chain {
        start: vec![0.75, 0.25],
        moves: Matrix::new(vec![0.9, 0.1, 0.3, 0.7], 2),
    };
    let seen = [0.9, 0.4, 0.1, 0.6, 0.1, 0.6_f64];
    let log_b = Matrix::new(seen.map(f64::ln).to_vec(), 2);
    let s = chain.smooth(&log_b);
    assert!((s.log_likelihood.exp() - 0.0466875).abs() < 1e-12);
    assert!((s.states.row(0)[0] - 0.0273375 / 0.0466875).abs() < 1e-12);
    // the first day was probably fine, and yet the best path starts with a worn machine
    assert_eq!(chain.best_path(&log_b), [1, 1, 1]);
}

#[test]
fn the_geyser_matches_python() {
    let x = read("geyser").data;
    let begin = NormalHmm {
        chain: Chain {
            start: vec![0.5; 2],
            moves: Matrix::new(vec![0.5; 4], 2),
        },
        mean: vec![2.0, 4.0],
        sd: vec![1.0; 2],
    };
    let (model, _) = begin.fit(&x, 1e-9);
    let (answer, states) = (read("geyser_model"), read("geyser_states"));
    assert!(gap(model.mean.clone(), answer.column(3)) < 1e-6);
    assert!(gap(model.sd.clone(), answer.column(4)) < 1e-6);
    let log_b = model.log_b(&x);
    let s = model.chain.smooth(&log_b);
    assert!(gap(s.states.column(0), states.column(0)) < 1e-5);
    let path = model.chain.best_path(&log_b);
    assert_eq!(gap(path.iter().map(|&k| k as f64), states.column(2)), 0.0);
}

#[test]
fn cholesky_gives_the_matrix_back() {
    let (n, mut rng) = (200, Rng(1));
    let x = Matrix::new((0..n * 300).map(|_| rng.normal()).collect(), 300);
    let mut a = Matrix::zeros(n, n);
    for i in 0..n {
        for j in 0..n {
            a.row_mut(i)[j] = probmodels_rs::dot(x.row(i), x.row(j));
        }
    }
    let (mut one, mut three) = (a.clone(), a.clone());
    gp::cholesky(&mut one, 1).expect("positive definite");
    gp::cholesky(&mut three, 3).expect("positive definite");
    for i in 0..n {
        for j in 0..=i {
            let product = probmodels_rs::dot(&one.row(i)[..=j], &one.row(j)[..=j]);
            assert!((product - a.row(i)[j]).abs() < 1e-9);
            assert_eq!(one.row(i)[j], three.row(i)[j]);
        }
    }
}

#[test]
fn the_gaussian_process_matches_python() {
    let (table, settings) = (read("concrete"), read("concrete_settings"));
    let y: Vec<f64> = table.column(0).collect();
    let x = Matrix::new(table.iter().flat_map(|r| r[1..].to_vec()).collect(), 8);
    let best = Gp::new(&x, &y, settings.row(0), 2).expect("positive definite");
    let answers = read("concrete_answers");
    let (mean, sd): (Vec<f64>, Vec<f64>) = best.predict(&read("concrete_new")).into_iter().unzip();
    assert!(gap(mean, answers.column(0)) < 1e-8 && gap(sd, answers.column(1)) < 1e-8);
    let away = Gp::new(&x, &y, settings.row(1), 2).expect("positive definite");
    let ((value, slope), known) = (away.evidence(&y), read("concrete_evidence").data);
    assert!((value - known[1]).abs() < 1e-8);
    assert!(gap(slope, settings.row(2).to_vec()) < 1e-6);
    let start = [0.0, 0.1_f64.ln(), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0];
    let (_, found) = gp::fit(&x, &y, &start, 2).expect("positive definite");
    assert!((found - known[0]).abs() < 1e-3);
}

#[test]
fn gradients_are_slopes() {
    let radon = Radon::read(FOLDER).expect("run python/export_for_rust.py");
    let schools = Schools(read("schools"));
    let targets: [&dyn Target; 2] = [&radon, &schools];
    for target in targets {
        let mut rng = Rng(3);
        let mut x: Vec<f64> = (0..target.size()).map(|_| 0.3 * rng.normal()).collect();
        let (mut slope, mut unused) = (x.clone(), x.clone());
        target.height(&x, &mut slope);
        for (j, s) in slope.iter().enumerate() {
            let here = x[j];
            x[j] = here + 1e-6;
            let up = target.height(&x, &mut unused);
            x[j] = here - 1e-6;
            let down = target.height(&x, &mut unused);
            x[j] = here;
            assert!(((up - down) / 2e-6 - s).abs() < 1e-4);
        }
    }
}

#[test]
fn eight_schools_match_the_reference_posterior() {
    let chains = four_chains(&Schools(read("schools")), 4_000, 1);
    let answers = read("schools_answers");
    for j in 0..11 {
        let value = |x: &[f64]| match j {
            0..8 => x[8] + x[9].exp() * x[j],
            8 => x[8],
            9 => x[9].exp(),
            _ => x[9],
        };
        let values = chains.iter().map(|c| c.draws.iter().map(value).collect());
        let values: Vec<Vec<f64>> = values.collect();
        let (r_hat, worth) = diagnose(&values);
        let all: Vec<f64> = values.concat();
        let mean = all.iter().sum::<f64>() / all.len() as f64;
        let (truth, sd) = (answers.row(0)[j], answers.row(1)[j]);
        assert!(r_hat < 1.01 && worth > 1_000.0, "{j}: {r_hat} {worth}");
        assert!((mean - truth).abs() < 0.06 * sd, "{j}: {mean} {truth}");
    }
}

#[test]
fn the_effective_size_of_correlated_draws() {
    // steps with correlation r are worth (1 - r)/(1 + r) independent draws each
    let mut rng = Rng(5);
    let chains: Vec<Vec<f64>> = (0..4)
        .map(|_| {
            let mut x = rng.normal();
            let next = |_| {
                x = 0.8 * x + 0.6 * rng.normal();
                x
            };
            (0..20_000).map(next).collect()
        })
        .collect();
    let (r_hat, worth) = diagnose(&chains);
    assert!(r_hat < 1.01 && (worth / 80_000.0 - 1.0 / 9.0).abs() < 0.01);
}

struct Slanted;

impl Target for Slanted {
    fn size(&self) -> usize {
        2
    }

    fn height(&self, x: &[f64], gradient: &mut [f64]) -> f64 {
        gradient[0] = (0.9 * x[1] - x[0]) / 0.19;
        gradient[1] = (0.9 * x[0] - x[1]) / 0.19;
        0.5 * (gradient[0] * x[0] + gradient[1] * x[1])
    }
}

#[test]
fn the_sampler_finds_a_correlation() {
    let draws = Sampler::new(&Slanted, 7).sample(20_000).draws;
    let n = draws.rows() as f64;
    let mean = |f: &dyn Fn(&[f64]) -> f64| draws.iter().map(f).sum::<f64>() / n;
    assert!((mean(&|x| x[0] * x[1]) - 0.9).abs() < 0.05);
    assert!((mean(&|x| x[0] * x[0]) - 1.0).abs() < 0.05 && mean(&|x| x[0]).abs() < 0.05);
}
