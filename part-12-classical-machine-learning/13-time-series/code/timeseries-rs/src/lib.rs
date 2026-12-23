//! Forecasting without dependencies: exponential smoothing, the Theta method, seasonal
//! ARIMA models and linear state-space models, each fitted to its one-step errors.

use std::{
    fs, io,
    path::Path,
    sync::atomic::{AtomicUsize, Ordering},
    thread,
};

pub mod arima;
pub mod ets;
pub mod kalman;
pub mod series;
pub mod theta;

/// What was known, and what came next.
#[derive(Clone, Debug)]
pub struct Series {
    pub past: Vec<f64>,
    pub future: Vec<f64>,
}

impl Series {
    /// Reads one series per line: numbers separated by commas, and a bar before the future.
    pub fn read(path: impl AsRef<Path>) -> io::Result<Vec<Self>> {
        let numbers = |part: &str| part.split(',').map(str::parse).collect::<Result<_, _>>();
        let line = |line: &str| {
            let (past, future) = line.split_once('|').unwrap_or((line, "NaN"));
            let (past, future) = (numbers(past), numbers(future));
            Ok(Self {
                past: past.map_err(io::Error::other)?,
                future: future.map_err(io::Error::other)?,
            })
        };
        fs::read_to_string(path)?.lines().map(line).collect()
    }
}

/// The mean absolute error, in units of the steps from one season to the next in the past.
pub fn mase(truth: &[f64], forecast: &[f64], past: &[f64], season: usize) -> f64 {
    let steps = past.iter().zip(&past[season..]).map(|(a, b)| (b - a).abs());
    let scale = steps.sum::<f64>() / (past.len() - season) as f64;
    let gaps = truth.iter().zip(forecast).map(|(t, f)| (t - f).abs());
    gaps.sum::<f64>() / truth.len() as f64 / scale
}

/// The error in percent of the mean of truth and forecast.
pub fn smape(truth: &[f64], forecast: &[f64]) -> f64 {
    let gaps = truth.iter().zip(forecast);
    let gaps = gaps.map(|(t, f)| 200.0 * (t - f).abs() / (t.abs() + f.abs()));
    gaps.sum::<f64>() / truth.len() as f64
}

/// Applies `f` to every item. Each thread takes the next item as soon as it is free.
pub fn on_threads<T: Sync, R: Send>(
    items: &[T],
    threads: usize,
    f: impl Fn(&T) -> R + Sync,
) -> Vec<R> {
    let next = AtomicUsize::new(0);
    let work = || {
        let mut done = Vec::new();
        while let Some((i, item)) = {
            let i = next.fetch_add(1, Ordering::Relaxed);
            items.get(i).map(|item| (i, item))
        } {
            done.push((i, f(item)));
        }
        done
    };
    let mut all = thread::scope(|scope| {
        let workers: Vec<_> = (0..threads).map(|_| scope.spawn(work)).collect();
        let parts = workers
            .into_iter()
            .map(|w| w.join().expect("a worker failed"));
        parts.flatten().collect::<Vec<_>>()
    });
    all.sort_by_key(|&(i, _)| i);
    all.into_iter().map(|(_, result)| result).collect()
}

/// Minimizes a function of a few variables by moving a simplex of points (Nelder and Mead,
/// 1965). Starts again around the best point as long as that helps.
pub fn minimize(f: impl Fn(&[f64]) -> f64, start: &[f64], size: f64) -> (Vec<f64>, f64) {
    type Point = (Vec<f64>, f64);
    let n = start.len();
    let at = |x: Vec<f64>| -> Point {
        let y = f(&x);
        (x, y)
    };
    let mut best = at(start.to_vec());
    if n == 0 {
        return best;
    }
    loop {
        let mut simplex = vec![best.clone()];
        simplex.extend((0..n).map(|i| {
            let mut x = best.0.clone();
            x[i] += size;
            at(x)
        }));
        for _ in 0..200 * n {
            simplex.sort_by(|a, b| a.1.total_cmp(&b.1));
            if simplex[n].1 - simplex[0].1 < 1e-9 {
                break;
            }
            let center: Vec<f64> = (0..n)
                .map(|j| simplex[..n].iter().map(|p| p.0[j]).sum::<f64>() / n as f64)
                .collect();
            // the worst point, moved along the line through the centre of the others
            let moved = |t: f64| {
                let line = center.iter().zip(&simplex[n].0);
                at(line.map(|(c, w)| c + t * (w - c)).collect())
            };
            let mut new = moved(-1.0);
            if new.1 < simplex[0].1 {
                let far = moved(-2.0);
                if far.1 < new.1 {
                    new = far;
                }
            } else if new.1 >= simplex[n - 1].1 {
                new = moved(if new.1 < simplex[n].1 { -0.5 } else { 0.5 });
            }
            if new.1 < simplex[n].1 {
                simplex[n] = new;
            } else {
                let first = simplex[0].0.clone();
                for point in &mut simplex[1..] {
                    let half = point.0.iter().zip(&first).map(|(x, b)| (x + b) / 2.0);
                    *point = at(half.collect());
                }
            }
        }
        simplex.sort_by(|a, b| a.1.total_cmp(&b.1));
        let gain = best.1 - simplex[0].1;
        best = simplex.swap_remove(0);
        if gain.is_nan() || gain < 1e-7 {
            return best;
        }
    }
}
