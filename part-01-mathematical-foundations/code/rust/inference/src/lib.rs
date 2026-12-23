//! Chapter 1.8: statistical inference from scratch, on top of the `prob` crate's generator.
//!
//! Quantiles, the normal tail probability, a two-proportion z-test, the percentile
//! bootstrap, a permutation test, Beta posteriors (with a Gamma sampler) and a
//! random-walk Metropolis-Hastings sampler.

use std::fmt;

use prob::Rng;

#[derive(Debug, Clone, PartialEq)]
pub enum InferenceError {
    Empty,
    InvalidLevel(f64),
    InvalidParameter(&'static str),
}

impl fmt::Display for InferenceError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            InferenceError::Empty => write!(f, "no data"),
            InferenceError::InvalidLevel(l) => write!(f, "level {l} is not in (0, 1)"),
            InferenceError::InvalidParameter(what) => write!(f, "invalid parameter: {what}"),
        }
    }
}

impl std::error::Error for InferenceError {}

pub fn mean(xs: &[f64]) -> Result<f64, InferenceError> {
    if xs.is_empty() {
        return Err(InferenceError::Empty);
    }
    Ok(xs.iter().sum::<f64>() / xs.len() as f64)
}

/// Quantile by linear interpolation between order statistics (the common "type 7" definition).
pub fn quantile(xs: &[f64], q: f64) -> Result<f64, InferenceError> {
    if xs.is_empty() {
        return Err(InferenceError::Empty);
    }
    if !(0.0..=1.0).contains(&q) {
        return Err(InferenceError::InvalidLevel(q));
    }
    let mut sorted = xs.to_vec();
    sorted.sort_by(f64::total_cmp);
    let pos = q * (sorted.len() - 1) as f64;
    let (lo, frac) = (pos.floor() as usize, pos.fract());
    let hi = (lo + 1).min(sorted.len() - 1);
    Ok(sorted[lo] + frac * (sorted[hi] - sorted[lo]))
}

pub fn median(xs: &[f64]) -> Result<f64, InferenceError> {
    quantile(xs, 0.5)
}

/// Complementary error function (Numerical Recipes' erfcc; relative error below 1.2e-7).
fn erfc(x: f64) -> f64 {
    let z = x.abs();
    let t = 1.0 / (1.0 + 0.5 * z);
    let poly = -z * z - 1.265_512_23
        + t * (1.000_023_68
            + t * (0.374_091_96
                + t * (0.096_784_18
                    + t * (-0.186_288_06
                        + t * (0.278_868_07
                            + t * (-1.135_203_98
                                + t * (1.488_515_87 + t * (-0.822_152_23 + t * 0.170_872_77))))))));
    let r = t * poly.exp();
    if x >= 0.0 { r } else { 2.0 - r }
}

/// Upper tail of the standard normal, P(Z > z).
pub fn normal_sf(z: f64) -> f64 {
    0.5 * erfc(z / std::f64::consts::SQRT_2)
}

/// Two-sided two-proportion z-test with pooled variance: returns (z, p-value).
pub fn two_proportion_z(xa: u64, na: u64, xb: u64, nb: u64) -> Result<(f64, f64), InferenceError> {
    if na == 0 || nb == 0 || xa > na || xb > nb {
        return Err(InferenceError::InvalidParameter("counts"));
    }
    let (pa, pb) = (xa as f64 / na as f64, xb as f64 / nb as f64);
    let pool = (xa + xb) as f64 / (na + nb) as f64;
    let se = (pool * (1.0 - pool) * (1.0 / na as f64 + 1.0 / nb as f64)).sqrt();
    let z = (pb - pa) / se;
    Ok((z, 2.0 * normal_sf(z.abs())))
}

/// One resample with replacement, the same size as the data.
pub fn resample(xs: &[f64], rng: &mut Rng) -> Vec<f64> {
    let n = xs.len();
    (0..n)
        .map(|_| xs[((rng.uniform() * n as f64) as usize).min(n - 1)])
        .collect()
}

/// Percentile bootstrap interval for any statistic.
pub fn bootstrap_ci<F>(
    xs: &[f64],
    stat: F,
    reps: usize,
    level: f64,
    rng: &mut Rng,
) -> Result<(f64, f64), InferenceError>
where
    F: Fn(&[f64]) -> f64,
{
    if xs.is_empty() {
        return Err(InferenceError::Empty);
    }
    if !(level > 0.0 && level < 1.0) {
        return Err(InferenceError::InvalidLevel(level));
    }
    let stats: Vec<f64> = (0..reps).map(|_| stat(&resample(xs, rng))).collect();
    let tail = (1.0 - level) / 2.0;
    Ok((quantile(&stats, tail)?, quantile(&stats, 1.0 - tail)?))
}

/// Two-sided permutation test for a difference in means; the p-value includes the observed split.
pub fn permutation_test(
    a: &[f64],
    b: &[f64],
    perms: usize,
    rng: &mut Rng,
) -> Result<f64, InferenceError> {
    if a.is_empty() || b.is_empty() {
        return Err(InferenceError::Empty);
    }
    let observed = (mean(b)? - mean(a)?).abs();
    let mut pooled: Vec<f64> = a.iter().chain(b).copied().collect();
    let total: f64 = pooled.iter().sum();
    let mut extreme = 0usize;
    for _ in 0..perms {
        // Fisher-Yates: shuffle only the first |a| slots, which is all the split needs.
        for i in 0..a.len() {
            let j = i
                + ((rng.uniform() * (pooled.len() - i) as f64) as usize).min(pooled.len() - i - 1);
            pooled.swap(i, j);
        }
        let sum_a: f64 = pooled[..a.len()].iter().sum();
        let diff = (total - sum_a) / b.len() as f64 - sum_a / a.len() as f64;
        if diff.abs() >= observed - 1e-12 {
            extreme += 1;
        }
    }
    Ok((extreme + 1) as f64 / (perms + 1) as f64)
}

/// Gamma(shape, 1) by Marsaglia and Tsang's method, with the usual boost for shape < 1.
pub fn gamma(rng: &mut Rng, shape: f64) -> f64 {
    if shape < 1.0 {
        let u = 1.0 - rng.uniform();
        return gamma(rng, shape + 1.0) * u.powf(1.0 / shape);
    }
    let d = shape - 1.0 / 3.0;
    let c = 1.0 / (9.0 * d).sqrt();
    loop {
        let x = rng.normal();
        let v = (1.0 + c * x).powi(3);
        if v <= 0.0 {
            continue;
        }
        let u = 1.0 - rng.uniform();
        if u.ln() < 0.5 * x * x + d - d * v + d * v.ln() {
            return d * v;
        }
    }
}

/// A Beta(a, b) belief about a probability, updated by counts.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct BetaPosterior {
    pub a: f64,
    pub b: f64,
}

impl BetaPosterior {
    pub fn new(a: f64, b: f64) -> Result<Self, InferenceError> {
        if a > 0.0 && b > 0.0 {
            Ok(BetaPosterior { a, b })
        } else {
            Err(InferenceError::InvalidParameter("a, b > 0"))
        }
    }

    /// Conjugate update: successes add to a, failures to b.
    pub fn update(self, successes: u64, failures: u64) -> Self {
        BetaPosterior {
            a: self.a + successes as f64,
            b: self.b + failures as f64,
        }
    }

    pub fn mean(&self) -> f64 {
        self.a / (self.a + self.b)
    }

    pub fn sample(&self, rng: &mut Rng) -> f64 {
        let x = gamma(rng, self.a);
        let y = gamma(rng, self.b);
        x / (x + y)
    }
}

/// Monte Carlo estimate of P(theta_B > theta_A) for independent posteriors.
pub fn prob_greater(a: &BetaPosterior, b: &BetaPosterior, draws: usize, rng: &mut Rng) -> f64 {
    (0..draws).filter(|_| b.sample(rng) > a.sample(rng)).count() as f64 / draws as f64
}

/// Random-walk Metropolis-Hastings for a one-dimensional target known up to a constant.
/// Returns the chain (after discarding `burn_in` steps) and the acceptance rate.
pub fn metropolis<F>(
    log_target: F,
    start: f64,
    step: f64,
    steps: usize,
    burn_in: usize,
    rng: &mut Rng,
) -> (Vec<f64>, f64)
where
    F: Fn(f64) -> f64,
{
    let (mut x, mut lx) = (start, log_target(start));
    let mut chain = Vec::with_capacity(steps.saturating_sub(burn_in));
    let mut accepted = 0usize;
    for i in 0..steps {
        let proposal = x + step * rng.normal();
        let lp = log_target(proposal);
        if (1.0 - rng.uniform()).ln() < lp - lx {
            x = proposal;
            lx = lp;
            accepted += 1;
        }
        if i >= burn_in {
            chain.push(x);
        }
    }
    (chain, accepted as f64 / steps as f64)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn quantiles_and_median() {
        let xs = [3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.0, 6.0];
        assert_eq!(median(&xs).unwrap(), 3.5);
        assert_eq!(quantile(&xs, 0.0).unwrap(), 1.0);
        assert_eq!(quantile(&xs, 1.0).unwrap(), 9.0);
        assert!((quantile(&xs, 0.25).unwrap() - 1.75).abs() < 1e-12);
        assert_eq!(median(&[]), Err(InferenceError::Empty));
        assert_eq!(quantile(&xs, 1.5), Err(InferenceError::InvalidLevel(1.5)));
    }

    #[test]
    fn normal_tail_matches_tables() {
        assert!((normal_sf(0.0) - 0.5).abs() < 1e-7);
        assert!((normal_sf(1.959_963_985) - 0.025).abs() < 1e-7);
        assert!((normal_sf(-1.0) - 0.841_344_746).abs() < 1e-7);
        assert!((normal_sf(3.0) - 0.001_349_898).abs() < 1e-8);
    }

    #[test]
    fn bootstrap_interval_has_the_right_width() {
        let mut rng = Rng::seed(11);
        let xs: Vec<f64> = (0..400).map(|_| 10.0 + 2.0 * rng.normal()).collect();
        let (lo, hi) = bootstrap_ci(&xs, |s| mean(s).unwrap(), 4_000, 0.95, &mut rng).unwrap();
        let expected = 2.0 * 1.96 * 2.0 / 20.0; // 2 z sigma / sqrt(n)
        assert!(lo < 10.0 + 0.4 && hi > 10.0 - 0.4, "[{lo}, {hi}]");
        assert!(
            ((hi - lo) / expected - 1.0).abs() < 0.15,
            "width {} vs {expected}",
            hi - lo
        );
    }

    #[test]
    fn permutation_test_separates_null_from_shift() {
        let mut rng = Rng::seed(12);
        let a: Vec<f64> = (0..50).map(|_| rng.normal()).collect();
        let same: Vec<f64> = (0..50).map(|_| rng.normal()).collect();
        let shifted: Vec<f64> = (0..50).map(|_| rng.normal() + 1.0).collect();
        assert!(permutation_test(&a, &same, 5_000, &mut rng).unwrap() > 0.05);
        assert!(permutation_test(&a, &shifted, 5_000, &mut rng).unwrap() < 0.001);
    }

    #[test]
    fn gamma_and_beta_samplers_have_the_right_moments() {
        let mut rng = Rng::seed(13);
        for shape in [0.5, 1.0, 3.7] {
            let xs: Vec<f64> = (0..200_000).map(|_| gamma(&mut rng, shape)).collect();
            let m = mean(&xs).unwrap();
            let v = xs.iter().map(|x| (x - m).powi(2)).sum::<f64>() / xs.len() as f64;
            assert!(
                (m - shape).abs() < 0.02 && (v - shape).abs() < 0.06,
                "shape {shape}: {m} {v}"
            );
        }
        let post = BetaPosterior::new(2.0, 2.0).unwrap().update(7, 3);
        let draws: Vec<f64> = (0..200_000).map(|_| post.sample(&mut rng)).collect();
        assert!((mean(&draws).unwrap() - 9.0 / 14.0).abs() < 0.002);
        assert!(BetaPosterior::new(0.0, 1.0).is_err());
    }

    #[test]
    fn metropolis_recovers_a_beta_posterior() {
        let mut rng = Rng::seed(14);
        let log_target = |t: f64| {
            if t > 0.0 && t < 1.0 {
                8.0 * t.ln() + 4.0 * (1.0 - t).ln()
            } else {
                f64::NEG_INFINITY
            }
        };
        let (chain, acc) = metropolis(log_target, 0.5, 0.15, 100_000, 10_000, &mut rng);
        assert!((mean(&chain).unwrap() - 9.0 / 14.0).abs() < 0.01);
        assert!(acc > 0.3 && acc < 0.9);
    }

    #[test]
    fn z_test_matches_a_hand_calculation() {
        // 481 of 5,000 against 553 of 5,000: pooled rate 0.1034.
        let (z, p) = two_proportion_z(481, 5_000, 553, 5_000).unwrap();
        let se = (0.1034_f64 * 0.8966 * 2.0 / 5_000.0).sqrt();
        assert!((z - 0.0144 / se).abs() < 1e-9);
        assert!((p - 2.0 * normal_sf(z)).abs() < 1e-12);
        assert!(two_proportion_z(6, 5, 1, 5).is_err());
    }
}
