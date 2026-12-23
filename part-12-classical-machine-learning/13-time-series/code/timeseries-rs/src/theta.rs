//! The Theta method (Assimakopoulos and Nikolopoulos, 2000), winner of the M3 competition:
//! exponential smoothing plus half the slope of a straight line, on data without the season.

use crate::{minimize, series::acf};

pub fn forecast(y: &[f64], season: usize, horizon: usize) -> Vec<f64> {
    let factors = if seasonal(y, season) {
        factors(y, season)
    } else {
        vec![1.0]
    };
    let m = factors.len();
    let x: Vec<f64> = y
        .iter()
        .enumerate()
        .map(|(t, v)| v / factors[t % m])
        .collect();
    let n = x.len() as f64;
    let (middle, mean) = ((n - 1.0) / 2.0, x.iter().sum::<f64>() / n);
    let times = x
        .iter()
        .enumerate()
        .map(|(t, v)| (t as f64 - middle) * (v - mean));
    let slope = times.sum::<f64>() / (n * (n * n - 1.0) / 12.0);

    let share = |z: f64| (0.5 + z.atan() / std::f64::consts::PI).clamp(1e-4, 0.9999);
    let run = |alpha: f64, first: f64| {
        let (mut level, mut squares) = (first, 0.0);
        for v in &x {
            squares += (v - level) * (v - level);
            level += alpha * (v - level);
        }
        (level, squares)
    };
    let scale = x.iter().map(|v| (v - mean).abs()).sum::<f64>() / n + 1e-9;
    let loss = |z: &[f64]| run(share(z[0]), x[0] + scale * z[1]).1.max(1e-300).ln();
    let (z, _) = minimize(loss, &[0.0, 0.0], 1.0);
    let alpha = share(z[0]);
    let (level, _) = run(alpha, x[0] + scale * z[1]);
    // the smoothing lags behind the line; the bracket brings it back
    let behind = (1.0 - (1.0 - alpha).powf(n)) / alpha;
    let step = |h: usize| {
        let value = level + slope / 2.0 * (h as f64 + behind);
        value * factors[(x.len() + h) % m]
    };
    (0..horizon).map(step).collect()
}

/// Is the autocorrelation one season back larger than chance (at 90%) allows?
fn seasonal(y: &[f64], season: usize) -> bool {
    if season < 2 || y.len() < 3 * season || y.iter().any(|&v| v <= 0.0) {
        return false;
    }
    let r = acf(y, season);
    let before: f64 = r[1..season].iter().map(|r| r * r).sum();
    r[season].abs() > 1.645 * ((1.0 + 2.0 * before) / y.len() as f64).sqrt()
}

/// How far each month lies above or below a moving average over one season.
fn factors(y: &[f64], season: usize) -> Vec<f64> {
    let half = season / 2;
    let mut ratios = vec![Vec::new(); season];
    for t in half..y.len() - half {
        let mut sum: f64 = y[t - half..=t + half].iter().sum();
        if season.is_multiple_of(2) {
            sum -= (y[t - half] + y[t + half]) / 2.0;
        }
        ratios[t % season].push(y[t] * season as f64 / sum);
    }
    let means: Vec<f64> = ratios
        .iter()
        .map(|r| r.iter().sum::<f64>() / r.len().max(1) as f64)
        .collect();
    let mean = means.iter().sum::<f64>() / season as f64;
    means.iter().map(|m| m / mean).collect()
}
