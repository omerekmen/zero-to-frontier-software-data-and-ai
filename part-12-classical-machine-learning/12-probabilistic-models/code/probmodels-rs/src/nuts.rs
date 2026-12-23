//! The No-U-Turn Sampler (Hoffman and Gelman, 2014; Betancourt, 2017), and two numbers
//! that tell whether its chains can be used.

use crate::{Matrix, Rng, dot};
use std::thread;

/// The logarithm of a density up to a constant; writes the gradient into the second slice.
pub trait Target: Sync {
    fn size(&self) -> usize;
    fn height(&self, x: &[f64], gradient: &mut [f64]) -> f64;
}

/// A place on a path, with its momentum and the gradient there.
#[derive(Clone)]
struct Point {
    x: Vec<f64>,
    p: Vec<f64>,
    g: Vec<f64>,
    height: f64,
}

/// A stretch of a path, and one of its points, drawn with the right probability.
struct Path {
    left: Point,
    right: Point,
    chosen: Point,
    log_weight: f64,
    momentum: Vec<f64>,
    goes_on: bool,
    accept: f64,
    steps: usize,
}

/// The draws of one chain after the warm-up, one row per draw.
pub struct Chain {
    pub draws: Matrix,
    pub broken: usize,
    pub gradients: usize,
}

pub struct Sampler<'a, T> {
    target: &'a T,
    rng: Rng,
    /// One squared length scale per direction.
    scale2: Vec<f64>,
    step: f64,
    gradients: usize,
    diverged: bool,
}

fn log_add(a: f64, b: f64) -> f64 {
    let (low, high) = (a.min(b), a.max(b));
    if low == f64::NEG_INFINITY {
        high
    } else {
        high + (low - high).exp().ln_1p()
    }
}

fn sum(a: &[f64], b: &[f64]) -> Vec<f64> {
    a.iter().zip(b).map(|(a, b)| a + b).collect()
}

impl<'a, T: Target> Sampler<'a, T> {
    pub fn new(target: &'a T, seed: u64) -> Self {
        Self {
            target,
            rng: Rng(seed),
            scale2: vec![1.0; target.size()],
            step: 1.0,
            gradients: 0,
            diverged: false,
        }
    }

    /// One leapfrog step: half a push, a slide, half a push.
    fn advance(&mut self, a: &Point, step: f64) -> Point {
        let mut next = a.clone();
        next.p
            .iter_mut()
            .zip(&a.g)
            .for_each(|(p, g)| *p += 0.5 * step * g);
        for ((x, p), s) in next.x.iter_mut().zip(&next.p).zip(&self.scale2) {
            *x += step * s * p;
        }
        next.height = self.target.height(&next.x, &mut next.g);
        self.gradients += 1;
        let push = next.p.iter_mut().zip(&next.g);
        push.for_each(|(p, g)| *p += 0.5 * step * g);
        next
    }

    fn energy(&self, a: &Point) -> f64 {
        let kinetic = a.p.iter().zip(&self.scale2).map(|(p, s)| s * p * p);
        0.5 * kinetic.sum::<f64>() - a.height
    }

    /// False as soon as the path turns back at one of its ends.
    fn ahead(&self, momentum: &[f64], ends: [&Point; 2]) -> bool {
        ends.iter().all(|end| {
            let along = end.p.iter().zip(&self.scale2).zip(momentum);
            along.map(|((p, s), m)| p * s * m).sum::<f64>() > 0.0
        })
    }

    /// The stretch `a` followed by the newer stretch `b`, on the right or on the left.
    fn join(&mut self, a: Path, b: Path, forward: bool, favour_new: bool) -> Path {
        let total = log_add(a.log_weight, b.log_weight);
        let reference = if favour_new { a.log_weight } else { total };
        let take = self.rng.uniform().ln() < b.log_weight - reference;
        let (accept, steps) = (a.accept + b.accept, a.steps + b.steps);
        let both_go_on = a.goes_on && b.goes_on;
        let (first, second, old_is_first) = if forward { (a, b, true) } else { (b, a, false) };
        let momentum = sum(&first.momentum, &second.momentum);
        let goes_on = both_go_on
            && self.ahead(&momentum, [&first.left, &second.right])
            && self.ahead(
                &sum(&first.momentum, &second.left.p),
                [&first.left, &second.left],
            )
            && self.ahead(
                &sum(&second.momentum, &first.right.p),
                [&first.right, &second.right],
            );
        Path {
            chosen: if take == old_is_first {
                second.chosen
            } else {
                first.chosen
            },
            left: first.left,
            right: second.right,
            log_weight: total,
            momentum,
            goes_on,
            accept,
            steps,
        }
    }

    /// 2^depth new points in one direction.
    fn grow(&mut self, end: &Point, depth: usize, forward: bool, start_energy: f64) -> Path {
        if depth == 0 {
            let point = self.advance(end, if forward { self.step } else { -self.step });
            let loss = self.energy(&point) - start_energy;
            let loss = if loss.is_finite() {
                loss
            } else {
                f64::INFINITY
            };
            self.diverged |= loss > 1000.0;
            return Path {
                left: point.clone(),
                right: point.clone(),
                log_weight: -loss,
                momentum: point.p.clone(),
                goes_on: loss <= 1000.0,
                accept: (-loss).exp().min(1.0),
                steps: 1,
                chosen: point,
            };
        }
        let a = self.grow(end, depth - 1, forward, start_energy);
        if !a.goes_on {
            return a;
        }
        let end = if forward { &a.right } else { &a.left };
        let b = self.grow(&end.clone(), depth - 1, forward, start_energy);
        self.join(a, b, forward, false)
    }

    fn start(&mut self, x: &[f64]) -> Point {
        let mut g = vec![0.0; x.len()];
        let height = self.target.height(x, &mut g);
        let scales = self.scale2.iter();
        let p = scales.map(|s| self.rng.normal() / s.sqrt()).collect();
        let x = x.to_vec();
        Point { x, p, g, height }
    }

    /// The next draw, and the mean acceptance probability on the way.
    fn draw(&mut self, x: &[f64]) -> (Vec<f64>, f64) {
        let start = self.start(x);
        let energy = self.energy(&start);
        self.diverged = false;
        let mut path = Path {
            left: start.clone(),
            right: start.clone(),
            log_weight: 0.0,
            momentum: start.p.clone(),
            goes_on: true,
            accept: 0.0,
            steps: 0,
            chosen: start,
        };
        for depth in 0..10 {
            let forward = self.rng.uniform() < 0.5;
            let end = if forward { &path.right } else { &path.left };
            let new = self.grow(&end.clone(), depth, forward, energy);
            if !new.goes_on {
                path.accept += new.accept;
                path.steps += new.steps;
                break;
            }
            path = self.join(path, new, forward, true);
            if !path.goes_on {
                break;
            }
        }
        (path.chosen.x, path.accept / path.steps as f64)
    }

    /// Doubles or halves the step until about every second one is accepted.
    fn first_step(&mut self, x: &[f64]) {
        let start = self.start(x);
        let energy = self.energy(&start);
        let good = |sampler: &mut Self| {
            let next = sampler.advance(&start, sampler.step);
            sampler.energy(&next) - energy < std::f64::consts::LN_2
        };
        let grow = good(self);
        while good(self) == grow {
            self.step *= if grow { 2.0 } else { 0.5 };
        }
    }

    /// Looks for the step size in every round, and for the length scales in all rounds but
    /// the first and the last.
    fn warm_up(&mut self, mut x: Vec<f64>, rounds: &[usize], wanted: f64) -> Vec<f64> {
        for (number, &length) in rounds.iter().enumerate() {
            self.first_step(&x);
            let (centre, mut error, mut log_mean) = ((10.0 * self.step).ln(), 0.0, 0.0);
            let mut seen = vec![(0.0, 0.0); x.len()];
            for i in 1..=length {
                let (next, accept) = self.draw(&x);
                x = next;
                for ((sum, squares), &x) in seen.iter_mut().zip(&x) {
                    *sum += x;
                    *squares += x * x;
                }
                error += (wanted - accept - error) / (i + 10) as f64;
                let log_step = centre - (i as f64).sqrt() / 0.05 * error;
                log_mean += (i as f64).powf(-0.75) * (log_step - log_mean);
                self.step = log_step.exp();
            }
            self.step = log_mean.exp();
            if number > 0 && number + 1 < rounds.len() {
                let n = length as f64;
                for (scale2, (sum, squares)) in self.scale2.iter_mut().zip(&seen) {
                    let variance = squares / n - (sum / n).powi(2);
                    *scale2 = (n * variance + 5e-3) / (n + 5.0);
                }
            }
        }
        x
    }

    /// The draws after the warm-up, from a start near 0.
    pub fn sample(mut self, draws: usize) -> Chain {
        let size = self.target.size();
        let start = (0..size).map(|_| 0.1 * self.rng.normal()).collect();
        let mut x = self.warm_up(start, &[75, 25, 50, 100, 200, 500, 50], 0.8);
        let (mut kept, mut broken) = (Vec::with_capacity(draws * size), 0);
        self.gradients = 0;
        for _ in 0..draws {
            x = self.draw(&x).0;
            kept.extend_from_slice(&x);
            broken += usize::from(self.diverged);
        }
        Chain {
            draws: Matrix::new(kept, size),
            broken,
            gradients: self.gradients,
        }
    }
}

/// Four chains on two threads.
pub fn four_chains<T: Target>(target: &T, draws: usize, seed: u64) -> Vec<Chain> {
    let run = move |c: u64| Sampler::new(target, 1_000 * seed + c).sample(draws);
    thread::scope(|scope| {
        let pairs = [0, 2].map(|c| scope.spawn(move || [run(c), run(c + 1)]));
        let chains = pairs.into_iter().flat_map(|p| p.join().expect("no panic"));
        chains.collect()
    })
}

/// R-hat and the effective sample size of one number, from its values in several chains.
/// Every chain is cut into two halves first.
pub fn diagnose(chains: &[Vec<f64>]) -> (f64, f64) {
    let half = chains[0].len() / 2;
    let parts = chains
        .iter()
        .flat_map(|c| [&c[..half], &c[c.len() - half..]]);
    let parts: Vec<Vec<f64>> = parts
        .map(|part| {
            let mean = part.iter().sum::<f64>() / half as f64;
            let mut centred: Vec<f64> = part.iter().map(|x| x - mean).collect();
            centred.push(mean);
            centred
        })
        .collect();
    let (m, n) = (parts.len() as f64, half as f64);
    let grand = parts.iter().map(|p| p[half]).sum::<f64>() / m;
    let gaps = parts.iter().map(|p| (p[half] - grand).powi(2));
    let between = gaps.sum::<f64>() / (m - 1.0);
    let covariance = |lag: usize| {
        let sums = parts.iter().map(|p| dot(&p[..half - lag], &p[lag..half]));
        sums.sum::<f64>() / (m * n)
    };
    let within = covariance(0) * n / (n - 1.0);
    let total = covariance(0) + between;
    let rho = |lag: usize| 1.0 - (within - covariance(lag)) / total;
    let (mut tau, mut last) = (-1.0, f64::INFINITY);
    for pair in 0..half / 2 {
        let first = if pair == 0 { 1.0 } else { rho(2 * pair) };
        let sum = first + rho(2 * pair + 1);
        if sum < 0.0 {
            tau += first.max(0.0);
            break;
        }
        last = sum.min(last); // Geyer's rule: positive and falling
        tau += 2.0 * last;
    }
    let draws = m * n;
    let r_hat = (total / within).sqrt();
    (r_hat, draws / tau.max(1.0 / draws.log10()))
}
