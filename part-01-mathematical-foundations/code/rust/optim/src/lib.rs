//! Chapter 1.9: optimizers (SGD with momentum, Nesterov, Adam, AdamW),
//! a backtracking line search, and L-BFGS.

use std::collections::VecDeque;

/// A differentiable function to minimize.
pub trait Objective {
    fn dim(&self) -> usize;
    /// Returns f(x) and writes the gradient into `grad`.
    fn value_grad(&self, x: &[f64], grad: &mut [f64]) -> f64;
}

/// An update rule: given the gradient at x, move x in place.
pub trait Optimizer {
    fn step(&mut self, x: &mut [f64], grad: &[f64]);
}

pub fn dot(a: &[f64], b: &[f64]) -> f64 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}

pub fn norm(a: &[f64]) -> f64 {
    dot(a, a).sqrt()
}

/// SGD with optional momentum, in the form PyTorch uses:
/// v <- momentum * v + g, then x <- x - lr * v (heavy ball)
/// or x <- x - lr * (g + momentum * v) (Nesterov).
pub struct Sgd {
    pub lr: f64,
    pub momentum: f64,
    pub nesterov: bool,
    velocity: Vec<f64>,
}

impl Sgd {
    pub fn new(dim: usize, lr: f64, momentum: f64, nesterov: bool) -> Self {
        Sgd {
            lr,
            momentum,
            nesterov,
            velocity: vec![0.0; dim],
        }
    }
}

impl Optimizer for Sgd {
    fn step(&mut self, x: &mut [f64], grad: &[f64]) {
        for ((xi, vi), &gi) in x.iter_mut().zip(self.velocity.iter_mut()).zip(grad) {
            *vi = self.momentum * *vi + gi;
            let direction = if self.nesterov {
                gi + self.momentum * *vi
            } else {
                *vi
            };
            *xi -= self.lr * direction;
        }
    }
}

/// Adam (Kingma and Ba, 2015) with bias correction. A nonzero `weight_decay`
/// gives AdamW: the decay is applied to x directly, not added to the gradient.
pub struct Adam {
    pub lr: f64,
    pub beta1: f64,
    pub beta2: f64,
    pub eps: f64,
    pub weight_decay: f64,
    m: Vec<f64>,
    v: Vec<f64>,
    t: i32,
}

impl Adam {
    pub fn new(dim: usize, lr: f64) -> Self {
        Adam {
            lr,
            beta1: 0.9,
            beta2: 0.999,
            eps: 1e-8,
            weight_decay: 0.0,
            m: vec![0.0; dim],
            v: vec![0.0; dim],
            t: 0,
        }
    }

    pub fn with_weight_decay(mut self, weight_decay: f64) -> Self {
        self.weight_decay = weight_decay;
        self
    }
}

impl Optimizer for Adam {
    fn step(&mut self, x: &mut [f64], grad: &[f64]) {
        self.t += 1;
        let bc1 = 1.0 - self.beta1.powi(self.t);
        let bc2 = 1.0 - self.beta2.powi(self.t);
        for (((xi, mi), vi), &gi) in x
            .iter_mut()
            .zip(self.m.iter_mut())
            .zip(self.v.iter_mut())
            .zip(grad)
        {
            *xi -= self.lr * self.weight_decay * *xi;
            *mi = self.beta1 * *mi + (1.0 - self.beta1) * gi;
            *vi = self.beta2 * *vi + (1.0 - self.beta2) * gi * gi;
            *xi -= self.lr * (*mi / bc1) / ((*vi / bc2).sqrt() + self.eps);
        }
    }
}

/// Where an optimizer run ended.
#[derive(Debug, Clone)]
pub struct Outcome {
    pub x: Vec<f64>,
    pub value: f64,
    pub iterations: usize,
    pub evaluations: usize,
}

/// Runs `opt` from `x0` until f(x) <= target or `max_iter` updates.
pub fn run<O: Objective, P: Optimizer>(
    obj: &O,
    opt: &mut P,
    x0: &[f64],
    target: f64,
    max_iter: usize,
) -> Outcome {
    let mut x = x0.to_vec();
    let mut g = vec![0.0; obj.dim()];
    for k in 0..max_iter {
        let f = obj.value_grad(&x, &mut g);
        if f <= target {
            return Outcome {
                x,
                value: f,
                iterations: k,
                evaluations: k + 1,
            };
        }
        opt.step(&mut x, &g);
    }
    let value = obj.value_grad(&x, &mut g);
    Outcome {
        x,
        value,
        iterations: max_iter,
        evaluations: max_iter + 1,
    }
}

/// Armijo backtracking: tries t = t0, t0/2, t0/4, ... until
/// f(x + t d) <= f(x) + c t g^T d. Writes the accepted point and its gradient
/// into `x_new` and `g_new`; returns (t, f(x + t d), evaluations), or None if
/// d is not a descent direction or no step is accepted.
#[allow(clippy::too_many_arguments)]
pub fn backtracking<O: Objective>(
    obj: &O,
    x: &[f64],
    f: f64,
    g: &[f64],
    d: &[f64],
    t0: f64,
    x_new: &mut [f64],
    g_new: &mut [f64],
) -> Option<(f64, f64, usize)> {
    const C: f64 = 1e-4;
    let slope = dot(g, d);
    if slope >= 0.0 {
        return None;
    }
    let mut t = t0;
    for evals in 1..=60 {
        for ((xn, &xi), &di) in x_new.iter_mut().zip(x).zip(d) {
            *xn = xi + t * di;
        }
        let f_new = obj.value_grad(x_new, g_new);
        if f_new <= f + C * t * slope {
            return Some((t, f_new, evals));
        }
        t *= 0.5;
    }
    None
}

/// L-BFGS with `memory` correction pairs and the Armijo line search above.
/// Stops when the gradient norm falls below `grad_tol`, or when a step lowers f
/// by less than 1e-15 relative to |f| (the limit of double precision).
pub fn lbfgs<O: Objective>(
    obj: &O,
    x0: &[f64],
    memory: usize,
    grad_tol: f64,
    max_iter: usize,
) -> Outcome {
    let n = obj.dim();
    let mut x = x0.to_vec();
    let mut g = vec![0.0; n];
    let mut f = obj.value_grad(&x, &mut g);
    let mut evaluations = 1;
    let (mut x_new, mut g_new) = (vec![0.0; n], vec![0.0; n]);
    let mut pairs: VecDeque<(Vec<f64>, Vec<f64>, f64)> = VecDeque::with_capacity(memory); // (s, y, 1 / y^T s)
    for k in 0..max_iter {
        if norm(&g) <= grad_tol {
            return Outcome {
                x,
                value: f,
                iterations: k,
                evaluations,
            };
        }
        // two-loop recursion: q <- H g, with H the implied inverse-Hessian approximation
        let mut q = g.clone();
        let mut alpha = vec![0.0; pairs.len()];
        for (i, (s, y, rho)) in pairs.iter().enumerate().rev() {
            alpha[i] = rho * dot(s, &q);
            q.iter_mut()
                .zip(y)
                .for_each(|(qj, yj)| *qj -= alpha[i] * yj);
        }
        let gamma = match pairs.back() {
            Some((s, y, _)) => dot(s, y) / dot(y, y),
            None => 1.0 / norm(&g), // first step: unit length along -g
        };
        q.iter_mut().for_each(|qj| *qj *= gamma);
        for (i, (s, y, rho)) in pairs.iter().enumerate() {
            let beta = rho * dot(y, &q);
            q.iter_mut()
                .zip(s)
                .for_each(|(qj, sj)| *qj += (alpha[i] - beta) * sj);
        }
        let d: Vec<f64> = q.iter().map(|v| -v).collect();
        let Some((_, f_next, evals)) =
            backtracking(obj, &x, f, &g, &d, 1.0, &mut x_new, &mut g_new)
        else {
            break;
        };
        evaluations += evals;
        let s: Vec<f64> = x_new.iter().zip(&x).map(|(a, b)| a - b).collect();
        let y: Vec<f64> = g_new.iter().zip(&g).map(|(a, b)| a - b).collect();
        let sy = dot(&s, &y);
        if sy > 1e-10 * norm(&s) * norm(&y) {
            // keep only pairs with positive curvature, so H stays positive definite
            if pairs.len() == memory {
                pairs.pop_front();
            }
            pairs.push_back((s, y, 1.0 / sy));
        }
        std::mem::swap(&mut x, &mut x_new);
        std::mem::swap(&mut g, &mut g_new);
        let stalled = f - f_next <= 1e-15 * f.abs().max(1.0);
        f = f_next;
        if stalled {
            return Outcome {
                x,
                value: f,
                iterations: k + 1,
                evaluations,
            };
        }
    }
    Outcome {
        x,
        value: f,
        iterations: max_iter,
        evaluations,
    }
}

/// f(x) = 1/2 sum_i a_i x_i^2.
pub struct Quadratic {
    pub diag: Vec<f64>,
}

impl Objective for Quadratic {
    fn dim(&self) -> usize {
        self.diag.len()
    }
    fn value_grad(&self, x: &[f64], grad: &mut [f64]) -> f64 {
        for ((gi, &ai), &xi) in grad.iter_mut().zip(&self.diag).zip(x) {
            *gi = ai * xi;
        }
        0.5 * self.diag.iter().zip(x).map(|(a, v)| a * v * v).sum::<f64>()
    }
}

/// Extended Rosenbrock (Moré, Garbow and Hillstrom, 1981): n/2 independent copies of
/// 100 (x_{2i+1} - x_{2i}^2)^2 + (1 - x_{2i})^2. n must be even; minimum 0 at all ones.
pub struct Rosenbrock {
    pub n: usize,
}

impl Objective for Rosenbrock {
    fn dim(&self) -> usize {
        self.n
    }
    fn value_grad(&self, x: &[f64], grad: &mut [f64]) -> f64 {
        let mut f = 0.0;
        // as_chunks views the slices as [f64; 2] pairs, so each pair destructures by name.
        let (pairs, grads) = (x.as_chunks::<2>().0, grad.as_chunks_mut::<2>().0);
        for (&[x0, x1], g) in pairs.iter().zip(grads) {
            let (a, b) = (x1 - x0 * x0, 1.0 - x0);
            f += 100.0 * a * a + b * b;
            *g = [-400.0 * x0 * a - 2.0 * b, 200.0 * a];
        }
        f
    }
}

/// Mean logistic loss with L2 penalty lam/2 |w|^2; `features` is row-major n x d.
pub struct Logistic {
    pub features: Vec<f64>,
    pub labels: Vec<f64>,
    pub d: usize,
    pub lam: f64,
}

impl Logistic {
    /// n points in d dimensions with standard normal features and labels drawn from a logistic model.
    pub fn synthetic(n: usize, d: usize, lam: f64, rng: &mut prob::Rng) -> Self {
        let w_true: Vec<f64> = (0..d).map(|_| rng.normal()).collect();
        let features: Vec<f64> = (0..n * d).map(|_| rng.normal()).collect();
        let labels = features
            .chunks(d)
            .map(|row| {
                let p = 1.0 / (1.0 + (-dot(row, &w_true)).exp());
                if rng.uniform() < p { 1.0 } else { 0.0 }
            })
            .collect();
        Logistic {
            features,
            labels,
            d,
            lam,
        }
    }
}

impl Objective for Logistic {
    fn dim(&self) -> usize {
        self.d
    }
    fn value_grad(&self, w: &[f64], grad: &mut [f64]) -> f64 {
        let n = self.labels.len() as f64;
        grad.iter_mut()
            .zip(w)
            .for_each(|(g, wi)| *g = self.lam * wi);
        let mut loss = 0.0;
        for (row, &y) in self.features.chunks(self.d).zip(&self.labels) {
            let z = dot(row, w);
            loss += z.max(0.0) + (-z.abs()).exp().ln_1p() - y * z; // log(1 + e^z) - y z, computed stably
            let r = (1.0 / (1.0 + (-z).exp()) - y) / n;
            grad.iter_mut().zip(row).for_each(|(g, xi)| *g += r * xi);
        }
        loss / n + 0.5 * self.lam * dot(w, w)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn check_gradient<O: Objective>(obj: &O, x: &[f64]) -> f64 {
        let mut g = vec![0.0; obj.dim()];
        let mut scratch = vec![0.0; obj.dim()];
        obj.value_grad(x, &mut g);
        let h = 1e-6;
        let mut worst: f64 = 0.0;
        for i in 0..x.len() {
            let (mut xp, mut xm) = (x.to_vec(), x.to_vec());
            xp[i] += h;
            xm[i] -= h;
            let fd =
                (obj.value_grad(&xp, &mut scratch) - obj.value_grad(&xm, &mut scratch)) / (2.0 * h);
            worst = worst.max((fd - g[i]).abs() / (1.0 + g[i].abs()));
        }
        worst
    }

    #[test]
    fn gradients_match_finite_differences() {
        let mut rng = prob::Rng::seed(1);
        let logistic = Logistic::synthetic(50, 4, 0.1, &mut rng);
        assert!(check_gradient(&logistic, &[0.3, -0.2, 0.5, 0.1]) < 1e-7);
        assert!(check_gradient(&Rosenbrock { n: 6 }, &[-1.2, 1.0, 0.5, 0.3, -0.7, 2.0]) < 1e-6);
    }

    #[test]
    fn heavy_ball_iteration_counts_match_the_python_layer() {
        // kappa = 100, eigenvalues 1 and 100, start (1, 1), stop when f <= 1e-10 f(x0)
        let q = Quadratic {
            diag: vec![1.0, 100.0],
        };
        let (l, mu) = (100.0_f64, 1.0_f64);
        let target = 1e-10 * 50.5;
        let mut gd = Sgd::new(2, 2.0 / (l + mu), 0.0, false);
        assert_eq!(
            run(&q, &mut gd, &[1.0, 1.0], target, 10_000).iterations,
            576
        );
        let beta = ((l.sqrt() - mu.sqrt()) / (l.sqrt() + mu.sqrt())).powi(2);
        let mut hb = Sgd::new(2, 4.0 / (l.sqrt() + mu.sqrt()).powi(2), beta, false);
        assert_eq!(run(&q, &mut hb, &[1.0, 1.0], target, 10_000).iterations, 83);
    }

    #[test]
    fn adam_first_step_has_length_lr_per_coordinate_and_adamw_decays() {
        let mut adam = Adam::new(3, 0.01);
        let mut x = vec![1.0, 1.0, 1.0];
        adam.step(&mut x, &[1e-6, 5.0, -300.0]); // bias correction: first step is lr * g / |g|
        assert!((x[0] - (1.0 - 0.01 * 1e-6 / (1e-6 + 1e-8))).abs() < 1e-12);
        assert!((x[1] - 0.99).abs() < 1e-9 && (x[2] - 1.01).abs() < 1e-9);
        let mut adamw = Adam::new(1, 0.1).with_weight_decay(0.5);
        let mut y = vec![2.0];
        for _ in 0..3 {
            adamw.step(&mut y, &[0.0]); // zero gradient: only the decoupled decay acts
        }
        assert!((y[0] - 2.0 * 0.95_f64.powi(3)).abs() < 1e-12);
    }

    #[test]
    fn backtracking_accepts_only_sufficient_decrease() {
        let r = Rosenbrock { n: 2 };
        let x = [-1.2, 1.0];
        let mut g = [0.0; 2];
        let f = r.value_grad(&x, &mut g);
        let d = [-g[0], -g[1]];
        let (mut xn, mut gn) = ([0.0; 2], [0.0; 2]);
        let (t, f_new, evals) = backtracking(&r, &x, f, &g, &d, 1.0, &mut xn, &mut gn).unwrap();
        assert!(f_new <= f + 1e-4 * t * dot(&g, &d));
        assert!(evals > 1 && t < 1.0); // a unit step along -g overshoots badly here
        assert!(backtracking(&r, &x, f, &g, &g, 1.0, &mut xn, &mut gn).is_none()); // ascent direction
    }

    #[test]
    fn lbfgs_solves_rosenbrock_and_logistic_regression() {
        let out = lbfgs(&Rosenbrock { n: 2 }, &[-1.2, 1.0], 10, 1e-10, 1_000);
        assert!(out.iterations < 100);
        assert!(out.x.iter().all(|v| (v - 1.0).abs() < 1e-8));
        let mut rng = prob::Rng::seed(7);
        let logistic = Logistic::synthetic(500, 10, 1e-3, &mut rng);
        let out = lbfgs(&logistic, &[0.0; 10], 10, 1e-8, 1_000);
        let mut g = [0.0; 10];
        logistic.value_grad(&out.x, &mut g);
        assert!(norm(&g) <= 1e-8 && out.iterations < 100);
        let tight = lbfgs(&logistic, &[0.0; 10], 10, 0.0, 1_000); // unreachable tolerance: stops on stalled f
        assert!(tight.iterations < 100 && (tight.value - out.value).abs() < 1e-14);
    }
}
