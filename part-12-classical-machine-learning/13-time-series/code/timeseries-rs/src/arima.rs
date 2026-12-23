//! Seasonal ARIMA models, fitted by exact maximum likelihood.

use crate::{
    minimize,
    series::{difference, extend, levinson},
};

/// The numbers of weights and differences: ordinary (p, d, q), seasonal (sp, sd, sq).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Order {
    pub p: usize,
    pub d: usize,
    pub q: usize,
    pub sp: usize,
    pub sd: usize,
    pub sq: usize,
    pub season: usize,
}

impl Order {
    /// (0, 1, 1) (0, 1, 1), the model of Box and Jenkins for the airline passengers.
    pub fn airline(season: usize) -> Self {
        Self {
            p: 0,
            d: 1,
            q: 1,
            sp: 0,
            sd: 1,
            sq: 1,
            season,
        }
    }
}

#[derive(Clone, Debug)]
pub struct Arima {
    pub order: Order,
    /// Polynomials in the step back by one, with a leading 1 and without the differences.
    pub ar: Vec<f64>,
    pub ma: Vec<f64>,
    pub mean: f64,
    pub sigma2: f64,
    pub log_likelihood: f64,
    past: Vec<f64>,
    shocks: Vec<f64>,
}

/// Any numbers to the weights of a stationary autoregression: they become partial
/// autocorrelations, which only have to lie between -1 and 1 (Monahan, 1984).
fn stable(x: &[f64]) -> Vec<f64> {
    let mut phi = Vec::new();
    for v in x {
        extend(&mut phi, v / v.hypot(1.0));
    }
    phi
}

/// (1 - w1 B^s - w2 B^2s - ...) times the polynomial `with`.
fn times(with: &[f64], weights: &[f64], s: usize) -> Vec<f64> {
    let mut out = vec![0.0; with.len() + weights.len() * s];
    for (i, &c) in with.iter().enumerate() {
        out[i] += c;
        for (j, w) in weights.iter().enumerate() {
            out[i + (j + 1) * s] -= c * w;
        }
    }
    out
}

/// The one-step errors of an ARMA process and their variances in units of the shock's. The
/// state holds what is known about the next r values. A value is seen without noise, so
/// afterwards nothing about it is uncertain, and the covariance only moves up by one.
pub fn errors(y: &[f64], ar: &[f64], ma: &[f64]) -> (Vec<f64>, Vec<f64>) {
    let r = (ar.len() - 1).max(ma.len());
    let phi: Vec<f64> = (1..=r).map(|i| ar.get(i).map_or(0.0, |w| -w)).collect();
    let load: Vec<f64> = (0..r).map(|i| ma.get(i).copied().unwrap_or(0.0)).collect();
    let (mut state, mut cov) = (vec![0.0; r], in_the_long_run(&phi, &load));
    let (mut gaps, mut variances) = (Vec::with_capacity(y.len()), Vec::with_capacity(y.len()));
    let (mut settled, mut first) = (false, vec![0.0; r]);
    for &value in y {
        let (gap, variance) = (value - state[0], cov[0]);
        gaps.push(gap);
        variances.push(variance);
        // once the start is forgotten, the errors are the shocks themselves
        settled = settled
            || (0..r).all(|i| (0..=i).all(|j| (cov[i * r + j] - load[i] * load[j]).abs() < 1e-10));
        first.copy_from_slice(if settled { &load } else { &cov[..r] });
        for i in 0..r {
            let (above, gain) = if i + 1 < r {
                (state[i + 1], first[i + 1] / variance)
            } else {
                (0.0, 0.0)
            };
            state[i] = above + gain * gap + phi[i] * value;
        }
        if !settled {
            for i in 0..r {
                for j in 0..r {
                    let moved = if i + 1 < r && j + 1 < r {
                        cov[(i + 1) * r + j + 1] - first[i + 1] * first[j + 1] / variance
                    } else {
                        0.0
                    };
                    cov[i * r + j] = moved + load[i] * load[j];
                }
            }
        }
    }
    (gaps, variances)
}

/// The covariance of the state before any value was seen: what is left of all earlier
/// shocks. Every round adds as many shocks as all rounds before.
fn in_the_long_run(phi: &[f64], load: &[f64]) -> Vec<f64> {
    let r = phi.len();
    let product = |a: &[f64], b: &[f64], turned: bool| {
        let mut out = vec![0.0; r * r];
        for (row, a) in out.chunks_exact_mut(r).zip(a.chunks_exact(r)) {
            for (l, &w) in a.iter().enumerate().filter(|(_, w)| **w != 0.0) {
                for (j, o) in row.iter_mut().enumerate() {
                    *o += w * if turned { b[j * r + l] } else { b[l * r + j] };
                }
            }
        }
        out
    };
    let mut cov: Vec<f64> = load
        .iter()
        .flat_map(|a| load.iter().map(move |b| a * b))
        .collect();
    let mut step = vec![0.0; r * r];
    for i in 0..r {
        step[i * r] = phi[i];
        if i + 1 < r {
            step[i * r + i + 1] = 1.0;
        }
    }
    for _ in 0..50 {
        // step · cov · stepᵀ, where the second product walks along the rows of step
        let half = product(&step, &cov, false);
        let more = product(&half, &step, true);
        cov.iter_mut().zip(&more).for_each(|(c, m)| *c += m);
        if more.iter().step_by(r + 1).sum::<f64>() < 1e-13 * cov[0] {
            break;
        }
        step = product(&step, &step, false);
    }
    cov
}

impl Arima {
    pub fn fit(y: &[f64], order: Order) -> Self {
        let Order {
            p,
            d,
            q,
            sp,
            sd,
            sq,
            season,
        } = order;
        let mut w = y.to_vec();
        for _ in 0..d {
            w = difference(&w, 1);
        }
        for _ in 0..sd {
            w = difference(&w, season);
        }
        let n = w.len() as f64;
        let free = d + sd == 0; // the mean is a parameter only without differences
        let center = if free { w.iter().sum::<f64>() / n } else { 0.0 };
        w.iter_mut().for_each(|v| *v -= center);
        let spread = (w.iter().map(|v| v * v).sum::<f64>() / n).sqrt();
        let polynomials = |x: &[f64]| {
            let (a, x) = x.split_at(p);
            let (b, x) = x.split_at(sp);
            let (c, x) = x.split_at(q);
            let ar = times(&times(&[1.0], &stable(a), 1), &stable(b), season);
            let ma = times(&times(&[1.0], &stable(c), 1), &stable(&x[..sq]), season);
            (ar, ma)
        };
        let shift = |x: &[f64]| {
            if free {
                x[p + sp + q + sq] * spread
            } else {
                0.0
            }
        };
        let run = |x: &[f64]| {
            let (ar, ma) = polynomials(x);
            let (shift, values) = (shift(x), &w);
            let centred: Vec<f64> = values.iter().map(|v| v - shift).collect();
            errors(&centred, &ar, &ma)
        };
        let sigma2 = |gaps: &[f64], variances: &[f64]| {
            gaps.iter()
                .zip(variances)
                .map(|(g, v)| g * g / v)
                .sum::<f64>()
                / n
        };
        let loss = |x: &[f64]| {
            let (gaps, variances) = run(x);
            let logs: f64 = variances.iter().map(|v| v.ln()).sum();
            0.5 * (logs + n * sigma2(&gaps, &variances).ln())
        };
        let mut start = vec![0.0; p + sp + q + sq + free as usize];
        if p > 0 {
            // the weights that the autocorrelations suggest
            let product = |k: usize| w.iter().zip(&w[k..]).map(|(a, b)| a * b).sum::<f64>();
            let r: Vec<f64> = (0..=p).map(|k| product(k) / product(0)).collect();
            for (s, r) in start.iter_mut().zip(levinson(&r).1) {
                *s = r / (1.0 - r * r).sqrt();
            }
        }
        let (x, least) = minimize(loss, &start, 0.5);
        let (shocks, variances) = run(&x);
        let sigma2 = sigma2(&shocks, &variances);
        let (ar, ma) = polynomials(&x);
        let log_likelihood = -least - 0.5 * n * (std::f64::consts::TAU.ln() + 1.0);
        let mean = center + shift(&x);
        Self {
            order,
            ar,
            ma,
            mean,
            sigma2,
            log_likelihood,
            past: y.to_vec(),
            shocks,
        }
    }

    pub fn aicc(&self) -> f64 {
        let Order {
            p,
            d,
            q,
            sp,
            sd,
            sq,
            season,
        } = self.order;
        let n = (self.past.len() - d - sd * season) as f64;
        let k = (p + q + sp + sq + 1 + (d + sd == 0) as usize) as f64;
        -2.0 * self.log_likelihood + 2.0 * k * n / (n - k - 1.0)
    }

    /// The autoregressive polynomial with the differences.
    fn whole(&self) -> Vec<f64> {
        let mut whole = self.ar.clone();
        for _ in 0..self.order.d {
            whole = times(&whole, &[1.0], 1);
        }
        for _ in 0..self.order.sd {
            whole = times(&whole, &[1.0], self.order.season);
        }
        whole
    }

    /// Mean and standard deviation of the next values.
    pub fn forecast(&self, horizon: usize) -> (Vec<f64>, Vec<f64>) {
        let whole = self.whole();
        let mut y: Vec<f64> = self.past.iter().map(|v| v - self.mean).collect();
        let n = y.len();
        for h in 0..horizon {
            let past = whole[1..].iter().zip(y.iter().rev()).map(|(w, v)| w * v);
            // of the shocks, only those of the past are known
            let shocks = self.ma.iter().skip(h + 1).zip(self.shocks.iter().rev());
            y.push(shocks.map(|(w, e)| w * e).sum::<f64>() - past.sum::<f64>());
        }
        // what a shock does to the values after it
        let mut psi: Vec<f64> = Vec::with_capacity(horizon);
        for j in 0..horizon {
            let known = whole[1..].iter().zip(psi.iter().rev()).map(|(w, v)| w * v);
            psi.push(self.ma.get(j).unwrap_or(&0.0) - known.sum::<f64>());
        }
        let mut total = 0.0;
        let spread = psi.iter().map(|v| {
            total += v * v;
            (self.sigma2 * total).sqrt()
        });
        (
            y[n..].iter().map(|v| v + self.mean).collect(),
            spread.collect(),
        )
    }
}
