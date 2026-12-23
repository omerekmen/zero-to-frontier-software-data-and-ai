//! The best finite-difference step depends on the precision you compute in.
//! Run with: cargo run --release

use calculus::{derivative, gradient_check, newton, simpson};

fn main() {
    println!("central difference of exp at 1, error against e");
    println!("  h        f64 error   f32 error");
    let e64 = std::f64::consts::E;
    let mut best64 = (0, f64::INFINITY);
    let mut best32 = (0, f32::INFINITY);
    for k in 1..=9 {
        let h = 10f64.powi(-k);
        let err64 = (derivative(f64::exp, 1.0, h) - e64).abs();
        let h32 = 10f32.powi(-k);
        let d32 = ((1.0f32 + h32).exp() - (1.0f32 - h32).exp()) / (2.0 * h32);
        let err32 = (d32 - std::f32::consts::E).abs();
        if err64 < best64.1 {
            best64 = (k, err64);
        }
        if err32 < best32.1 {
            best32 = (k, err32);
        }
        println!("  1e-{k}    {err64:.2e}    {err32:.2e}");
    }
    println!(
        "best h: f64 1e-{} ({:.1e}), f32 1e-{} ({:.1e})",
        best64.0, best64.1, best32.0, best32.1
    );
    println!(
        "theory, h ~ cbrt(eps): f64 {:.1e}, f32 {:.1e}",
        f64::EPSILON.cbrt(),
        f32::EPSILON.cbrt()
    );

    // Gradient check on a 3-parameter logistic loss over four fixed examples.
    let xs = [
        [1.0, 0.5, -1.2],
        [1.0, -0.3, 0.8],
        [1.0, 1.5, 0.1],
        [1.0, -1.0, -0.7],
    ];
    let ys = [1.0, 0.0, 1.0, 0.0];
    let loss = |w: &[f64]| {
        xs.iter()
            .zip(&ys)
            .map(|(x, y)| {
                let z: f64 = x.iter().zip(w).map(|(a, b)| a * b).sum();
                // log(1 + e^z) - y z, written to avoid overflow for large z
                z.max(0.0) + (-z.abs()).exp().ln_1p() - y * z
            })
            .sum::<f64>()
            / xs.len() as f64
    };
    let grad = |w: &[f64]| {
        let mut g = vec![0.0; w.len()];
        for (x, y) in xs.iter().zip(&ys) {
            let z: f64 = x.iter().zip(w).map(|(a, b)| a * b).sum();
            let p = 1.0 / (1.0 + (-z).exp());
            for (gi, xi) in g.iter_mut().zip(x) {
                *gi += (p - y) * xi / xs.len() as f64;
            }
        }
        g
    };
    println!(
        "\ngradient check, logistic loss: relative error {:.1e}",
        gradient_check(loss, grad, &[0.2, -0.4, 0.9])
    );

    let area = simpson(|x| (-x * x).exp(), -8.0, 8.0, 1000).expect("even n");
    println!(
        "Simpson, integral of exp(-x^2) on [-8, 8]: {area:.12} (sqrt(pi) = {:.12})",
        std::f64::consts::PI.sqrt()
    );

    let (root, steps) = newton(|x| x * x - 2.0, |x| 2.0 * x, 1.0, 1e-15, 50).expect("converges");
    println!("Newton, sqrt(2) = {root:.15} in {steps} steps");
}
