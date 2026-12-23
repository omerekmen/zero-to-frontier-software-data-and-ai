//! Judges a score for uplift with an experiment.

/// The area between the uplift curve and a straight line: what it brings on average to treat
/// the people with the highest scores first, and not people by lot.
pub fn qini(score: &[f32], treated: &[bool], y: &[f32]) -> f64 {
    let mut order: Vec<usize> = (0..score.len()).collect();
    order.sort_by(|&a, &b| score[b].total_cmp(&score[a]));
    let (mut count, mut sum) = ([0.0; 2], [0.0; 2]);
    let (mut area, mut gain) = (0.0, 0.0);
    let n = score.len() as f64;
    for (k, i) in order.into_iter().enumerate() {
        count[usize::from(treated[i])] += 1.0;
        sum[usize::from(treated[i])] += f64::from(y[i]);
        let mean = |side: usize| sum[side] / f64::max(count[side], 1.0);
        gain = (mean(1) - mean(0)) * (k + 1) as f64 / n;
        area += gain / n;
    }
    area - gain * (n + 1.0) / (2.0 * n)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn four_people() {
        // The curve is 2/8, 4/8, 3/8, 4/8, and the straight line is 1/8, 2/8, 3/8, 4/8.
        let treated = [true, false, true, false];
        let y = [1.0, 0.0, 0.0, 0.0];
        let area = qini(&[4.0, 3.0, 2.0, 1.0], &treated, &y);
        assert!((area - 3.0 / 32.0).abs() < 1e-12, "{area}");
    }

    #[test]
    fn a_useless_score_with_equal_effects() {
        let treated: Vec<bool> = (0..1000).map(|i| i % 2 == 0).collect();
        let y: Vec<f32> = treated.iter().map(|&t| f32::from(u8::from(t))).collect();
        assert!(qini(&vec![0.0; 1000], &treated, &y).abs() < 1e-3);
    }
}
