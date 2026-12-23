//! Ridge, lasso and elastic net from scratch, with no dependencies.
//!
//! One streaming pass over the rows builds the Gram matrix of the centered (and
//! usually standardized) features. Every fit after that works on that p x p summary,
//! so its cost no longer depends on the number of rows. The objective uses glmnet's
//! scaling, the same as scikit-learn's Lasso and ElasticNet:
//!
//!   1/(2n) ||y - b - Xw||^2 + lam * (alpha ||w||_1 + (1 - alpha)/2 ||w||^2)
//!
//! alpha = 0 is ridge, alpha = 1 is the lasso. The intercept b is never penalized.

use std::fmt;

#[derive(Debug, Clone, PartialEq)]
pub enum FitError {
    EmptyData,
    DimensionMismatch {
        expected: usize,
        found: usize,
    },
    /// The feature never varies, so it cannot be standardized.
    ConstantFeature(usize),
    InvalidParameter(&'static str),
    /// G + lam I is not positive definite (lam = 0 with collinear features).
    Singular,
    /// The sweeps hit their limit before the largest weight change fell below `tol`.
    NoConvergence {
        sweeps: usize,
    },
}

impl fmt::Display for FitError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FitError::EmptyData => write!(f, "no rows were added"),
            FitError::DimensionMismatch { expected, found } => {
                write!(f, "expected {expected} values, found {found}")
            }
            FitError::ConstantFeature(j) => write!(f, "feature {j} is constant"),
            FitError::InvalidParameter(msg) => write!(f, "invalid parameter: {msg}"),
            FitError::Singular => write!(f, "the system is singular; use lam > 0"),
            FitError::NoConvergence { sweeps } => write!(f, "no convergence in {sweeps} sweeps"),
        }
    }
}

impl std::error::Error for FitError {}

/// How the features are scaled before the penalty is applied.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Scaling {
    /// Center and divide by the standard deviation: the usual choice.
    Standardize,
    /// Center only: the penalty acts on the weights in the data's own units.
    CenterOnly,
}

/// Accumulates the sums one row at a time. The sums are taken around the first
/// row (a shift), which avoids the cancellation of raw sums when means are large.
pub struct GramBuilder {
    p: usize,
    n: usize,
    shift_x: Vec<f64>,
    shift_y: f64,
    sx: Vec<f64>,
    sy: f64,
    sxx: Vec<f64>, // upper triangle of the p x p matrix, row-major
    sxy: Vec<f64>,
    syy: f64,
    d: Vec<f64>, // scratch for the shifted row, reused so add() never allocates
}

impl GramBuilder {
    pub fn new(p: usize) -> Self {
        GramBuilder {
            p,
            n: 0,
            shift_x: vec![0.0; p],
            shift_y: 0.0,
            sx: vec![0.0; p],
            sy: 0.0,
            sxx: vec![0.0; p * p],
            sxy: vec![0.0; p],
            syy: 0.0,
            d: vec![0.0; p],
        }
    }

    pub fn add(&mut self, x: &[f64], y: f64) -> Result<(), FitError> {
        let p = self.p;
        if x.len() != p {
            return Err(FitError::DimensionMismatch {
                expected: p,
                found: x.len(),
            });
        }
        if self.n == 0 {
            self.shift_x.copy_from_slice(x);
            self.shift_y = y;
        }
        let e = y - self.shift_y;
        for ((d, a), s) in self.d.iter_mut().zip(x).zip(&self.shift_x) {
            *d = a - s;
        }
        let d = &self.d;
        for i in 0..p {
            let di = d[i];
            self.sx[i] += di;
            self.sxy[i] += di * e;
            let row = &mut self.sxx[i * p..(i + 1) * p];
            for j in i..p {
                row[j] += di * d[j];
            }
        }
        self.sy += e;
        self.syy += e * e;
        self.n += 1;
        Ok(())
    }

    pub fn finish(&self, scaling: Scaling) -> Result<Gram, FitError> {
        let (p, n) = (self.p, self.n);
        if n == 0 {
            return Err(FitError::EmptyData);
        }
        let nf = n as f64;
        // Centered sums: C_ij = S_ij - S_i S_j / n (the shift cancels out).
        let cov = |i: usize, j: usize| {
            let (a, b) = if i <= j { (i, j) } else { (j, i) };
            (self.sxx[a * p + b] - self.sx[a] * self.sx[b] / nf) / nf
        };
        let mut scale = vec![1.0; p];
        for (j, s) in scale.iter_mut().enumerate() {
            let var = cov(j, j);
            if var <= 0.0 {
                return Err(FitError::ConstantFeature(j));
            }
            if scaling == Scaling::Standardize {
                *s = var.sqrt();
            }
        }
        let mut g = vec![0.0; p * p];
        for i in 0..p {
            for j in 0..p {
                g[i * p + j] = cov(i, j) / (scale[i] * scale[j]);
            }
            if scaling == Scaling::Standardize {
                g[i * p + i] = 1.0; // exact, not 1 +- rounding
            }
        }
        let c = (0..p)
            .map(|j| (self.sxy[j] - self.sx[j] * self.sy / nf) / nf / scale[j])
            .collect();
        Ok(Gram {
            p,
            n,
            mean: (0..p).map(|j| self.shift_x[j] + self.sx[j] / nf).collect(),
            scale,
            y_mean: self.shift_y + self.sy / nf,
            y_var: (self.syy - self.sy * self.sy / nf) / nf,
            g,
            c,
        })
    }
}

/// Everything a fit needs, in the scaled units: G = X^T X / n and c = X^T y / n.
#[derive(Debug, Clone)]
pub struct Gram {
    pub p: usize,
    pub n: usize,
    pub mean: Vec<f64>,
    pub scale: Vec<f64>,
    pub y_mean: f64,
    pub y_var: f64,
    pub g: Vec<f64>,
    pub c: Vec<f64>,
}

impl Gram {
    /// The smallest lam at which every weight is zero (needs alpha > 0).
    pub fn lambda_max(&self, alpha: f64) -> Result<f64, FitError> {
        if alpha.is_nan() || alpha <= 0.0 || alpha > 1.0 {
            return Err(FitError::InvalidParameter("alpha must be in (0, 1]"));
        }
        Ok(self.c.iter().fold(0.0, |m: f64, v| m.max(v.abs())) / alpha)
    }

    /// The penalized objective at w (scaled units), for checks and tests.
    pub fn objective(&self, w: &[f64], lam: f64, alpha: f64) -> f64 {
        let p = self.p;
        let gw: Vec<f64> = (0..p)
            .map(|i| dot(&self.g[i * p..(i + 1) * p], w))
            .collect();
        let loss = 0.5 * (self.y_var - 2.0 * dot(&self.c, w) + dot(w, &gw));
        let l1: f64 = w.iter().map(|v| v.abs()).sum();
        loss + lam * (alpha * l1 + 0.5 * (1.0 - alpha) * dot(w, w))
    }

    /// Converts scaled weights to a model in the data's own units.
    pub fn to_model(&self, w: &[f64]) -> LinearModel {
        let weights: Vec<f64> = w.iter().zip(&self.scale).map(|(v, s)| v / s).collect();
        let intercept = self.y_mean - dot(&weights, &self.mean);
        LinearModel { intercept, weights }
    }
}

#[derive(Debug, Clone, PartialEq)]
pub struct LinearModel {
    pub intercept: f64,
    pub weights: Vec<f64>,
}

impl LinearModel {
    pub fn predict(&self, x: &[f64]) -> f64 {
        self.intercept + dot(&self.weights, x)
    }
}

pub fn dot(a: &[f64], b: &[f64]) -> f64 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

/// S(z, t) = sign(z) max(|z| - t, 0): the lasso's one-dimensional solution.
pub fn soft_threshold(z: f64, t: f64) -> f64 {
    if z > t {
        z - t
    } else if z < -t {
        z + t
    } else {
        0.0
    }
}

/// Ridge in closed form: solve (G + lam I) w = c by a Cholesky factorization.
pub fn ridge(gram: &Gram, lam: f64) -> Result<Vec<f64>, FitError> {
    if lam.is_nan() || lam < 0.0 {
        return Err(FitError::InvalidParameter("lam must be >= 0"));
    }
    let p = gram.p;
    let mut a = gram.g.clone();
    for j in 0..p {
        a[j * p + j] += lam;
    }
    // In place: the lower triangle of `a` becomes L, with A = L L^T.
    for j in 0..p {
        let d = a[j * p + j] - (0..j).map(|k| a[j * p + k] * a[j * p + k]).sum::<f64>();
        if d <= 1e-12 * (1.0 + gram.g[j * p + j]) {
            return Err(FitError::Singular);
        }
        let ljj = d.sqrt();
        a[j * p + j] = ljj;
        for i in j + 1..p {
            let s = a[i * p + j] - (0..j).map(|k| a[i * p + k] * a[j * p + k]).sum::<f64>();
            a[i * p + j] = s / ljj;
        }
    }
    let mut z = gram.c.clone(); // forward: L z = c
    for i in 0..p {
        z[i] = (z[i] - (0..i).map(|k| a[i * p + k] * z[k]).sum::<f64>()) / a[i * p + i];
    }
    for i in (0..p).rev() {
        // backward: L^T w = z
        z[i] = (z[i] - (i + 1..p).map(|k| a[k * p + i] * z[k]).sum::<f64>()) / a[i * p + i];
    }
    Ok(z)
}

/// Stopping rule for coordinate descent.
#[derive(Debug, Clone, Copy)]
pub struct Solver {
    /// Stop when no weight moved by more than this in a full sweep.
    pub tol: f64,
    pub max_sweeps: usize,
}

impl Default for Solver {
    fn default() -> Self {
        Solver {
            tol: 1e-10,
            max_sweeps: 100_000,
        }
    }
}

/// Elastic net by cyclic coordinate descent on the Gram matrix ("covariance updates").
/// `w` is the starting point (a warm start) and is overwritten with the solution.
/// Returns the number of full sweeps. Each coordinate update costs O(p), whatever n is.
pub fn elastic_net(
    gram: &Gram,
    lam: f64,
    alpha: f64,
    w: &mut [f64],
    solver: Solver,
) -> Result<usize, FitError> {
    let p = gram.p;
    if lam.is_nan() || lam < 0.0 || !(0.0..=1.0).contains(&alpha) {
        return Err(FitError::InvalidParameter(
            "need lam >= 0 and 0 <= alpha <= 1",
        ));
    }
    if w.len() != p {
        return Err(FitError::DimensionMismatch {
            expected: p,
            found: w.len(),
        });
    }
    let (l1, l2) = (lam * alpha, lam * (1.0 - alpha));
    // r = c - G w: the negative gradient of the loss, kept current after every update.
    let mut r: Vec<f64> = (0..p)
        .map(|j| gram.c[j] - dot(&gram.g[j * p..(j + 1) * p], w))
        .collect();
    for sweep in 1..=solver.max_sweeps {
        let mut max_change: f64 = 0.0;
        for j in 0..p {
            let gjj = gram.g[j * p + j];
            let old = w[j];
            let new = soft_threshold(r[j] + gjj * old, l1) / (gjj + l2);
            if new != old {
                let delta = new - old;
                for (rk, gjk) in r.iter_mut().zip(&gram.g[j * p..(j + 1) * p]) {
                    *rk -= gjk * delta; // G is symmetric: row j = column j
                }
                w[j] = new;
                max_change = max_change.max(delta.abs());
            }
        }
        if max_change < solver.tol {
            return Ok(sweep);
        }
    }
    Err(FitError::NoConvergence {
        sweeps: solver.max_sweeps,
    })
}

/// One point of a regularization path.
#[derive(Debug, Clone)]
pub struct PathPoint {
    pub lambda: f64,
    pub weights: Vec<f64>,
    pub sweeps: usize,
}

/// The path on a log grid from lambda_max down to lambda_max * ratio, each fit
/// warm-started from the previous one, as glmnet and scikit-learn do.
pub fn path(
    gram: &Gram,
    alpha: f64,
    n_lambdas: usize,
    ratio: f64,
    solver: Solver,
) -> Result<Vec<PathPoint>, FitError> {
    if n_lambdas < 2 || ratio.is_nan() || ratio <= 0.0 || ratio >= 1.0 {
        return Err(FitError::InvalidParameter(
            "need n_lambdas >= 2 and 0 < ratio < 1",
        ));
    }
    let lam_max = gram.lambda_max(alpha)?;
    let mut w = vec![0.0; gram.p];
    let mut out = Vec::with_capacity(n_lambdas);
    for k in 0..n_lambdas {
        let lambda = lam_max * ratio.powf(k as f64 / (n_lambdas - 1) as f64);
        let sweeps = elastic_net(gram, lambda, alpha, &mut w, solver)?;
        out.push(PathPoint {
            lambda,
            weights: w.clone(),
            sweeps,
        });
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn build(rows: &[Vec<f64>], y: &[f64], scaling: Scaling) -> Gram {
        let mut b = GramBuilder::new(rows[0].len());
        for (x, &t) in rows.iter().zip(y) {
            b.add(x, t).unwrap();
        }
        b.finish(scaling).unwrap()
    }

    fn students() -> Gram {
        let x: Vec<Vec<f64>> = (1..=5).map(|v| vec![v as f64]).collect();
        build(&x, &[2.0, 4.0, 5.0, 4.0, 5.0], Scaling::CenterOnly)
    }

    fn random_problem(n: usize, p: usize) -> Gram {
        let mut s: u64 = 7;
        let mut u = move || {
            s ^= s << 13;
            s ^= s >> 7;
            s ^= s << 17;
            (s >> 11) as f64 / (1u64 << 53) as f64 - 0.5
        };
        let mut rows = Vec::new();
        let mut y = Vec::new();
        for _ in 0..n {
            let z = u();
            let x: Vec<f64> = (0..p)
                .map(|j| if j < 3 { z + 0.3 * u() } else { u() })
                .collect();
            y.push(2.0 * x[0] - x[4] + 0.5 * u());
            rows.push(x);
        }
        build(&rows, &y, Scaling::Standardize)
    }

    #[test]
    fn soft_threshold_shrinks_and_zeroes() {
        assert_eq!(soft_threshold(3.0, 1.0), 2.0);
        assert_eq!(soft_threshold(-3.0, 1.0), -2.0);
        assert_eq!(soft_threshold(0.5, 1.0), 0.0);
    }

    #[test]
    fn worked_example_matches_the_hand_calculation() {
        let g = students();
        let m = g.to_model(&ridge(&g, 2.0).unwrap());
        assert!((m.weights[0] - 0.3).abs() < 1e-12 && (m.intercept - 3.1).abs() < 1e-12);
        let mut w = vec![0.0];
        elastic_net(&g, 0.4, 1.0, &mut w, Solver::default()).unwrap();
        let m = g.to_model(&w);
        assert!((m.weights[0] - 0.4).abs() < 1e-12 && (m.intercept - 2.8).abs() < 1e-12);
        assert!((g.lambda_max(1.0).unwrap() - 1.2).abs() < 1e-12);
    }

    #[test]
    fn everything_is_zero_above_lambda_max() {
        let g = random_problem(200, 8);
        let lm = g.lambda_max(1.0).unwrap();
        let mut w = vec![0.0; 8];
        elastic_net(&g, lm * 1.0001, 1.0, &mut w, Solver::default()).unwrap();
        assert!(w.iter().all(|&v| v == 0.0));
        elastic_net(&g, lm * 0.99, 1.0, &mut w, Solver::default()).unwrap();
        assert_eq!(w.iter().filter(|&&v| v != 0.0).count(), 1);
    }

    #[test]
    fn lasso_solution_satisfies_the_optimality_conditions() {
        let g = random_problem(300, 12);
        let (lam, p) = (0.05, 12);
        let mut w = vec![0.0; p];
        elastic_net(
            &g,
            lam,
            1.0,
            &mut w,
            Solver {
                tol: 1e-14,
                ..Solver::default()
            },
        )
        .unwrap();
        for j in 0..p {
            let r = g.c[j] - dot(&g.g[j * p..(j + 1) * p], &w);
            if w[j] != 0.0 {
                assert!((r - lam * w[j].signum()).abs() < 1e-10, "active {j}: {r}");
            } else {
                assert!(r.abs() <= lam + 1e-10, "inactive {j}: {r}");
            }
        }
    }

    #[test]
    fn elastic_net_with_alpha_zero_is_ridge() {
        let g = random_problem(150, 6);
        let closed = ridge(&g, 0.3).unwrap();
        let mut w = vec![0.0; 6];
        let solver = Solver {
            tol: 1e-15,
            ..Solver::default()
        };
        elastic_net(&g, 0.3, 0.0, &mut w, solver).unwrap();
        let diff = w
            .iter()
            .zip(&closed)
            .map(|(a, b)| (a - b).abs())
            .fold(0.0, f64::max);
        assert!(diff < 1e-12, "{diff}");
    }

    #[test]
    fn large_means_do_not_destroy_the_variance() {
        // x = 1e9 + i: raw sums of squares would cancel almost every digit.
        let x: Vec<Vec<f64>> = (0..1000).map(|i| vec![1e9 + i as f64]).collect();
        let y: Vec<f64> = (0..1000).map(|i| 2.0 * i as f64).collect();
        let g = build(&x, &y, Scaling::CenterOnly);
        assert!((g.g[0] - (1000.0f64.powi(2) - 1.0) / 12.0).abs() < 1e-6);
        let m = g.to_model(&ridge(&g, 0.0).unwrap());
        assert!((m.weights[0] - 2.0).abs() < 1e-9);
    }

    #[test]
    fn bad_input_is_reported() {
        let mut b = GramBuilder::new(2);
        assert_eq!(
            b.finish(Scaling::Standardize).unwrap_err(),
            FitError::EmptyData
        );
        assert!(matches!(
            b.add(&[1.0], 0.0),
            Err(FitError::DimensionMismatch { .. })
        ));
        b.add(&[1.0, 5.0], 1.0).unwrap();
        b.add(&[2.0, 5.0], 2.0).unwrap();
        assert_eq!(
            b.finish(Scaling::Standardize).unwrap_err(),
            FitError::ConstantFeature(1)
        );
        let g = students();
        assert!(ridge(&g, -1.0).is_err() && g.lambda_max(0.0).is_err());
    }
}
