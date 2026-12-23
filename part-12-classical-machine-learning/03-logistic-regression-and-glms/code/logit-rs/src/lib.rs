//! Generalized linear models by iteratively reweighted least squares (IRLS), with no
//! dependencies. Two families, each with its canonical link:
//!
//!   Logistic: y in {0, 1}, mean = sigmoid(eta), variance mu (1 - mu)
//!   Poisson:  y in {0, 1, 2, ...}, mean = exp(eta), variance mu
//!
//! With a canonical link, Newton's method and Fisher scoring coincide: each step solves
//! (X^T V X + alpha D) step = X^T (y - mu) - alpha D w, where V = diag(variance) and D is
//! the identity without its intercept entry. Each step is one streaming pass over the rows,
//! so memory is O(p^2) whatever the number of rows. The penalty alpha / 2 ||w||^2 (intercept
//! excluded) matches scikit-learn's LogisticRegression(alpha) and linfa-logistic's alpha.

use std::fmt;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Family {
    Logistic,
    Poisson,
}

impl Family {
    /// The inverse link: the mean for a linear predictor eta.
    pub fn mean(self, eta: f64) -> f64 {
        match self {
            Family::Logistic => {
                // exp of a non-positive number only, so it never overflows
                let e = (-eta.abs()).exp();
                if eta >= 0.0 {
                    1.0 / (1.0 + e)
                } else {
                    e / (1.0 + e)
                }
            }
            Family::Poisson => eta.exp(),
        }
    }

    pub fn variance(self, mu: f64) -> f64 {
        match self {
            Family::Logistic => mu * (1.0 - mu),
            Family::Poisson => mu,
        }
    }

    /// The contribution of one row to the deviance, 2 (log L(saturated) - log L(model)).
    pub fn unit_deviance(self, y: f64, eta: f64) -> f64 {
        match self {
            // -2 log L for a 0/1 outcome, written with logaddexp to stay finite
            Family::Logistic => 2.0 * (log1p_exp(eta) - y * eta),
            Family::Poisson => {
                let mu = eta.exp();
                let ylog = if y > 0.0 { y * (y.ln() - eta) } else { 0.0 };
                2.0 * (ylog - (y - mu))
            }
        }
    }

    fn check(self, y: f64) -> bool {
        match self {
            Family::Logistic => y == 0.0 || y == 1.0,
            Family::Poisson => y >= 0.0 && y.is_finite(),
        }
    }

    fn link_of_mean(self, ybar: f64) -> f64 {
        match self {
            Family::Logistic => (ybar / (1.0 - ybar)).ln(),
            Family::Poisson => ybar.ln(),
        }
    }
}

/// log(1 + e^z) without overflow.
fn log1p_exp(z: f64) -> f64 {
    if z > 0.0 {
        z + (-z).exp().ln_1p()
    } else {
        z.exp().ln_1p()
    }
}

#[derive(Debug, Clone, PartialEq)]
pub enum FitError {
    EmptyData,
    DimensionMismatch {
        expected: usize,
        found: usize,
    },
    InvalidParameter(&'static str),
    /// Row `i` has an outcome the family does not allow (or a non-finite feature).
    BadRow(usize),
    /// Every point is fitted perfectly: the classes are separated and, without a
    /// penalty, the maximum-likelihood weights are infinite.
    Separated {
        iterations: usize,
    },
    /// X^T V X + alpha D is not positive definite (collinear features, or saturated fits).
    NotPositiveDefinite,
    NoConvergence {
        iterations: usize,
    },
}

impl fmt::Display for FitError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            FitError::EmptyData => write!(f, "no rows"),
            FitError::DimensionMismatch { expected, found } => {
                write!(f, "expected {expected} values, found {found}")
            }
            FitError::InvalidParameter(msg) => write!(f, "invalid parameter: {msg}"),
            FitError::BadRow(i) => write!(f, "row {i} has an invalid outcome or feature"),
            FitError::Separated { iterations } => write!(
                f,
                "the classes are separated (after {iterations} iterations every point is fitted \
                 perfectly); the weights are infinite without a penalty"
            ),
            FitError::NotPositiveDefinite => write!(f, "the weighted Gram matrix is singular"),
            FitError::NoConvergence { iterations } => {
                write!(f, "no convergence in {iterations} iterations")
            }
        }
    }
}

impl std::error::Error for FitError {}

#[derive(Debug, Clone, Copy)]
pub struct Glm {
    pub family: Family,
    /// L2 penalty strength on the non-intercept weights (0 = maximum likelihood).
    pub alpha: f64,
    /// Stop when no weight moves more than this in one Newton step.
    pub tol: f64,
    pub max_iter: usize,
}

impl Glm {
    pub fn new(family: Family) -> Self {
        Glm {
            family,
            alpha: 0.0,
            tol: 1e-10,
            max_iter: 100,
        }
    }

    pub fn alpha(mut self, alpha: f64) -> Self {
        self.alpha = alpha;
        self
    }
}

#[derive(Debug, Clone)]
pub struct Fit {
    /// Intercept first, then one weight per feature.
    pub weights: Vec<f64>,
    /// Standard errors from the inverse of X^T V X at the solution (meaningful for alpha = 0).
    pub std_errors: Vec<f64>,
    pub deviance: f64,
    pub iterations: usize,
    /// Passes over the data, including the last one at the solution.
    pub passes: usize,
}

impl Fit {
    pub fn linear_predictor(&self, x: &[f64]) -> f64 {
        self.weights[0] + dot(&self.weights[1..], x)
    }
}

pub fn dot(a: &[f64], b: &[f64]) -> f64 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

/// One pass: H = X^T V X (upper triangle), g = X^T (y - mu), and the deviance.
/// x is row-major with p columns; the intercept column of ones is implicit.
fn pass(family: Family, x: &[f64], y: &[f64], p: usize, w: &[f64]) -> (Vec<f64>, Vec<f64>, f64) {
    let q = p + 1;
    let mut h = vec![0.0; q * q];
    let mut g = vec![0.0; q];
    let mut dev = 0.0;
    for (row, &yi) in x.chunks_exact(p).zip(y) {
        let eta = w[0] + dot(&w[1..], row);
        let mu = family.mean(eta);
        let v = family.variance(mu);
        let r = yi - mu;
        dev += family.unit_deviance(yi, eta);
        // intercept row of H and g
        h[0] += v;
        g[0] += r;
        for j in 0..p {
            let vx = v * row[j];
            h[j + 1] += vx; // (0, j + 1)
            g[j + 1] += r * row[j];
            let hrow = &mut h[(j + 1) * q..(j + 2) * q];
            for k in j..p {
                hrow[k + 1] += vx * row[k];
            }
        }
    }
    (h, g, dev)
}

/// Cholesky factorization in place (lower triangle) of a symmetric matrix stored in full,
/// of which only the upper triangle is filled.
fn cholesky(a: &mut [f64], q: usize) -> Result<(), FitError> {
    for i in 0..q {
        for j in 0..i {
            a[i * q + j] = a[j * q + i]; // mirror the upper triangle
        }
    }
    for j in 0..q {
        let d = a[j * q + j] - (0..j).map(|k| a[j * q + k] * a[j * q + k]).sum::<f64>();
        if d.is_nan() || d <= 1e-300 {
            return Err(FitError::NotPositiveDefinite);
        }
        let ljj = d.sqrt();
        a[j * q + j] = ljj;
        for i in j + 1..q {
            let s = a[i * q + j] - (0..j).map(|k| a[i * q + k] * a[j * q + k]).sum::<f64>();
            a[i * q + j] = s / ljj;
        }
    }
    Ok(())
}

/// Solves L L^T x = b, given the factor from `cholesky`.
fn chol_solve(l: &[f64], q: usize, b: &[f64]) -> Vec<f64> {
    let mut z = b.to_vec();
    for i in 0..q {
        z[i] = (z[i] - (0..i).map(|k| l[i * q + k] * z[k]).sum::<f64>()) / l[i * q + i];
    }
    for i in (0..q).rev() {
        z[i] = (z[i] - (i + 1..q).map(|k| l[k * q + i] * z[k]).sum::<f64>()) / l[i * q + i];
    }
    z
}

impl Glm {
    pub fn fit(&self, x: &[f64], y: &[f64], p: usize) -> Result<Fit, FitError> {
        let n = y.len();
        if n == 0 {
            return Err(FitError::EmptyData);
        }
        if x.len() != n * p {
            return Err(FitError::DimensionMismatch {
                expected: n * p,
                found: x.len(),
            });
        }
        if self.alpha.is_nan() || self.alpha < 0.0 || self.tol.is_nan() || self.tol <= 0.0 {
            return Err(FitError::InvalidParameter("need alpha >= 0 and tol > 0"));
        }
        for (i, (row, &yi)) in x.chunks_exact(p).zip(y).enumerate() {
            if !self.family.check(yi) || row.iter().any(|v| !v.is_finite()) {
                return Err(FitError::BadRow(i));
            }
        }
        let q = p + 1;
        let ybar = y.iter().sum::<f64>() / n as f64;
        let mut w = vec![0.0; q];
        if ybar > 0.0 && (self.family == Family::Poisson || ybar < 1.0) {
            w[0] = self.family.link_of_mean(ybar); // start at the intercept-only fit
        }
        let mut passes = 0;
        for iteration in 1..=self.max_iter {
            let (mut h, mut g, dev) = pass(self.family, x, y, p, &w);
            passes += 1;
            if self.alpha == 0.0 && self.family == Family::Logistic && dev < 1e-6 {
                return Err(FitError::Separated {
                    iterations: iteration,
                });
            }
            for j in 1..q {
                h[j * q + j] += self.alpha;
                g[j] -= self.alpha * w[j];
            }
            cholesky(&mut h, q)?;
            let step = chol_solve(&h, q, &g);
            let mut max_step: f64 = 0.0;
            for (wj, sj) in w.iter_mut().zip(&step) {
                *wj += sj;
                max_step = max_step.max(sj.abs());
            }
            if !max_step.is_finite() {
                return Err(FitError::NotPositiveDefinite);
            }
            if max_step < self.tol {
                // One more pass at the solution for the deviance and the standard errors.
                let (mut h, _, deviance) = pass(self.family, x, y, p, &w);
                passes += 1;
                cholesky(&mut h, q)?;
                let std_errors = (0..q)
                    .map(|j| {
                        let mut e = vec![0.0; q];
                        e[j] = 1.0;
                        chol_solve(&h, q, &e)[j].sqrt()
                    })
                    .collect();
                return Ok(Fit {
                    weights: w,
                    std_errors,
                    deviance,
                    iterations: iteration,
                    passes,
                });
            }
        }
        Err(FitError::NoConvergence {
            iterations: self.max_iter,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The worked example: 10 attended (8 passed), 10 did not (4 passed).
    fn revision() -> (Vec<f64>, Vec<f64>) {
        let x: Vec<f64> = (0..20).map(|i| if i < 10 { 1.0 } else { 0.0 }).collect();
        let y = [[1.0; 8].as_slice(), &[0.0; 2], &[1.0; 4], &[0.0; 6]].concat();
        (x, y)
    }

    #[test]
    fn two_by_two_table_gives_the_log_odds_ratio() {
        let (x, y) = revision();
        let fit = Glm::new(Family::Logistic).fit(&x, &y, 1).unwrap();
        assert!((fit.weights[0] - (4.0f64 / 6.0).ln()).abs() < 1e-12);
        assert!((fit.weights[1] - 6.0f64.ln()).abs() < 1e-12);
        let se = (1.0 / 8.0 + 1.0 / 2.0 + 1.0 / 4.0 + 1.0 / 6.0f64).sqrt();
        assert!((fit.std_errors[1] - se).abs() < 1e-10);
    }

    #[test]
    fn first_newton_step_matches_the_hand_calculation() {
        let (x, y) = revision();
        // From w = 0: H = [[5, 2.5], [2.5, 2.5]], g = [2, 3], so the step is (-0.4, 1.6).
        let (mut h, g, _) = pass(Family::Logistic, &x, &y, 1, &[0.0, 0.0]);
        cholesky(&mut h, 2).unwrap();
        let step = chol_solve(&h, 2, &g);
        assert!((step[0] + 0.4).abs() < 1e-12 && (step[1] - 1.6).abs() < 1e-12);
    }

    #[test]
    fn score_is_zero_and_means_match_counts_at_the_solution() {
        let mut state: u64 = 7;
        let mut u = move || {
            state ^= state << 13;
            state ^= state >> 7;
            state ^= state << 17;
            (state >> 11) as f64 / (1u64 << 53) as f64
        };
        let (n, p) = (2000, 3);
        let x: Vec<f64> = (0..n * p).map(|_| u() - 0.5).collect();
        for family in [Family::Logistic, Family::Poisson] {
            let y: Vec<f64> = x
                .chunks_exact(p)
                .map(|r| {
                    let mu = family.mean(0.3 + 2.0 * r[0] - r[1]);
                    match family {
                        Family::Logistic => f64::from(u() < mu),
                        // a crude Poisson draw by inversion
                        Family::Poisson => {
                            let (mut k, mut pk, mut c, t) = (0.0, (-mu).exp(), (-mu).exp(), u());
                            while c < t {
                                k += 1.0;
                                pk *= mu / k;
                                c += pk;
                            }
                            k
                        }
                    }
                })
                .collect();
            let fit = Glm::new(family).fit(&x, &y, p).unwrap();
            let (_, g, _) = pass(family, &x, &y, p, &fit.weights);
            assert!(g.iter().all(|v| v.abs() < 1e-8), "{family:?}: {g:?}");
            let total: f64 = x
                .chunks_exact(p)
                .map(|r| family.mean(fit.linear_predictor(r)))
                .sum();
            assert!((total - y.iter().sum::<f64>()).abs() < 1e-8);
        }
    }

    #[test]
    fn poisson_with_two_groups_gives_the_log_rate_ratio() {
        // Group 0: counts 1, 2, 3 (mean 2); group 1: counts 4, 6, 8 (mean 6).
        let x = [0.0, 0.0, 0.0, 1.0, 1.0, 1.0];
        let y = [1.0, 2.0, 3.0, 4.0, 6.0, 8.0];
        let fit = Glm::new(Family::Poisson).fit(&x, &y, 1).unwrap();
        assert!((fit.weights[0] - 2.0f64.ln()).abs() < 1e-12);
        assert!((fit.weights[1] - 3.0f64.ln()).abs() < 1e-12);
    }

    #[test]
    fn separated_classes_are_reported_and_a_penalty_fixes_them() {
        let x = [-2.0, -1.0, -0.5, 0.5, 1.0, 2.0];
        let y = [0.0, 0.0, 0.0, 1.0, 1.0, 1.0];
        let err = Glm::new(Family::Logistic).fit(&x, &y, 1).unwrap_err();
        assert!(matches!(err, FitError::Separated { .. }), "{err:?}");
        let fit = Glm::new(Family::Logistic)
            .alpha(1.0)
            .fit(&x, &y, 1)
            .unwrap();
        assert!(fit.weights[1].is_finite() && fit.weights[1] > 0.0);
    }

    #[test]
    fn bad_input_is_reported() {
        let glm = Glm::new(Family::Logistic);
        assert_eq!(glm.fit(&[], &[], 2).unwrap_err(), FitError::EmptyData);
        assert_eq!(
            glm.fit(&[1.0, 2.0], &[1.0, 0.0], 2).unwrap_err(),
            FitError::DimensionMismatch {
                expected: 4,
                found: 2
            }
        );
        assert_eq!(
            glm.fit(&[1.0, 2.0], &[1.0, 0.5], 1).unwrap_err(),
            FitError::BadRow(1)
        );
        assert!(matches!(
            Glm::new(Family::Logistic)
                .alpha(-1.0)
                .fit(&[1.0], &[1.0], 1),
            Err(FitError::InvalidParameter(_))
        ));
    }
}
