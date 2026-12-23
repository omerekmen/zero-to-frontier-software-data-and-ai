//! Hidden Markov models: filtering, smoothing, the most probable path, and fitting with
//! normal observations. `log_b` holds log p(value t | state k), one row per value.

use crate::Matrix;

/// A hidden chain: the probabilities of the first state, and of moves from row to column.
#[derive(Clone, Debug, PartialEq)]
pub struct Chain {
    pub start: Vec<f64>,
    pub moves: Matrix,
}

/// What all values together say about the states.
#[derive(Clone, Debug)]
pub struct Smoothed {
    pub states: Matrix,
    /// The expected number of moves from every state to every other.
    pub moves: Matrix,
    pub log_likelihood: f64,
}

impl Chain {
    /// The distribution one step later.
    fn step(&self, now: &[f64], next: &mut [f64]) {
        next.fill(0.0);
        for (&p, row) in now.iter().zip(self.moves.iter()) {
            for (n, m) in next.iter_mut().zip(row) {
                *n += p * m;
            }
        }
    }

    /// p(state t | values up to t), and the log-likelihood of all values.
    pub fn forward(&self, log_b: &Matrix) -> (Matrix, f64) {
        let mut filtered = Matrix::zeros(log_b.rows(), log_b.cols);
        let (mut expected, mut total) = (self.start.clone(), 0.0);
        for (t, row) in log_b.iter().enumerate() {
            let top = row.iter().copied().fold(f64::NEG_INFINITY, f64::max);
            let now = filtered.row_mut(t);
            for ((p, e), b) in now.iter_mut().zip(&expected).zip(row) {
                *p = e * (b - top).exp();
            }
            let sum: f64 = now.iter().sum();
            now.iter_mut().for_each(|p| *p /= sum);
            total += sum.ln() + top;
            self.step(filtered.row(t), &mut expected);
        }
        (filtered, total)
    }

    /// p(state t | all values), the expected moves and the log-likelihood.
    pub fn smooth(&self, log_b: &Matrix) -> Smoothed {
        let (mut states, log_likelihood) = self.forward(log_b);
        let k = log_b.cols;
        let (mut moves, mut expected) = (Matrix::zeros(k, k), vec![0.0; k]);
        for t in (1..log_b.rows()).rev() {
            let (past, later) = states.data.split_at_mut(t * k);
            let now = &mut past[(t - 1) * k..];
            self.step(now, &mut expected);
            for (e, &p) in expected.iter_mut().zip(&later[..k]) {
                *e = if *e > 0.0 { p / *e } else { 0.0 };
            }
            for (i, p) in now.iter_mut().enumerate() {
                let mut sum = 0.0;
                let counts = moves.row_mut(i);
                for ((c, m), ratio) in counts.iter_mut().zip(self.moves.row(i)).zip(&expected) {
                    let both = *p * m * ratio;
                    *c += both;
                    sum += both;
                }
                *p = sum;
            }
        }
        Smoothed {
            states,
            moves,
            log_likelihood,
        }
    }

    /// The single most probable sequence of states (Viterbi).
    pub fn best_path(&self, log_b: &Matrix) -> Vec<usize> {
        let k = log_b.cols;
        let log_moves: Vec<f64> = self.moves.data.iter().map(|m| m.ln()).collect();
        let mut score: Vec<f64> = self.start.iter().map(|p| p.ln()).collect();
        let mut back = vec![0; log_b.data.len()];
        for (t, row) in log_b.iter().enumerate() {
            if t > 0 {
                let options = |j: usize| (0..k).map(move |i| (i, i * k + j));
                let best = (0..k).map(|j| {
                    options(j)
                        .map(|(i, m)| (i, score[i] + log_moves[m]))
                        .max_by(|a, b| a.1.total_cmp(&b.1))
                        .expect("at least one state")
                });
                let best: Vec<(usize, f64)> = best.collect();
                for (j, (i, s)) in best.into_iter().enumerate() {
                    (back[t * k + j], score[j]) = (i, s);
                }
            }
            score.iter_mut().zip(row).for_each(|(s, b)| *s += b);
        }
        let last = (0..k).max_by(|&a, &b| score[a].total_cmp(&score[b]));
        let mut path = vec![last.expect("at least one state"); log_b.rows()];
        for t in (1..path.len()).rev() {
            path[t - 1] = back[t * k + path[t]];
        }
        path
    }
}

/// A hidden chain that shows a normal value in every state.
#[derive(Clone, Debug, PartialEq)]
pub struct NormalHmm {
    pub chain: Chain,
    pub mean: Vec<f64>,
    pub sd: Vec<f64>,
}

impl NormalHmm {
    pub fn log_b(&self, x: &[f64]) -> Matrix {
        let half_log = 0.5 * std::f64::consts::TAU.ln();
        let cells = x.iter().flat_map(|x| {
            self.mean.iter().zip(&self.sd).map(move |(m, sd)| {
                let z = (x - m) / sd;
                -0.5 * z * z - sd.ln() - half_log
            })
        });
        Matrix::new(cells.collect(), self.mean.len())
    }

    /// Expectation-maximization (Baum-Welch), until the gain per value is below `tolerance`.
    pub fn fit(mut self, x: &[f64], tolerance: f64) -> (Self, f64) {
        let mut last = f64::NEG_INFINITY;
        loop {
            let s = self.chain.smooth(&self.log_b(x));
            if s.log_likelihood - last < tolerance * x.len() as f64 {
                return (self, s.log_likelihood);
            }
            last = s.log_likelihood;
            for k in 0..self.mean.len() {
                let weight: f64 = s.states.column(k).sum();
                let sum = |f: &dyn Fn(f64) -> f64| -> f64 {
                    s.states.column(k).zip(x).map(|(p, &x)| p * f(x)).sum()
                };
                let mean = sum(&|x| x) / weight;
                self.mean[k] = mean;
                self.sd[k] = (sum(&|x| (x - mean).powi(2)) / weight).sqrt();
                let out: f64 = s.moves.row(k).iter().sum();
                let row = self.chain.moves.row_mut(k).iter_mut();
                row.zip(s.moves.row(k)).for_each(|(m, c)| *m = c / out);
            }
            self.chain.start = s.states.row(0).to_vec();
        }
    }
}
