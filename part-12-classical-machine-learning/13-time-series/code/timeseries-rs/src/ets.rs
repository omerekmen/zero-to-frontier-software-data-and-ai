//! Exponential smoothing with a level, a trend and a season that add up. The best first
//! state is a least-squares problem, so only up to four weights have to be searched.

use crate::minimize;

/// Which parts the model has. A damped trend fades out with the horizon.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Shape {
    pub trend: bool,
    pub damped: bool,
    /// The length of the season, or 1 for none.
    pub season: usize,
}

/// The shares of an error that move the level, the trend and the season, and the damping.
#[derive(Clone, Copy, Debug, Default)]
pub struct Weights {
    pub alpha: f64,
    pub beta: f64,
    pub gamma: f64,
    pub phi: f64,
}

#[derive(Clone, Debug, Default)]
pub struct State {
    pub level: f64,
    pub trend: f64,
    /// The values of the last season, the oldest at `turn`; empty without a season.
    pub season: Vec<f64>,
    pub turn: usize,
}

impl State {
    pub fn forecast(&self, w: &Weights) -> f64 {
        self.level + w.phi * self.trend + self.season.get(self.turn).unwrap_or(&0.0)
    }

    /// Moves on by one step after an error (0 to look further ahead).
    pub fn update(&mut self, w: &Weights, error: f64) {
        self.trend *= w.phi;
        self.level += self.trend + w.alpha * error;
        self.trend += w.beta * error;
        if let Some(value) = self.season.get_mut(self.turn) {
            *value += w.gamma * error;
            self.turn = (self.turn + 1) % self.season.len();
        }
    }
}

#[derive(Clone, Debug)]
pub struct Smoothing {
    pub shape: Shape,
    pub weights: Weights,
    /// After the last value.
    pub state: State,
    pub sigma2: f64,
    pub aicc: f64,
}

impl Smoothing {
    pub fn forecast(&self, horizon: usize) -> Vec<f64> {
        let mut state = self.state.clone();
        let step = |_| {
            let value = state.forecast(&self.weights);
            state.update(&self.weights, 0.0);
            value
        };
        (0..horizon).map(step).collect()
    }
}

impl Shape {
    /// The number of free values in the first state: the season may add up to anything, so
    /// its last value is fixed at 0.
    fn free(&self) -> usize {
        self.trend as usize + self.season
    }

    fn state(&self, first: &[f64]) -> State {
        let mut season = first[1 + self.trend as usize..].to_vec();
        if self.season > 1 {
            season.push(0.0);
        }
        let trend = if self.trend { first[1] } else { 0.0 };
        State {
            level: first[0],
            trend,
            season,
            turn: 0,
        }
    }

    /// The first state with the smallest squared errors, and their sum.
    fn best_start(&self, w: &Weights, y: &[f64]) -> (Vec<f64>, f64) {
        let k = self.free();
        let mut state = self.state(&vec![0.0; k]);
        // what a first level, trend and season would add to the next forecast
        let (mut level, mut trend, mut season) = (1.0, w.phi, vec![0.0; self.season]);
        season[0] = 1.0;
        let first = 1 + self.trend as usize;
        let mut row = vec![0.0; k];
        let (mut a, mut b, mut squares) = (vec![0.0; k * k], vec![0.0; k], 0.0);
        for &value in y {
            let error = value - state.forecast(w);
            state.update(w, error);
            row[0] = level;
            if self.trend {
                row[1] = trend;
            }
            row[first..].copy_from_slice(&season[..k - first]);
            for (i, &r) in row.iter().enumerate() {
                b[i] += r * error;
                for (a, &s) in a[i * k..=i * k + i].iter_mut().zip(&row) {
                    *a += r * s;
                }
            }
            squares += error * error;
            let mut fades = w.alpha * level + w.beta * trend;
            if self.season > 1 {
                fades += w.gamma * season[self.season - 1];
                season.rotate_right(1);
                season[0] -= fades;
            }
            trend = w.phi * (level + trend - fades);
            level -= fades;
        }
        let x = solve(a, b.clone());
        let explained: f64 = x.iter().zip(&b).map(|(x, b)| x * b).sum();
        (x, squares - explained)
    }

    pub fn fit(self, y: &[f64]) -> Smoothing {
        let used = [true, self.trend, self.season > 1, self.damped];
        let share = |x: f64| (0.5 + x.atan() / std::f64::consts::PI).clamp(1e-4, 0.9999);
        let weights = |x: &[f64]| {
            let mut x = x.iter().map(|&x| share(x));
            let mut next = |used: bool| if used { x.next().unwrap_or(0.0) } else { 0.0 };
            let (alpha, beta, gamma) = (next(used[0]), next(used[1]), next(used[2]));
            let phi = if used[3] {
                0.8 + 0.18 * next(true)
            } else {
                1.0
            };
            Weights {
                alpha,
                beta: alpha * beta,
                gamma: (1.0 - alpha) * gamma,
                phi,
            }
        };
        let n = y.len() as f64;
        let loss = |x: &[f64]| (self.best_start(&weights(x), y).1.max(1e-300) / n).ln();
        let count = used.iter().filter(|&&u| u).count();
        let runs = [-3.0, 0.0].map(|first| minimize(loss, &vec![first; count], 1.0));
        let best = if runs[0].1 <= runs[1].1 {
            &runs[0]
        } else {
            &runs[1]
        };
        let weights = weights(&best.0);
        let mut state = self.state(&self.best_start(&weights, y).0);
        let mut squares = 0.0;
        for value in y {
            let error = value - state.forecast(&weights);
            state.update(&weights, error);
            squares += error * error;
        }
        let k = (count + self.free() + 1) as f64;
        let fit = n * ((std::f64::consts::TAU * squares / n).ln() + 1.0);
        Smoothing {
            shape: self,
            weights,
            state,
            sigma2: squares / (n - k + 1.0).max(1.0),
            aicc: fit + 2.0 * k * n / (n - k - 1.0).max(0.1),
        }
    }
}

/// The shape with the smallest AICc, with and without a season.
pub fn choose(y: &[f64], season: usize) -> Smoothing {
    let seasons = if season > 1 { vec![1, season] } else { vec![1] };
    let fits = seasons.into_iter().flat_map(|season| {
        [(false, false), (true, false), (true, true)].map(|(trend, damped)| {
            Shape {
                trend,
                damped,
                season,
            }
            .fit(y)
        })
    });
    fits.min_by(|a, b| a.aicc.total_cmp(&b.aicc))
        .expect("there are three shapes at least")
}

/// A model for the series itself, or for its logarithm, where effects multiply.
#[derive(Clone, Debug)]
pub struct Automatic {
    pub model: Smoothing,
    pub log: bool,
}

/// The better of the two by AICc. The density of the logarithms has to be divided by the
/// values before it can be compared.
pub fn automatic(y: &[f64], season: usize) -> Automatic {
    let plain = choose(y, season);
    if y.iter().all(|&v| v > 0.0) {
        let logs: Vec<f64> = y.iter().map(|v| v.ln()).collect();
        let model = choose(&logs, season);
        if model.aicc + 2.0 * logs.iter().sum::<f64>() < plain.aicc {
            return Automatic { model, log: true };
        }
    }
    Automatic {
        model: plain,
        log: false,
    }
}

impl Automatic {
    /// The median of the next values.
    pub fn forecast(&self, horizon: usize) -> Vec<f64> {
        let mut out = self.model.forecast(horizon);
        if self.log {
            out.iter_mut().for_each(|v| *v = v.exp());
        }
        out
    }

    /// Takes in one more value without fitting again.
    pub fn update(&mut self, value: f64) {
        let Smoothing { weights, state, .. } = &mut self.model;
        let value = if self.log { value.ln() } else { value };
        state.update(weights, value - state.forecast(weights));
    }
}

/// Solves a x = b for a positive definite matrix, of which the lower half is given, by
/// Cholesky's method. A direction without any information gets the answer 0.
fn solve(mut a: Vec<f64>, mut b: Vec<f64>) -> Vec<f64> {
    let k = b.len();
    for i in 0..k {
        for j in 0..=i {
            let sum: f64 = (0..j).map(|l| a[i * k + l] * a[j * k + l]).sum();
            let rest = a[i * k + j] - sum;
            a[i * k + j] = if i > j {
                rest / a[j * k + j]
            } else if rest > 1e-12 * a[i * k + i] {
                rest.sqrt()
            } else {
                f64::INFINITY
            };
        }
        let known: f64 = (0..i).map(|l| a[i * k + l] * b[l]).sum();
        b[i] = (b[i] - known) / a[i * k + i];
    }
    for i in (0..k).rev() {
        let known: f64 = (i + 1..k).map(|l| a[l * k + i] * b[l]).sum();
        b[i] = (b[i] - known) / a[i * k + i];
    }
    b
}
