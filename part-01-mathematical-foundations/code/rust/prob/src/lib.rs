//! Chapter 1.7: random numbers from scratch.
//!
//! A xoshiro256** generator seeded through SplitMix64, samplers built on it (uniform,
//! normal, exponential, Poisson, and categorical by binary search or by the alias
//! method), and Welford's numerically stable running mean and variance, which can be
//! merged across workers.

use std::fmt;

/// SplitMix64: turns one 64-bit seed into a stream of well-mixed words (used to seed xoshiro).
fn splitmix64(state: &mut u64) -> u64 {
    *state = state.wrapping_add(0x9E37_79B9_7F4A_7C15);
    let mut z = *state;
    z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    z ^ (z >> 31)
}

/// xoshiro256** (Blackman and Vigna): fast, statistically strong, not cryptographic.
#[derive(Clone, Debug)]
pub struct Rng {
    s: [u64; 4],
}

impl Rng {
    pub fn seed(seed: u64) -> Self {
        let mut sm = seed;
        Rng {
            s: [
                splitmix64(&mut sm),
                splitmix64(&mut sm),
                splitmix64(&mut sm),
                splitmix64(&mut sm),
            ],
        }
    }

    /// A new generator seeded from this one, for handing to another worker. Overlap between the
    /// two streams is astronomically unlikely but not guaranteed; xoshiro's jump function would be.
    pub fn fork(&mut self) -> Self {
        Rng::seed(self.next_u64())
    }

    pub fn next_u64(&mut self) -> u64 {
        let result = self.s[1].wrapping_mul(5).rotate_left(7).wrapping_mul(9);
        let t = self.s[1] << 17;
        self.s[2] ^= self.s[0];
        self.s[3] ^= self.s[1];
        self.s[1] ^= self.s[2];
        self.s[0] ^= self.s[3];
        self.s[2] ^= t;
        self.s[3] = self.s[3].rotate_left(45);
        result
    }

    /// Uniform on [0, 1), using the top 53 bits (every representable multiple of 2^-53).
    pub fn uniform(&mut self) -> f64 {
        (self.next_u64() >> 11) as f64 * (1.0 / (1u64 << 53) as f64)
    }

    /// Standard normal by the Box-Muller transform.
    pub fn normal(&mut self) -> f64 {
        let u1 = 1.0 - self.uniform(); // in (0, 1], so the logarithm is finite
        let u2 = self.uniform();
        (-2.0 * u1.ln()).sqrt() * (2.0 * std::f64::consts::PI * u2).cos()
    }

    /// Exponential with the given rate, by the inverse CDF.
    pub fn exponential(&mut self, rate: f64) -> f64 {
        -(1.0 - self.uniform()).ln() / rate
    }

    /// Poisson by Knuth's method: count uniforms until their product drops below e^-mean.
    /// Takes about mean + 1 uniforms, so it suits small means.
    pub fn poisson(&mut self, mean: f64) -> u64 {
        let limit = (-mean).exp();
        let mut k = 0;
        let mut product = self.uniform();
        while product > limit {
            k += 1;
            product *= self.uniform();
        }
        k
    }
}

/// Why a list of weights cannot define a distribution.
#[derive(Debug, Clone, PartialEq)]
pub enum WeightError {
    Empty,
    NotFinite(usize),
    Negative(usize),
    ZeroTotal,
}

impl fmt::Display for WeightError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            WeightError::Empty => write!(f, "no weights given"),
            WeightError::NotFinite(i) => write!(f, "weight {i} is not finite"),
            WeightError::Negative(i) => write!(f, "weight {i} is negative"),
            WeightError::ZeroTotal => write!(f, "weights sum to zero"),
        }
    }
}

impl std::error::Error for WeightError {}

fn total_weight(weights: &[f64]) -> Result<f64, WeightError> {
    if weights.is_empty() {
        return Err(WeightError::Empty);
    }
    for (i, &w) in weights.iter().enumerate() {
        if !w.is_finite() {
            return Err(WeightError::NotFinite(i));
        }
        if w < 0.0 {
            return Err(WeightError::Negative(i));
        }
    }
    let total: f64 = weights.iter().sum();
    if total > 0.0 {
        Ok(total)
    } else {
        Err(WeightError::ZeroTotal)
    }
}

/// Categorical sampling by inverse CDF: O(k) setup, O(log k) per draw.
pub struct CumulativeTable {
    cdf: Vec<f64>,
}

impl CumulativeTable {
    pub fn new(weights: &[f64]) -> Result<Self, WeightError> {
        let total = total_weight(weights)?;
        let mut running = 0.0;
        let cdf = weights
            .iter()
            .map(|w| {
                running += w / total;
                running
            })
            .collect();
        Ok(CumulativeTable { cdf })
    }

    pub fn sample(&self, rng: &mut Rng) -> usize {
        let u = rng.uniform();
        self.cdf
            .partition_point(|&c| c <= u)
            .min(self.cdf.len() - 1)
    }
}

/// Categorical sampling by Walker's alias method (Vose's construction): O(k) setup, O(1) per draw.
/// Column i keeps outcome i with probability prob[i] and otherwise gives alias[i].
pub struct AliasTable {
    prob: Vec<f64>,
    alias: Vec<usize>,
}

impl AliasTable {
    pub fn new(weights: &[f64]) -> Result<Self, WeightError> {
        let total = total_weight(weights)?;
        let n = weights.len();
        let mut scaled: Vec<f64> = weights.iter().map(|w| w * n as f64 / total).collect();
        let (mut small, mut large): (Vec<usize>, Vec<usize>) =
            (0..n).partition(|&i| scaled[i] < 1.0);
        let mut prob = vec![1.0; n];
        let mut alias: Vec<usize> = (0..n).collect();
        // Pair one under-full column with one over-full outcome until one list runs out.
        // Anything left over is full up to rounding error and keeps probability 1.
        while let (Some(s), Some(&l)) = (small.pop(), large.last()) {
            prob[s] = scaled[s];
            alias[s] = l;
            scaled[l] -= 1.0 - scaled[s];
            if scaled[l] < 1.0 {
                large.pop();
                small.push(l);
            }
        }
        Ok(AliasTable { prob, alias })
    }

    pub fn sample(&self, rng: &mut Rng) -> usize {
        let n = self.prob.len();
        let u = rng.uniform() * n as f64;
        let i = (u as usize).min(n - 1);
        if u - (i as f64) < self.prob[i] {
            i
        } else {
            self.alias[i]
        }
    }
}

/// Running mean and variance by Welford's update; `merge` combines summaries from separate workers.
#[derive(Clone, Debug, Default)]
pub struct Welford {
    n: u64,
    mean: f64,
    m2: f64,
}

impl Welford {
    pub fn push(&mut self, x: f64) {
        self.n += 1;
        let delta = x - self.mean;
        self.mean += delta / self.n as f64;
        self.m2 += delta * (x - self.mean);
    }

    /// Chan, Golub and LeVeque's pairwise combination of two summaries.
    pub fn merge(&mut self, other: &Welford) {
        if other.n == 0 {
            return;
        }
        let n = self.n + other.n;
        let delta = other.mean - self.mean;
        self.mean += delta * other.n as f64 / n as f64;
        self.m2 += other.m2 + delta * delta * self.n as f64 * other.n as f64 / n as f64;
        self.n = n;
    }

    pub fn count(&self) -> u64 {
        self.n
    }

    pub fn mean(&self) -> f64 {
        self.mean
    }

    /// Variance with divisor n (the population variance of what was seen).
    pub fn variance(&self) -> f64 {
        if self.n == 0 {
            f64::NAN
        } else {
            self.m2 / self.n as f64
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn moments(xs: impl Iterator<Item = f64>) -> (f64, f64) {
        let mut w = Welford::default();
        xs.for_each(|x| w.push(x));
        (w.mean(), w.variance())
    }

    #[test]
    fn uniform_normal_exponential_poisson_moments() {
        let n = 1_000_000;
        let mut rng = Rng::seed(1);
        let (m, v) = moments((0..n).map(|_| rng.uniform()));
        assert!(
            (m - 0.5).abs() < 0.002 && (v - 1.0 / 12.0).abs() < 0.001,
            "uniform {m} {v}"
        );
        let (m, v) = moments((0..n).map(|_| rng.normal()));
        assert!(m.abs() < 0.005 && (v - 1.0).abs() < 0.006, "normal {m} {v}");
        let (m, v) = moments((0..n).map(|_| rng.exponential(2.0)));
        assert!(
            (m - 0.5).abs() < 0.003 && (v - 0.25).abs() < 0.004,
            "exponential {m} {v}"
        );
        let (m, v) = moments((0..n).map(|_| rng.poisson(4.0) as f64));
        assert!(
            (m - 4.0).abs() < 0.01 && (v - 4.0).abs() < 0.03,
            "poisson {m} {v}"
        );
    }

    #[test]
    fn both_categorical_samplers_match_their_weights() {
        let weights = [1.0, 2.0, 3.0, 4.0, 10.0];
        let total: f64 = weights.iter().sum();
        let alias = AliasTable::new(&weights).unwrap();
        let cumulative = CumulativeTable::new(&weights).unwrap();
        let n = 1_000_000;
        let mut rng = Rng::seed(2);
        for sampler in 0..2 {
            let mut counts = [0usize; 5];
            for _ in 0..n {
                let k = if sampler == 0 {
                    alias.sample(&mut rng)
                } else {
                    cumulative.sample(&mut rng)
                };
                counts[k] += 1;
            }
            // Pearson's chi-square statistic with 4 degrees of freedom; its 99.9% quantile is 18.5.
            let chi2: f64 = counts
                .iter()
                .zip(&weights)
                .map(|(&c, &w)| {
                    let expected = n as f64 * w / total;
                    (c as f64 - expected).powi(2) / expected
                })
                .sum();
            assert!(chi2 < 18.5, "sampler {sampler}: chi-square {chi2}");
        }
    }

    #[test]
    fn invalid_weights_are_rejected() {
        assert_eq!(AliasTable::new(&[]).err(), Some(WeightError::Empty));
        assert_eq!(
            AliasTable::new(&[1.0, -1.0]).err(),
            Some(WeightError::Negative(1))
        );
        assert_eq!(
            CumulativeTable::new(&[f64::NAN]).err(),
            Some(WeightError::NotFinite(0))
        );
        assert_eq!(
            CumulativeTable::new(&[0.0, 0.0]).err(),
            Some(WeightError::ZeroTotal)
        );
    }

    #[test]
    fn welford_is_stable_and_merges_exactly() {
        // Values near 1e9 with spread 1: the textbook formula E[x^2] - E[x]^2 loses every digit.
        let xs: Vec<f64> = (0..10_000)
            .map(|i| 1e9 + (i % 100) as f64 / 100.0)
            .collect();
        let exact_mean = xs.iter().sum::<f64>() / xs.len() as f64;
        let exact_var = xs.iter().map(|x| (x - exact_mean).powi(2)).sum::<f64>() / xs.len() as f64;
        let mut whole = Welford::default();
        xs.iter().for_each(|&x| whole.push(x));
        assert!(
            (whole.variance() - exact_var).abs() < 1e-6,
            "{} vs {exact_var}",
            whole.variance()
        );
        let (mut a, mut b) = (Welford::default(), Welford::default());
        xs[..3_000].iter().for_each(|&x| a.push(x));
        xs[3_000..].iter().for_each(|&x| b.push(x));
        a.merge(&b);
        assert_eq!(a.count(), whole.count());
        assert!((a.mean() - whole.mean()).abs() < 1e-6);
        assert!((a.variance() - whole.variance()).abs() < 1e-6);
    }

    #[test]
    fn seeds_are_reproducible_and_forks_differ() {
        let (mut a, mut b) = (Rng::seed(42), Rng::seed(42));
        assert!((0..100).all(|_| a.next_u64() == b.next_u64()));
        let mut child = a.fork();
        assert!((0..100).any(|_| a.next_u64() != child.next_u64()));
    }
}
