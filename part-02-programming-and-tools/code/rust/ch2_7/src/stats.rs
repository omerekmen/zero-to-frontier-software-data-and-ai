//! Summary statistics over slices of numbers.

/// Mean of the values, or `None` when there are none.
///
/// ```
/// use ch2_7::stats::mean;
/// assert_eq!(mean(&[1.0, 2.0, 3.0]), Some(2.0));
/// assert_eq!(mean(&[]), None);
/// ```
pub fn mean(xs: &[f64]) -> Option<f64> {
    if xs.is_empty() {
        return None;
    }
    Some(xs.iter().sum::<f64>() / xs.len() as f64)
}

/// Sample standard deviation (dividing by n - 1), or `None` for fewer than two values.
///
/// ```
/// use ch2_7::stats::std_dev;
/// let s = std_dev(&[2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]).unwrap();
/// assert!((s - 2.138).abs() < 1e-3);
/// ```
pub fn std_dev(xs: &[f64]) -> Option<f64> {
    if xs.len() < 2 {
        return None;
    }
    let m = mean(xs)?;
    let ss: f64 = xs.iter().map(|x| (x - m).powi(2)).sum();
    Some((ss / (xs.len() - 1) as f64).sqrt())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn mean_of_one_value_is_that_value() {
        assert_eq!(mean(&[4.5]), Some(4.5));
    }

    #[test]
    fn std_dev_needs_two_values() {
        assert_eq!(std_dev(&[1.0]), None);
        assert_eq!(std_dev(&[1.0, 1.0]), Some(0.0));
    }
}
