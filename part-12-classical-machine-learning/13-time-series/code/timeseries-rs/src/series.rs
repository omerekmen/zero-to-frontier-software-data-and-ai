//! What a series remembers.

pub fn difference(x: &[f64], lag: usize) -> Vec<f64> {
    x.iter().zip(&x[lag..]).map(|(a, b)| b - a).collect()
}

/// The correlation of a series with itself, 0 to `lags` steps earlier.
pub fn acf(x: &[f64], lags: usize) -> Vec<f64> {
    let mean = x.iter().sum::<f64>() / x.len() as f64;
    let x: Vec<f64> = x.iter().map(|v| v - mean).collect();
    let product = |k: usize| x.iter().zip(&x[k..]).map(|(a, b)| a * b).sum::<f64>();
    let whole = product(0);
    (0..=lags).map(|k| product(k) / whole).collect()
}

/// The best linear forecast from the last values, for one value more in every round
/// (Durbin and Levinson). Returns the weights of the last round, and the newest weight of
/// every round: the partial autocorrelations, from lag 1 on.
pub fn levinson(r: &[f64]) -> (Vec<f64>, Vec<f64>) {
    let (mut phi, mut partial, mut left) = (Vec::new(), Vec::new(), 1.0);
    for k in 1..r.len() {
        let known: f64 = phi
            .iter()
            .zip(r[1..k].iter().rev())
            .map(|(w, r)| w * r)
            .sum();
        let newest = (r[k] - known) / left;
        extend(&mut phi, newest);
        partial.push(newest);
        left *= 1.0 - newest * newest;
    }
    (phi, partial)
}

/// The weights with one value more, whose weight is `newest`.
pub fn extend(phi: &mut Vec<f64>, newest: f64) {
    let before = phi.clone();
    for (w, old) in phi.iter_mut().zip(before.iter().rev()) {
        *w -= newest * old;
    }
    phi.push(newest);
}
