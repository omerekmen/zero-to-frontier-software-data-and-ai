//! Chapter 3.4: summary statistics in one pass, and how to combine partial results.

/// Running moments of a stream of numbers (Welford's method, extended to the third and fourth moments).
#[derive(Debug, Clone, Copy, Default, PartialEq)]
pub struct Moments {
    pub n: u64,
    pub mean: f64,
    m2: f64, // sum of squared deviations from the mean
    m3: f64,
    m4: f64,
    pub min: f64,
    pub max: f64,
}

impl Moments {
    /// Add one value, updating every moment without storing the data.
    pub fn push(&mut self, x: f64) {
        let n1 = self.n as f64;
        self.n += 1;
        let n = self.n as f64;
        let delta = x - self.mean;
        let d_n = delta / n;
        let d_n2 = d_n * d_n;
        let term1 = delta * d_n * n1;
        self.mean += d_n;
        self.m4 +=
            term1 * d_n2 * (n * n - 3.0 * n + 3.0) + 6.0 * d_n2 * self.m2 - 4.0 * d_n * self.m3;
        self.m3 += term1 * d_n * (n - 2.0) - 3.0 * d_n * self.m2;
        self.m2 += term1;
        if self.n == 1 {
            (self.min, self.max) = (x, x);
        } else {
            (self.min, self.max) = (self.min.min(x), self.max.max(x));
        }
    }

    /// Combine the moments of two separate parts into the moments of both together.
    pub fn merge(&self, o: &Moments) -> Moments {
        if self.n == 0 {
            return *o;
        }
        if o.n == 0 {
            return *self;
        }
        let (na, nb) = (self.n as f64, o.n as f64);
        let n = na + nb;
        let d = o.mean - self.mean;
        let (d2, d3, d4) = (d * d, d * d * d, d * d * d * d);
        let m2 = self.m2 + o.m2 + d2 * na * nb / n;
        let m3 = self.m3
            + o.m3
            + d3 * na * nb * (na - nb) / (n * n)
            + 3.0 * d * (na * o.m2 - nb * self.m2) / n;
        let m4 = self.m4
            + o.m4
            + d4 * na * nb * (na * na - na * nb + nb * nb) / (n * n * n)
            + 6.0 * d2 * (na * na * o.m2 + nb * nb * self.m2) / (n * n)
            + 4.0 * d * (na * o.m3 - nb * self.m3) / n;
        Moments {
            n: self.n + o.n,
            mean: self.mean + d * nb / n,
            m2,
            m3,
            m4,
            min: self.min.min(o.min),
            max: self.max.max(o.max),
        }
    }

    /// Sample variance (divides by n - 1).
    pub fn variance(&self) -> f64 {
        self.m2 / (self.n as f64 - 1.0)
    }

    /// Skewness, as scipy.stats.skew computes it by default.
    pub fn skewness(&self) -> f64 {
        (self.n as f64).sqrt() * self.m3 / self.m2.powf(1.5)
    }

    /// Excess kurtosis, as scipy.stats.kurtosis computes it by default.
    pub fn kurtosis(&self) -> f64 {
        self.n as f64 * self.m4 / (self.m2 * self.m2) - 3.0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn two_pass(x: &[f64]) -> (f64, f64, f64, f64) {
        let n = x.len() as f64;
        let mean = x.iter().sum::<f64>() / n;
        let m = |p: i32| x.iter().map(|v| (v - mean).powi(p)).sum::<f64>();
        (
            mean,
            m(2) / (n - 1.0),
            n.sqrt() * m(3) / m(2).powf(1.5),
            n * m(4) / (m(2) * m(2)) - 3.0,
        )
    }

    fn moments(x: &[f64]) -> Moments {
        let mut m = Moments::default();
        x.iter().for_each(|&v| m.push(v));
        m
    }

    #[test]
    fn one_pass_matches_two_passes() {
        let x: Vec<f64> = (0..1000)
            .map(|i| ((i * 37 % 101) as f64).powf(1.3))
            .collect();
        let m = moments(&x);
        let (mean, var, skew, kurt) = two_pass(&x);
        for (a, b) in [
            (m.mean, mean),
            (m.variance(), var),
            (m.skewness(), skew),
            (m.kurtosis(), kurt),
        ] {
            assert!((a - b).abs() < 1e-9 * b.abs().max(1.0), "{a} vs {b}");
        }
    }

    #[test]
    fn merging_parts_equals_one_pass() {
        let x: Vec<f64> = (0..999)
            .map(|i| (i as f64 * 0.37).sin() * 10.0 + i as f64 * 0.01)
            .collect();
        let whole = moments(&x);
        let merged = moments(&x[..123])
            .merge(&moments(&x[123..600]))
            .merge(&moments(&x[600..]));
        assert_eq!(merged.n, whole.n);
        assert!((merged.mean - whole.mean).abs() < 1e-12);
        assert!((merged.variance() / whole.variance() - 1.0).abs() < 1e-12);
        assert!((merged.skewness() - whole.skewness()).abs() < 1e-9);
        assert!((merged.kurtosis() - whole.kurtosis()).abs() < 1e-9);
        assert_eq!((merged.min, merged.max), (whole.min, whole.max));
    }

    #[test]
    fn large_offset_does_not_lose_precision() {
        // The textbook formula sum(x^2)/n - mean^2 fails here; Welford's does not
        let x: Vec<f64> = (0..1000).map(|i| 1e9 + (i % 10) as f64).collect();
        let (_, var, _, _) = two_pass(&x);
        assert!((moments(&x).variance() - var).abs() < 1e-6);
        let n = x.len() as f64;
        let naive =
            (x.iter().map(|v| v * v).sum::<f64>() / n - (x.iter().sum::<f64>() / n).powi(2)) * n
                / (n - 1.0);
        assert!((naive - var).abs() > 1.0, "naive {naive} vs {var}");
    }
}
