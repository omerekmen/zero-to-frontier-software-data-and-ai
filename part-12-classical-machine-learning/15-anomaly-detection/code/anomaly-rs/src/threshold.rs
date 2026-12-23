//! From a score to an alarm.

/// Scores of rows that are known to be normal.
pub struct Calibration(Vec<f64>);

impl Calibration {
    pub fn new(mut scores: Vec<f64>) -> Self {
        scores.sort_unstable_by(f64::total_cmp);
        Self(scores)
    }

    /// The share of normal scores that are at least as high, the new one included.
    pub fn p_value(&self, score: f64) -> f64 {
        let higher = self.0.len() - self.0.partition_point(|&s| s < score);
        (1 + higher) as f64 / (1 + self.0.len()) as f64
    }

    /// The value that is exceeded with probability `rate`, from the shape of the top 5%.
    pub fn beyond(&self, rate: f64) -> f64 {
        let place = 0.95 * (self.0.len() - 1) as f64;
        let (low, share) = (place as usize, place.fract());
        let start = self.0[low] + share * (self.0[low + 1] - self.0[low]);
        let excess: Vec<f64> = self.0.iter().filter(|&&s| s > start).map(|s| s - start).collect();
        let (shape, scale) = pareto(&excess);
        let ratio = 0.05 / rate;
        if shape.abs() < 1e-6 {
            start + scale * ratio.ln()
        } else {
            start + scale / shape * (ratio.powf(shape) - 1.0)
        }
    }
}

/// Shape and scale of a generalized Pareto distribution, from sorted values and two means.
pub fn pareto(sorted: &[f64]) -> (f64, f64) {
    let n = sorted.len() as f64;
    let mean = sorted.iter().sum::<f64>() / n;
    let weighted = sorted.iter().rev().zip(0u32..).map(|(e, i)| e * f64::from(i)).sum::<f64>()
        / (n * (n - 1.0));
    let rest = mean - 2.0 * weighted;
    (2.0 - mean / rest, 2.0 * mean * weighted / rest)
}

/// The rows to act on, so that on average at most `share` of the alarms are false
/// (Benjamini and Hochberg). The most surprising row comes first.
pub fn alarms(p: &[f64], share: f64) -> Vec<usize> {
    let mut order: Vec<usize> = (0..p.len()).collect();
    order.sort_unstable_by(|&a, &b| p[a].total_cmp(&p[b]));
    let limit = |rank: usize| share * (rank + 1) as f64 / p.len() as f64;
    let last = order.iter().enumerate().rposition(|(rank, &i)| p[i] <= limit(rank));
    order.truncate(last.map_or(0, |rank| rank + 1));
    order
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn eight_new_scores_of_the_worked_example() {
        let known = Calibration::new((1..=19).map(f64::from).collect());
        let new = [25.0, 24.0, 23.0, 17.5, 12.5, 8.5, 5.5, 2.5];
        let p = new.map(|score| known.p_value(score));
        assert_eq!(p, [0.05, 0.05, 0.05, 0.15, 0.4, 0.6, 0.75, 0.9]);
        assert_eq!(alarms(&p, 0.2).len(), 3);
        assert!(alarms(&p, 0.1).is_empty());
    }

    #[test]
    fn exponential_values_have_shape_zero() {
        let n = 100_000;
        let sorted: Vec<f64> =
            (0..n).map(|i| -(1.0 - (i as f64 + 0.5) / f64::from(n)).ln()).collect();
        let (shape, scale) = pareto(&sorted);
        assert!(shape.abs() < 0.001 && (scale - 1.0).abs() < 0.001, "{shape} {scale}");
        let level = Calibration::new(sorted).beyond(1e-6);
        assert!((level - 1e6f64.ln()).abs() < 0.05, "{level}");
    }
}
