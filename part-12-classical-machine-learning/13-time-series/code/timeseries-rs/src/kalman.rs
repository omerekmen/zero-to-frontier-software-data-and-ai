//! Linear state-space models with one value per time: the Kalman filter, its likelihood, and
//! a smoother that never inverts a matrix. A missing value (NaN) is a step without an update.

/// value = see · state + noise; next state = step · state + shock.
#[derive(Clone, Debug)]
pub struct Model {
    /// One row for all times, or one row per time.
    pub see: Vec<Vec<f64>>,
    /// Square matrices, stored row by row.
    pub step: Vec<f64>,
    pub shock: Vec<f64>,
    pub noise: f64,
    /// Mean and covariance of the first state.
    pub mean: Vec<f64>,
    pub cov: Vec<f64>,
}

/// The state before each value with its covariance, the error of the forecast (NaN where
/// the value is missing), and the error's variance.
#[derive(Clone, Debug, Default)]
pub struct Filtered {
    pub mean: Vec<f64>,
    pub cov: Vec<f64>,
    pub gap: Vec<f64>,
    pub variance: Vec<f64>,
}

impl Model {
    /// A level that wanders with the variance `shock` under noise.
    pub fn level(noise: f64, shock: f64) -> Self {
        let one = || vec![1.0];
        Self {
            see: vec![one()],
            step: one(),
            shock: vec![shock],
            noise,
            mean: vec![0.0],
            cov: vec![1e9],
        }
    }

    fn see(&self, t: usize) -> &[f64] {
        &self.see[if self.see.len() == 1 { 0 } else { t }]
    }

    /// Calls `each` at every time with the state before the value, its covariance, the error
    /// and the variance of the error. Returns the state after the last step.
    fn walk(
        &self,
        y: &[f64],
        mut each: impl FnMut(&[f64], &[f64], f64, f64),
    ) -> (Vec<f64>, Vec<f64>) {
        let k = self.mean.len();
        let (mut a, mut p) = (self.mean.clone(), self.cov.clone());
        let (mut seen, mut half) = (vec![0.0; k], vec![0.0; k * k]);
        for (t, value) in y.iter().enumerate() {
            let see = self.see(t);
            multiply(&p, see, &mut seen);
            let gap = value - inner(see, &a);
            let variance = inner(see, &seen) + self.noise;
            each(&a, &p, gap, variance);
            if !gap.is_nan() {
                for i in 0..k {
                    a[i] += seen[i] * gap / variance;
                    for j in 0..k {
                        p[i * k + j] -= seen[i] * seen[j] / variance;
                    }
                }
            }
            // step · p · stepᵀ + shock, one row of p · stepᵀ at a time
            for (row, out) in p.chunks_exact(k).zip(half.chunks_exact_mut(k)) {
                multiply(&self.step, row, out);
            }
            p.copy_from_slice(&self.shock);
            for (to, row) in p.chunks_exact_mut(k).zip(self.step.chunks_exact(k)) {
                for (w, from) in row
                    .iter()
                    .zip(half.chunks_exact(k))
                    .filter(|(w, _)| **w != 0.0)
                {
                    to.iter_mut().zip(from).for_each(|(t, f)| *t += w * f);
                }
            }
            multiply(&self.step, &a, &mut seen);
            a.copy_from_slice(&seen);
        }
        (a, p)
    }

    pub fn filter(&self, y: &[f64]) -> Filtered {
        let mut f = Filtered::default();
        self.walk(y, |mean, cov, gap, variance| {
            f.mean.extend(mean);
            f.cov.extend(cov);
            f.gap.push(gap);
            f.variance.push(variance);
        });
        f
    }

    /// The state for the time after the last value, and its covariance.
    pub fn last(&self, y: &[f64]) -> (Vec<f64>, Vec<f64>) {
        self.walk(y, |_, _, _, _| ())
    }

    /// The sum over the one-step forecasts, without the first `skip` values.
    pub fn log_likelihood(&self, y: &[f64], skip: usize) -> f64 {
        let (mut total, mut t) = (0.0, 0);
        self.walk(y, |_, _, gap, variance| {
            if t >= skip && !gap.is_nan() {
                total -= 0.5 * ((std::f64::consts::TAU * variance).ln() + gap * gap / variance);
            }
            t += 1;
        });
        total
    }

    /// Mean and variance of see · state at every time, given all values. Two sums run
    /// backwards: r collects the errors still to come, m how much they tell (Durbin and
    /// Koopman, 2012).
    pub fn smooth(&self, f: &Filtered) -> Vec<(f64, f64)> {
        let (k, n) = (self.mean.len(), f.gap.len());
        let back: Vec<f64> = (0..k * k).map(|i| self.step[i % k * k + i / k]).collect();
        let (mut r, mut m) = (vec![0.0; k], vec![0.0; k * k]);
        let mut out = vec![(0.0, 0.0); n];
        for t in (0..n).rev() {
            // one step back: r = stepᵀ r, m = stepᵀ m step
            r = times(&back, &r, k);
            m = times(&times(&back, &m, k), &self.step, k);
            let (see, cov) = (self.see(t), &f.cov[t * k * k..][..k * k]);
            let seen = times(cov, see, k);
            if !f.gap[t].is_nan() {
                let v = f.variance[t];
                let w = times(&m, &seen, k);
                let (gap, twice) = ((f.gap[t] - inner(&seen, &r)) / v, inner(&seen, &w));
                for i in 0..k {
                    r[i] += see[i] * gap;
                    for j in 0..k {
                        m[i * k + j] += see[i] * see[j] * (1.0 + twice / v) / v
                            - (see[i] * w[j] + w[i] * see[j]) / v;
                    }
                }
            }
            let mean = inner(see, &f.mean[t * k..][..k]) + inner(&seen, &r);
            let variance = inner(see, &seen) - inner(&seen, &times(&m, &seen, k));
            out[t] = (mean, variance);
        }
        out
    }
}

fn inner(a: &[f64], b: &[f64]) -> f64 {
    a.iter().zip(b).map(|(a, b)| a * b).sum()
}

fn multiply(a: &[f64], x: &[f64], out: &mut [f64]) {
    for (o, row) in out.iter_mut().zip(a.chunks_exact(x.len())) {
        *o = inner(row, x);
    }
}

/// a · b for a square matrix a of k rows and a vector or square matrix b.
fn times(a: &[f64], b: &[f64], k: usize) -> Vec<f64> {
    let cols = b.len() / k;
    let mut out = vec![0.0; b.len()];
    for (row, a) in out.chunks_exact_mut(cols).zip(a.chunks_exact(k)) {
        for (w, b) in a
            .iter()
            .zip(b.chunks_exact(cols))
            .filter(|(w, _)| **w != 0.0)
        {
            row.iter_mut().zip(b).for_each(|(o, b)| *o += w * b);
        }
    }
    out
}
