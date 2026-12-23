//! Chapter 1.4: a small numerical-calculus toolkit with checked inputs.
//! Central differences, numerical gradients, gradient checking,
//! Simpson's rule and Newton's method.

#[derive(Debug, Clone, PartialEq)]
pub enum CalcError {
    /// Simpson's rule needs an even, positive number of intervals.
    BadIntervals(usize),
    /// The derivative vanished, so a Newton step is undefined.
    ZeroDerivative {
        x: f64,
    },
    NoConvergence {
        iterations: usize,
        last: f64,
    },
    NonFinite {
        x: f64,
    },
}

impl std::fmt::Display for CalcError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            CalcError::BadIntervals(n) => write!(f, "Simpson's rule needs an even n > 0, got {n}"),
            CalcError::ZeroDerivative { x } => write!(f, "derivative is zero at x = {x}"),
            CalcError::NoConvergence { iterations, last } => {
                write!(
                    f,
                    "no convergence after {iterations} iterations (last x = {last})"
                )
            }
            CalcError::NonFinite { x } => write!(f, "non-finite value encountered near x = {x}"),
        }
    }
}

impl std::error::Error for CalcError {}

/// Central difference (f(x+h) - f(x-h)) / 2h. Truncation error O(h^2).
pub fn derivative<F: Fn(f64) -> f64>(f: F, x: f64, h: f64) -> f64 {
    (f(x + h) - f(x - h)) / (2.0 * h)
}

/// A step size near the optimum for central differences: about cbrt(machine epsilon),
/// scaled by the size of x so that x + h differs from x.
pub fn default_step(x: f64) -> f64 {
    f64::EPSILON.cbrt() * x.abs().max(1.0)
}

/// Numerical gradient of f: R^n -> R by central differences, one coordinate at a time.
pub fn gradient<F: Fn(&[f64]) -> f64>(f: F, x: &[f64]) -> Vec<f64> {
    let mut point = x.to_vec();
    (0..x.len())
        .map(|i| {
            let h = default_step(x[i]);
            point[i] = x[i] + h;
            let up = f(&point);
            point[i] = x[i] - h;
            let down = f(&point);
            point[i] = x[i];
            (up - down) / (2.0 * h)
        })
        .collect()
}

/// Relative difference between an analytic gradient and a numerical one:
/// |g - g_num| / max(|g| + |g_num|, tiny). Values near 1e-8 or below mean they agree.
pub fn gradient_check<F, G>(f: F, grad: G, x: &[f64]) -> f64
where
    F: Fn(&[f64]) -> f64,
    G: Fn(&[f64]) -> Vec<f64>,
{
    let analytic = grad(x);
    let numeric = gradient(&f, x);
    let diff: f64 = analytic
        .iter()
        .zip(&numeric)
        .map(|(a, b)| (a - b).powi(2))
        .sum::<f64>()
        .sqrt();
    let size: f64 = analytic.iter().map(|a| a * a).sum::<f64>().sqrt()
        + numeric.iter().map(|b| b * b).sum::<f64>().sqrt();
    diff / size.max(f64::MIN_POSITIVE)
}

/// Composite Simpson's rule on [a, b] with n intervals (n even). Exact for cubics.
pub fn simpson<F: Fn(f64) -> f64>(f: F, a: f64, b: f64, n: usize) -> Result<f64, CalcError> {
    if n == 0 || n % 2 == 1 {
        return Err(CalcError::BadIntervals(n));
    }
    let h = (b - a) / n as f64;
    let mut sum = f(a) + f(b);
    for i in 1..n {
        let weight = if i % 2 == 1 { 4.0 } else { 2.0 };
        sum += weight * f(a + i as f64 * h);
    }
    Ok(sum * h / 3.0)
}

/// Newton's method for f(x) = 0. Returns the root and the number of steps taken.
pub fn newton<F, D>(
    f: F,
    df: D,
    x0: f64,
    tol: f64,
    max_iter: usize,
) -> Result<(f64, usize), CalcError>
where
    F: Fn(f64) -> f64,
    D: Fn(f64) -> f64,
{
    let mut x = x0;
    for it in 1..=max_iter {
        let slope = df(x);
        if slope == 0.0 {
            return Err(CalcError::ZeroDerivative { x });
        }
        let step = f(x) / slope;
        if !step.is_finite() {
            return Err(CalcError::NonFinite { x });
        }
        x -= step;
        if step.abs() <= tol * x.abs().max(1.0) {
            return Ok((x, it));
        }
    }
    Err(CalcError::NoConvergence {
        iterations: max_iter,
        last: x,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn derivative_of_known_functions() {
        let h = default_step(1.0);
        assert!((derivative(f64::sin, 0.0, h) - 1.0).abs() < 1e-9);
        assert!((derivative(f64::exp, 1.0, h) - std::f64::consts::E).abs() < 1e-9);
        let sigmoid = |z: f64| 1.0 / (1.0 + (-z).exp());
        let s = sigmoid(0.3);
        assert!((derivative(sigmoid, 0.3, h) - s * (1.0 - s)).abs() < 1e-10);
    }

    #[test]
    fn gradient_and_check() {
        let f = |v: &[f64]| v[0] * v[0] + 3.0 * v[1] * v[1];
        let g = gradient(f, &[1.0, 1.0]);
        assert!((g[0] - 2.0).abs() < 1e-8 && (g[1] - 6.0).abs() < 1e-8);
        let good = |v: &[f64]| vec![2.0 * v[0], 6.0 * v[1]];
        let bad = |v: &[f64]| vec![2.0 * v[0], 3.0 * v[1]]; // a typical bug: forgot the factor 2
        assert!(gradient_check(f, good, &[0.7, -1.3]) < 1e-9);
        assert!(gradient_check(f, bad, &[0.7, -1.3]) > 0.1);
    }

    #[test]
    fn simpson_rule() {
        let cubic = simpson(|x| x * x * x - x, 0.0, 2.0, 2).unwrap();
        assert!((cubic - 2.0).abs() < 1e-12); // exact: 4 - 2
        let gauss = simpson(|x| (-x * x).exp(), -8.0, 8.0, 1000).unwrap();
        assert!((gauss - std::f64::consts::PI.sqrt()).abs() < 1e-12);
        assert_eq!(simpson(|x| x, 0.0, 1.0, 3), Err(CalcError::BadIntervals(3)));
    }

    #[test]
    fn newton_method() {
        let (root, steps) = newton(|x| x * x - 2.0, |x| 2.0 * x, 1.0, 1e-15, 50).unwrap();
        assert!((root - 2f64.sqrt()).abs() < 1e-15);
        assert!(steps <= 6);
        // Starting where the derivative is zero must be reported, not divided by zero.
        assert_eq!(
            newton(|x| x * x - 2.0, |x| 2.0 * x, 0.0, 1e-12, 50),
            Err(CalcError::ZeroDerivative { x: 0.0 })
        );
    }
}
