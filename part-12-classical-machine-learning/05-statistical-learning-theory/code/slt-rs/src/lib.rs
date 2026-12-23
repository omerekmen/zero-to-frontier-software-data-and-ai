//! Statistical learning theory, computed: exact suprema over simple classes, Monte Carlo
//! estimates of empirical Rademacher complexity, and the classical generalization bounds.
//! No dependencies.

/// SplitMix64: a small, fast generator with reproducible streams.
pub struct SplitMix64 {
    state: u64,
}

impl SplitMix64 {
    pub fn new(seed: u64) -> Self {
        Self { state: seed }
    }

    pub fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    /// Uniform on [0, 1) with 53 random bits.
    pub fn next_f64(&mut self) -> f64 {
        (self.next_u64() >> 11) as f64 * (1.0 / (1u64 << 53) as f64)
    }

    /// Standard normal by the Box-Muller transform (one of the pair is used).
    pub fn next_gaussian(&mut self) -> f64 {
        let u = 1.0 - self.next_f64();
        let v = self.next_f64();
        (-2.0 * u.ln()).sqrt() * (std::f64::consts::TAU * v).cos()
    }

    /// Fills `signs` with independent Rademacher signs, 64 from each draw.
    pub fn fill_signs(&mut self, signs: &mut [i8]) {
        for chunk in signs.chunks_mut(64) {
            let bits = self.next_u64();
            for (k, s) in chunk.iter_mut().enumerate() {
                *s = if (bits >> k) & 1 == 1 { 1 } else { -1 };
            }
        }
    }
}

/// sup over thresholds of sum_i sigma_i h(x_i), for points sorted along a line.
/// h = +1 at or above the cut and -1 below; with `both_orientations`, also the reverse.
/// A cut after k points gives S - 2 P_k, where P_k is the k-th prefix sum and S the total.
pub fn threshold_sup(signs: &[i8], both_orientations: bool) -> i64 {
    let total: i64 = signs.iter().map(|&s| i64::from(s)).sum();
    let (mut prefix, mut lo, mut hi) = (0i64, 0i64, 0i64);
    for &s in signs {
        prefix += i64::from(s);
        lo = lo.min(prefix);
        hi = hi.max(prefix);
    }
    let one_way = total - 2 * lo;
    if both_orientations {
        one_way.max(2 * hi - total)
    } else {
        one_way
    }
}

/// sup over intervals of sum_i sigma_i h(x_i), for sorted points, h = +1 inside and -1
/// outside (the empty interval included). The sum is 2 (signs inside) - S, so the sup is
/// 2 * (maximum subarray sum, at least 0) - S: Kadane's algorithm in one pass.
pub fn interval_sup(signs: &[i8]) -> i64 {
    let (mut total, mut best, mut run) = (0i64, 0i64, 0i64);
    for &s in signs {
        let s = i64::from(s);
        total += s;
        run = (run + s).max(0);
        best = best.max(run);
    }
    2 * best - total
}

/// sup over linear functions with ||w|| <= 1 of sum_i sigma_i w.x_i = ||sum_i sigma_i x_i||,
/// for `points` stored row by row with `dim` coordinates each.
pub fn linear_sup(signs: &[i8], points: &[f64], dim: usize) -> f64 {
    let mut acc = vec![0.0; dim];
    for (&s, x) in signs.iter().zip(points.chunks_exact(dim)) {
        let s = f64::from(s);
        for (a, &v) in acc.iter_mut().zip(x) {
            *a += s * v;
        }
    }
    acc.iter().map(|a| a * a).sum::<f64>().sqrt()
}

/// A Monte Carlo estimate with its standard error.
#[derive(Debug, Clone, Copy)]
pub struct Estimate {
    pub mean: f64,
    pub std_error: f64,
}

/// Empirical Rademacher complexity (1/n) E_sigma sup_h sum_i sigma_i h(x_i), estimated from
/// `draws` sign vectors; `sup` returns the supremum for one sign vector.
pub fn rademacher<F: FnMut(&[i8]) -> f64>(
    n: usize,
    draws: usize,
    rng: &mut SplitMix64,
    mut sup: F,
) -> Estimate {
    let mut signs = vec![0i8; n];
    let (mut sum, mut sum_sq) = (0.0, 0.0);
    for _ in 0..draws {
        rng.fill_signs(&mut signs);
        let v = sup(&signs) / n as f64;
        sum += v;
        sum_sq += v * v;
    }
    let mean = sum / draws as f64;
    let var = (sum_sq / draws as f64 - mean * mean).max(0.0) * draws as f64 / (draws - 1) as f64;
    Estimate {
        mean,
        std_error: (var / draws as f64).sqrt(),
    }
}

/// Exact empirical Rademacher complexity of a class given by its labelings (+1/-1) of n
/// points, by enumerating all 2^n sign vectors. For small n only.
pub fn rademacher_exact(labelings: &[Vec<i8>]) -> f64 {
    let n = labelings[0].len();
    let mut total = 0i64;
    for mask in 0u32..(1 << n) {
        let best = labelings
            .iter()
            .map(|h| {
                h.iter()
                    .enumerate()
                    .map(|(i, &hi)| {
                        if mask >> i & 1 == 1 {
                            i64::from(hi)
                        } else {
                            -i64::from(hi)
                        }
                    })
                    .sum::<i64>()
            })
            .max()
            .expect("at least one labeling");
        total += best;
    }
    total as f64 / f64::from(1u32 << n) / n as f64
}

/// Sauer's bound on the growth function: sum_{i <= d} C(m, i).
pub fn sauer(d: u64, m: u64) -> f64 {
    let mut term = 1.0;
    let mut total = 1.0;
    for i in 1..=d.min(m) {
        term *= (m - i + 1) as f64 / i as f64;
        total += term;
    }
    total
}

/// Smallest m with (ln|H| + ln(1/delta)) / m <= epsilon: finite class, realizable case.
pub fn finite_class_realizable(size: f64, epsilon: f64, delta: f64) -> u64 {
    ((size.ln() + (1.0 / delta).ln()) / epsilon).ceil() as u64
}

/// Smallest m with sqrt((ln|H| + ln(2/delta)) / (2m)) <= epsilon: finite class, agnostic.
pub fn finite_class_agnostic(size: f64, epsilon: f64, delta: f64) -> u64 {
    ((size.ln() + (2.0 / delta).ln()) / (2.0 * epsilon * epsilon)).ceil() as u64
}

/// VC bound on the generalization gap (Mohri et al., Corollary 3.19):
/// sqrt(2 d ln(e m / d) / m) + sqrt(ln(1/delta) / (2 m)).
pub fn vc_gap(d: f64, m: f64, delta: f64) -> f64 {
    (2.0 * d * (std::f64::consts::E * m / d).ln() / m).sqrt()
        + ((1.0 / delta).ln() / (2.0 * m)).sqrt()
}

/// Massart's bound on the empirical Rademacher complexity of a finite set of labelings:
/// sqrt(2 ln(size) / n) for labelings with entries +1/-1.
pub fn massart(size: f64, n: f64) -> f64 {
    (2.0 * size.ln() / n).sqrt()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn brute_threshold(signs: &[i8], both: bool) -> i64 {
        let n = signs.len();
        let mut best = i64::MIN;
        for k in 0..=n {
            let up: i64 = signs
                .iter()
                .enumerate()
                .map(|(i, &s)| if i >= k { i64::from(s) } else { -i64::from(s) })
                .sum();
            best = best.max(up);
            if both {
                best = best.max(-up);
            }
        }
        best
    }

    fn brute_interval(signs: &[i8]) -> i64 {
        let n = signs.len();
        let all_out: i64 = signs.iter().map(|&s| -i64::from(s)).sum();
        let mut best = all_out;
        for a in 0..n {
            for b in a..n {
                let v: i64 = signs
                    .iter()
                    .enumerate()
                    .map(|(i, &s)| {
                        if (a..=b).contains(&i) {
                            i64::from(s)
                        } else {
                            -i64::from(s)
                        }
                    })
                    .sum();
                best = best.max(v);
            }
        }
        best
    }

    #[test]
    fn sups_match_brute_force() {
        let mut rng = SplitMix64::new(11);
        for n in 1..=12 {
            for _ in 0..200 {
                let mut s = vec![0i8; n];
                rng.fill_signs(&mut s);
                assert_eq!(threshold_sup(&s, false), brute_threshold(&s, false));
                assert_eq!(threshold_sup(&s, true), brute_threshold(&s, true));
                assert_eq!(interval_sup(&s), brute_interval(&s));
            }
        }
    }

    #[test]
    fn worked_example_thresholds_on_three_points() {
        let labelings = vec![
            vec![-1, -1, -1],
            vec![-1, -1, 1],
            vec![-1, 1, 1],
            vec![1, 1, 1],
        ];
        assert!((rademacher_exact(&labelings) - 2.0 / 3.0).abs() < 1e-12);
        // the same value from the prefix-sum sup, averaged over all eight sign vectors
        let mut total = 0;
        for mask in 0u32..8 {
            let s: Vec<i8> = (0..3)
                .map(|i| if mask >> i & 1 == 1 { 1 } else { -1 })
                .collect();
            total += threshold_sup(&s, false);
        }
        assert_eq!(total, 16);
    }

    #[test]
    fn shattered_set_has_rademacher_one() {
        let all: Vec<Vec<i8>> = (0u32..8)
            .map(|m| {
                (0..3)
                    .map(|i| if m >> i & 1 == 1 { 1 } else { -1 })
                    .collect()
            })
            .collect();
        assert!((rademacher_exact(&all) - 1.0).abs() < 1e-12);
    }

    #[test]
    fn bounds_match_the_worked_example() {
        assert_eq!(finite_class_realizable(101.0, 0.05, 0.05), 153);
        assert_eq!(finite_class_agnostic(101.0, 0.05, 0.05), 1661);
        assert!((vc_gap(1.0, 1661.0, 0.05) - 0.1307).abs() < 5e-5);
        assert_eq!(sauer(3, 4), 15.0);
        assert_eq!(sauer(3, 8), 93.0);
        assert_eq!(sauer(5, 3), 8.0);
    }

    #[test]
    fn linear_sup_is_the_norm_of_the_signed_sum() {
        let points = [1.0, 0.0, 0.0, 1.0, 1.0, 1.0];
        let v = linear_sup(&[1, -1, 1], &points, 2);
        assert!((v - (4.0f64 + 0.0).sqrt()).abs() < 1e-12);
    }

    #[test]
    fn signs_are_balanced_and_reproducible() {
        let mut a = SplitMix64::new(3);
        let mut b = SplitMix64::new(3);
        let mut s = vec![0i8; 100_000];
        let mut t = vec![0i8; 100_000];
        a.fill_signs(&mut s);
        b.fill_signs(&mut t);
        assert_eq!(s, t);
        let sum: i64 = s.iter().map(|&x| i64::from(x)).sum();
        assert!(
            sum.abs() < 1500,
            "sum {sum} is more than 4.7 standard deviations from 0"
        );
    }

    #[test]
    fn one_point_intervals_have_complexity_one() {
        let mut rng = SplitMix64::new(5);
        let est = rademacher(1, 1000, &mut rng, |s| interval_sup(s) as f64);
        assert_eq!(est.mean, 1.0);
        assert_eq!(est.std_error, 0.0);
    }
}
