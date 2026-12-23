//! The ML recipe as Rust traits: model, loss and optimizer are separate,
//! swappable parts, and one generic `train` function combines them.

/// A family of functions indexed by parameters.
pub trait Model {
    fn predict(&self, x: &[f64]) -> f64;
    /// Gradient of the prediction with respect to each parameter.
    fn param_grad(&self, x: &[f64]) -> Vec<f64>;
    fn params_mut(&mut self) -> &mut [f64];
}

/// How wrong one prediction is.
pub trait Loss {
    fn value(&self, pred: f64, target: f64) -> f64;
    /// Derivative of the loss with respect to the prediction.
    fn derivative(&self, pred: f64, target: f64) -> f64;
}

/// A rule for updating parameters from a gradient.
pub trait Optimizer {
    fn step(&mut self, params: &mut [f64], grad: &[f64]);
}

/// Linear model: params[0] + params[1..] . x
pub struct Linear {
    pub params: Vec<f64>,
}

impl Linear {
    pub fn new(n_features: usize) -> Self {
        Self {
            params: vec![0.0; n_features + 1],
        }
    }
}

impl Model for Linear {
    fn predict(&self, x: &[f64]) -> f64 {
        self.params[0]
            + self.params[1..]
                .iter()
                .zip(x)
                .map(|(w, xi)| w * xi)
                .sum::<f64>()
    }
    fn param_grad(&self, x: &[f64]) -> Vec<f64> {
        std::iter::once(1.0).chain(x.iter().copied()).collect()
    }
    fn params_mut(&mut self) -> &mut [f64] {
        &mut self.params
    }
}

/// Squared error: punishes large mistakes heavily.
pub struct Squared;

impl Loss for Squared {
    fn value(&self, pred: f64, target: f64) -> f64 {
        (pred - target).powi(2)
    }
    fn derivative(&self, pred: f64, target: f64) -> f64 {
        2.0 * (pred - target)
    }
}

/// Huber loss: squared for small errors, linear for large ones (robust to outliers).
pub struct Huber {
    pub delta: f64,
}

impl Loss for Huber {
    fn value(&self, pred: f64, target: f64) -> f64 {
        let r = (pred - target).abs();
        if r <= self.delta {
            0.5 * r * r
        } else {
            self.delta * (r - 0.5 * self.delta)
        }
    }
    fn derivative(&self, pred: f64, target: f64) -> f64 {
        (pred - target).clamp(-self.delta, self.delta)
    }
}

/// Plain gradient descent.
pub struct Sgd {
    pub lr: f64,
}

impl Optimizer for Sgd {
    fn step(&mut self, params: &mut [f64], grad: &[f64]) {
        for (p, g) in params.iter_mut().zip(grad) {
            *p -= self.lr * g;
        }
    }
}

/// Gradient descent with momentum: steps follow a running average of gradients.
pub struct Momentum {
    pub lr: f64,
    pub beta: f64,
    velocity: Vec<f64>,
}

impl Momentum {
    pub fn new(lr: f64, beta: f64) -> Self {
        Self {
            lr,
            beta,
            velocity: Vec::new(),
        }
    }
}

impl Optimizer for Momentum {
    fn step(&mut self, params: &mut [f64], grad: &[f64]) {
        if self.velocity.len() != params.len() {
            self.velocity = vec![0.0; params.len()];
        }
        for ((p, g), v) in params.iter_mut().zip(grad).zip(self.velocity.iter_mut()) {
            *v = self.beta * *v + g;
            *p -= self.lr * *v;
        }
    }
}

/// Full-batch training: average the loss gradient over all examples, then step.
pub fn train<M: Model, L: Loss, O: Optimizer>(
    model: &mut M,
    loss: &L,
    opt: &mut O,
    xs: &[Vec<f64>],
    ys: &[f64],
    epochs: usize,
) {
    let n = xs.len() as f64;
    for _ in 0..epochs {
        let mut grad = vec![0.0; model.params_mut().len()];
        for (x, &y) in xs.iter().zip(ys) {
            let dl = loss.derivative(model.predict(x), y);
            for (g, dp) in grad.iter_mut().zip(model.param_grad(x)) {
                *g += dl * dp / n;
            }
        }
        opt.step(model.params_mut(), &grad);
    }
}

/// Average loss over a dataset: the evaluation step.
pub fn mean_loss<M: Model, L: Loss>(model: &M, loss: &L, xs: &[Vec<f64>], ys: &[f64]) -> f64 {
    xs.iter()
        .zip(ys)
        .map(|(x, &y)| loss.value(model.predict(x), y))
        .sum::<f64>()
        / xs.len() as f64
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn huber_gradient_is_clipped() {
        let h = Huber { delta: 1.0 };
        assert_eq!(h.derivative(10.0, 0.0), 1.0);
        assert_eq!(h.derivative(0.25, 0.0), 0.25);
    }

    #[test]
    fn recovers_a_line_from_clean_data() {
        let xs: Vec<Vec<f64>> = (0..21).map(|i| vec![-1.0 + 0.1 * i as f64]).collect();
        let ys: Vec<f64> = xs.iter().map(|x| 3.0 * x[0] - 1.0).collect();
        let mut model = Linear::new(1);
        train(&mut model, &Squared, &mut Sgd { lr: 0.1 }, &xs, &ys, 2_000);
        assert!((model.params[0] + 1.0).abs() < 1e-6 && (model.params[1] - 3.0).abs() < 1e-6);
    }

    #[test]
    fn momentum_reaches_the_same_answer() {
        let xs: Vec<Vec<f64>> = (0..21).map(|i| vec![-1.0 + 0.1 * i as f64]).collect();
        let ys: Vec<f64> = xs.iter().map(|x| 3.0 * x[0] - 1.0).collect();
        let mut model = Linear::new(1);
        train(
            &mut model,
            &Squared,
            &mut Momentum::new(0.05, 0.9),
            &xs,
            &ys,
            2_000,
        );
        assert!((model.params[1] - 3.0).abs() < 1e-6);
    }
}
