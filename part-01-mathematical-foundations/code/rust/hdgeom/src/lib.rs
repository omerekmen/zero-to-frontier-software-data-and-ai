//! Chapter 1.11: high-dimensional geometry. Ball volumes, the Johnson-Lindenstrauss bound,
//! and random projections (dense Gaussian, sparse, and very sparse) with distortion measurement.

use prob::Rng;

/// Natural log of the volume of the unit ball in d dimensions, from V(0) = 1, V(1) = 2 and
/// V(d) = V(d - 2) * 2 pi / d.
pub fn log_ball_volume(d: usize) -> f64 {
    let mut log_v = if d.is_multiple_of(2) { 0.0 } else { 2f64.ln() };
    let mut k = if d.is_multiple_of(2) { 2 } else { 3 };
    while k <= d {
        log_v += (2.0 * std::f64::consts::PI / k as f64).ln();
        k += 2;
    }
    log_v
}

/// The dimension k = ceil(4 ln n / (eps^2/2 - eps^3/3)) of Dasgupta and Gupta (2003): a Gaussian
/// random projection of n points to k dimensions keeps every squared distance within a factor
/// 1 +- eps with probability at least 1/n, so such a map exists (6 in place of 4 gives 1 - 1/n).
pub fn jl_min_dim(n: usize, eps: f64) -> usize {
    assert!(eps > 0.0 && eps < 1.0, "the bound needs 0 < eps < 1");
    (4.0 * (n as f64).ln() / (eps * eps / 2.0 - eps * eps * eps / 3.0)).ceil() as usize
}

/// A linear map from R^d to R^k stored row by row: for each input coordinate, the nonzero
/// entries (output index, value) of its row. Dense maps simply have k entries per row.
pub struct Projection {
    pub d: usize,
    pub k: usize,
    rows: Vec<Vec<(u32, f64)>>,
}

impl Projection {
    /// Entries N(0, 1/k).
    pub fn gaussian(d: usize, k: usize, rng: &mut Rng) -> Self {
        let scale = 1.0 / (k as f64).sqrt();
        let rows = (0..d)
            .map(|_| (0..k as u32).map(|j| (j, rng.normal() * scale)).collect())
            .collect();
        Projection { d, k, rows }
    }

    /// Entries sqrt(s/k) * (+1 with probability 1/(2s), 0 with probability 1 - 1/s, -1 with
    /// probability 1/(2s)). s = 3 is Achlioptas (2003); s = sqrt(d) is "very sparse"
    /// (Li, Hastie and Church, 2006). Every choice has mean 0 and variance 1/k.
    pub fn sparse(d: usize, k: usize, s: f64, rng: &mut Rng) -> Self {
        let value = (s / k as f64).sqrt();
        let rows = (0..d)
            .map(|_| {
                (0..k as u32)
                    .filter_map(|j| {
                        let u = rng.uniform() * s;
                        if u < 0.5 {
                            Some((j, value))
                        } else if u < 1.0 {
                            Some((j, -value))
                        } else {
                            None
                        }
                    })
                    .collect()
            })
            .collect();
        Projection { d, k, rows }
    }

    pub fn nonzeros(&self) -> usize {
        self.rows.iter().map(Vec::len).sum()
    }

    /// y = x R: each nonzero input coordinate adds its scaled row to the output.
    pub fn apply(&self, x: &[f64]) -> Vec<f64> {
        assert_eq!(x.len(), self.d);
        let mut y = vec![0.0; self.k];
        for (&xi, row) in x.iter().zip(&self.rows) {
            if xi != 0.0 {
                for &(j, r) in row {
                    y[j as usize] += xi * r;
                }
            }
        }
        y
    }
}

/// Squared Euclidean distances between all pairs i < j, in row-major pair order.
pub fn pairwise_sq_dists(points: &[Vec<f64>]) -> Vec<f64> {
    let mut out = Vec::with_capacity(points.len() * (points.len().saturating_sub(1)) / 2);
    for i in 0..points.len() {
        for j in i + 1..points.len() {
            out.push(
                points[i]
                    .iter()
                    .zip(&points[j])
                    .map(|(a, b)| (a - b) * (a - b))
                    .sum(),
            );
        }
    }
    out
}

/// (largest, mean) relative error |projected / original - 1| over matching pairs.
pub fn distortion(original: &[f64], projected: &[f64]) -> (f64, f64) {
    let errs: Vec<f64> = original
        .iter()
        .zip(projected)
        .map(|(o, p)| (p / o - 1.0).abs())
        .collect();
    let max = errs.iter().cloned().fold(0.0, f64::max);
    (max, errs.iter().sum::<f64>() / errs.len() as f64)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::f64::consts::PI;

    #[test]
    fn ball_volumes_match_closed_forms() {
        assert!((log_ball_volume(2).exp() - PI).abs() < 1e-12);
        assert!((log_ball_volume(3).exp() - 4.0 * PI / 3.0).abs() < 1e-12);
        assert!((log_ball_volume(10).exp() - PI.powi(5) / 120.0).abs() < 1e-12);
        // the share of the cube [-1, 1]^d taken by the ball, 2.4904e-3 at d = 10 in the Python layer
        assert!(((log_ball_volume(10) - 10.0 * 2f64.ln()).exp() - 2.4904e-3).abs() < 1e-7);
    }

    #[test]
    fn jl_bound_matches_the_python_layer() {
        assert_eq!(jl_min_dim(200, 0.1), 4542);
        // k grows only like log n: a thousand times more points (n squared) needs twice the dimension
        let (small, large) = (jl_min_dim(1_000, 0.1), jl_min_dim(1_000_000, 0.1));
        assert!((large as f64 / small as f64 - 2.0).abs() < 0.001);
    }

    #[test]
    fn projections_preserve_squared_norms_on_average() {
        let mut rng = Rng::seed(3);
        let (d, k) = (2_000, 256);
        let x: Vec<f64> = (0..d).map(|_| rng.normal()).collect();
        let norm2: f64 = x.iter().map(|v| v * v).sum();
        for s in [0.0, 3.0, (d as f64).sqrt()] {
            let mut ratio = 0.0;
            for _ in 0..20 {
                let p = if s == 0.0 {
                    Projection::gaussian(d, k, &mut rng)
                } else {
                    Projection::sparse(d, k, s, &mut rng)
                };
                ratio += p.apply(&x).iter().map(|v| v * v).sum::<f64>() / norm2 / 20.0;
            }
            assert!((ratio - 1.0).abs() < 0.03, "s = {s}: mean ratio {ratio}");
        }
    }

    #[test]
    fn sparse_maps_have_the_expected_density() {
        let mut rng = Rng::seed(4);
        let p = Projection::sparse(1_000, 100, 3.0, &mut rng);
        let density = p.nonzeros() as f64 / 100_000.0;
        assert!((density - 1.0 / 3.0).abs() < 0.01, "density {density}");
    }

    #[test]
    fn distortion_shrinks_as_k_grows() {
        let mut rng = Rng::seed(5);
        let pts: Vec<Vec<f64>> = (0..40)
            .map(|_| (0..1_000).map(|_| rng.normal()).collect())
            .collect();
        let orig = pairwise_sq_dists(&pts);
        let max_err = |k: usize, rng: &mut Rng| {
            let p = Projection::gaussian(1_000, k, rng);
            let proj: Vec<Vec<f64>> = pts.iter().map(|x| p.apply(x)).collect();
            distortion(&orig, &pairwise_sq_dists(&proj)).0
        };
        let (e20, e500) = (max_err(20, &mut rng), max_err(500, &mut rng));
        assert!(e500 < e20 && e500 < 0.4, "k = 20: {e20}, k = 500: {e500}");
    }
}
