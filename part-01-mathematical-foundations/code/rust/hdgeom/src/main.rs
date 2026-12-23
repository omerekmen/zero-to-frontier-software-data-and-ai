use std::time::Instant;

use hdgeom::{Projection, distortion, jl_min_dim, log_ball_volume, pairwise_sq_dists};
use prob::Rng;

fn main() {
    println!("1. Share of the cube [-1, 1]^d taken by the unit ball");
    for d in [2, 10, 100, 1_000] {
        let log10_share = (log_ball_volume(d) - d as f64 * 2f64.ln()) / 10f64.ln();
        println!("   d = {d:5}: 10^{log10_share:.2}");
    }

    let (n, d) = (500, 10_000);
    let mut rng = Rng::seed(11);
    let points: Vec<Vec<f64>> = (0..n)
        .map(|_| {
            let scale = 0.5 + 1.5 * rng.uniform(); // points at varied distances, as in the Python layer
            (0..d).map(|_| scale * rng.normal()).collect()
        })
        .collect();
    let t0 = Instant::now();
    let original = pairwise_sq_dists(&points);
    let t_orig = t0.elapsed().as_secs_f64();
    println!(
        "\n2. Random projections of {n} points from {d} dimensions ({} pairs; all distances in {:.0} ms)",
        original.len(),
        t_orig * 1e3
    );
    println!(
        "   map            k     nonzeros      project   distances   max error   mean error   JL bound for that max"
    );
    for k in [128, 512] {
        let maps = [
            ("Gaussian", Projection::gaussian(d, k, &mut rng)),
            ("sparse s=3", Projection::sparse(d, k, 3.0, &mut rng)),
            (
                "sparse s=100",
                Projection::sparse(d, k, (d as f64).sqrt(), &mut rng),
            ),
        ];
        for (name, p) in &maps {
            let t0 = Instant::now();
            let projected: Vec<Vec<f64>> = points.iter().map(|x| p.apply(x)).collect();
            let t_proj = t0.elapsed().as_secs_f64();
            let t0 = Instant::now();
            let dists = pairwise_sq_dists(&projected);
            let t_dist = t0.elapsed().as_secs_f64();
            let (max_err, mean_err) = distortion(&original, &dists);
            let bound = if max_err < 1.0 {
                jl_min_dim(n, max_err).to_string()
            } else {
                "-".to_string()
            };
            println!(
                "   {name:<12} {k:5}   {:10}   {:7.0} ms   {:6.0} ms   {max_err:9.4}   {mean_err:10.4}   {bound:>8}",
                p.nonzeros(),
                t_proj * 1e3,
                t_dist * 1e3
            );
        }
    }
}
