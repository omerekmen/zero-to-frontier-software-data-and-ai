# 0.5 The ML Recipe

[Contents](../README.md) · [Part 0](README.md) · [← 0.4 The map of the field](04-the-map-of-the-field.md) · [0.6 Learning as function approximation →](06-learning-as-function-approximation.md) · [Code](code/)

Every machine-learning method, from a straight-line fit to a large language model, is assembled from the same five parts: data, a model, a loss, an optimizer, and an evaluation. Learn to name these five parts in any method, and every later chapter becomes a variation on one theme.

## Level map

The L1–L2 layers need no background beyond chapter [0.4](04-the-map-of-the-field.md). The L3 layer uses basic calculus and probability (chapters [1.4](../part-01-mathematical-foundations/04-calculus.md) and [1.7](../part-01-mathematical-foundations/07-probability.md)) and some Rust (chapter [2.7](../part-02-programming-and-tools/07-rust-from-zero.md)).

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea | Name the five parts of any learning method |
| L2 | + Three examples, Python | Write a training loop with each part explicit, and use validation correctly |
| L3 | + Formal view, Rust | State empirical risk minimization, split error into its three sources, design swappable components |
| L4–L6 | + Production, ownership, frontier | Diagnose which part is failing in a live system, and see how the recipe scales to foundation models |

## [L1] The big idea

![Every learning method combines the same five parts. The ML recipe · 5 parts and an improvement loop](images/05-1-every-learning-method-combines-the-same.png)

*The ML recipe · 5 parts and an improvement loop*

Think of a student learning to estimate the price of a used car. They study past sales (**data**). They decide what kind of rule to use, say "start from a base price and subtract an amount per year of age" (**model**). They measure how far their estimates fall from the real prices (**loss**). They adjust the base price and the yearly amount to shrink that gap (**optimizer**). Finally, they test themselves on cars they have not seen before (**evaluation**): doing well only on cars they studied would prove nothing.

1. **Data:** examples of the task. They are split into a *training* set to learn from, a *validation* set to make choices with, and a *test* set used once, at the end.
2. **Model:** a family of candidate functions with adjustable *parameters*. A straight line has two (slope and intercept); a large language model has billions.
3. **Loss:** a number that measures how wrong the model is on the data. Choosing the loss is choosing what "good" means.
4. **Optimizer:** the procedure that adjusts the parameters to lower the loss, usually by following the gradient downhill (chapter [1.9](../part-01-mathematical-foundations/09-optimization.md)).
5. **Evaluation:** a measurement on data the model never trained on, which is the only honest estimate of how it will perform in use.

When the result is not good enough, you go around the loop: better or more data, a different model, a loss that captures what you actually want. In practice, most of the time goes into the data.

## [L2] The recipe in three examples

The same five parts describe a method from chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md), one from chapter [12.3](../part-12-classical-machine-learning/03-logistic-regression-and-glms/README.md) and one from Part XVI.

| Part | Linear regression (12.1) | Spam classifier (12.3) | Large language model (Part XVI) |
| --- | --- | --- | --- |
| Data | Houses with features and sale prices | Emails labeled spam or not spam | Trillions of words of text, then human demonstrations and preferences |
| Model | A weighted sum of features | Logistic regression: a weighted sum passed through a sigmoid | A Transformer network with billions of parameters |
| Loss | Mean squared error | Cross-entropy | Cross-entropy on the next token; later, a reward signal |
| Optimizer | A closed-form solution, or gradient descent | Gradient descent | Adam-style optimizers on thousands of GPUs |
| Evaluation | RMSE on held-out houses | Precision and recall on held-out emails | Benchmarks, human ratings, safety tests |

## [L2] Python: the five parts, made explicit

A logistic-regression classifier written so that each part sits in its own block. It also shows the right way to use the three data splits: choose the regularization strength on the validation set, then measure on the test set once. Tested with Python 3.13 and NumPy 2.5.3; the output shown is real.

```python
"""The five parts of the ML recipe, made explicit (file: recipe.py)."""
import numpy as np

# 1) DATA: a synthetic two-class problem, split into train / validation / test
rng = np.random.default_rng(seed=0)
n = 600
X = rng.normal(size=(n, 2))
true_w, true_b = np.array([2.0, -1.0]), 0.5
p_true = 1 / (1 + np.exp(-(X @ true_w + true_b)))
y = (rng.random(n) < p_true).astype(float)
idx = rng.permutation(n)
train, val, test = idx[:400], idx[400:500], idx[500:]


# 2) MODEL: a family of functions, indexed by parameters (w, b)
def predict_proba(params, X):
    w, b = params
    return 1 / (1 + np.exp(-(X @ w + b)))


# 3) LOSS: how wrong the model is (cross-entropy), plus an L2 penalty on w
def loss(params, X, y, lam):
    p = np.clip(predict_proba(params, X), 1e-12, 1 - 1e-12)
    w, _ = params
    return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)) + lam * np.sum(w ** 2)


def gradient(params, X, y, lam):
    w, _ = params
    err = predict_proba(params, X) - y
    return X.T @ err / len(y) + 2 * lam * w, err.mean()


# 4) OPTIMIZER: plain gradient descent
def fit(X, y, lam, lr=0.5, steps=2000):
    params = (np.zeros(X.shape[1]), 0.0)
    for _ in range(steps):
        gw, gb = gradient(params, X, y, lam)
        params = (params[0] - lr * gw, params[1] - lr * gb)
    return params


# 5) EVALUATION: accuracy on data the model never trained on
def accuracy(params, X, y):
    return np.mean((predict_proba(params, X) >= 0.5) == y)


# Choose the penalty strength on the validation set, then use the test set once
results = {lam: fit(X[train], y[train], lam) for lam in [0.0, 0.01, 0.1, 1.0]}
for lam, params in results.items():
    print(f"lambda={lam:<5} train loss={loss(params, X[train], y[train], lam):.3f}  "
          f"val acc={accuracy(params, X[val], y[val]):.3f}")
best = max(results, key=lambda lam: accuracy(results[lam], X[val], y[val]))
w, b = results[best]
print(f"chosen lambda={best}: w={np.round(w, 2)}, b={b:.2f}, "
      f"test acc={accuracy(results[best], X[test], y[test]):.3f}")
```

```text
lambda=0.0   train loss=0.427  val acc=0.770
lambda=0.01  train loss=0.469  val acc=0.760
lambda=0.1   train loss=0.580  val acc=0.760
lambda=1.0   train loss=0.668  val acc=0.580
chosen lambda=0.0: w=[ 2.24 -0.93], b=0.51, test acc=0.800
```

**Reading it.** The learned parameters (2.24, −0.93, 0.51) are close to the true ones (2, −1, 0.5). Accuracy tops out near 80% not because the model is poor but because the data is noisy: labels were drawn at random from the true probabilities, so some points near the boundary are inherently unpredictable. Here the validation set preferred no penalty, which is common when the model is simple and the data plentiful; with many features and few examples, a penalty usually wins (chapter [12.2](../part-12-classical-machine-learning/02-regularization/README.md)). The test set was used exactly once, after every choice was made, so its 80% is an honest estimate.

## [L3] The formal view

### Empirical risk minimization

What we want is low *risk*: the expected loss on new examples from the data distribution P. We cannot compute it, because P is unknown, so we minimize the *empirical risk*, the average loss on the training set, usually plus a penalty Ω that discourages overly complex models:

```math
R(f) = \mathbb{E}_{(\mathbf{x}, y) \sim P}\big[\ell(f(\mathbf{x}), y)\big], \qquad \hat{R}_n(f) = \frac{1}{n}\sum_{i=1}^{n} \ell(f(\mathbf{x}_i), y_i), \qquad \hat{f} = \arg\min_{f \in \mathcal{F}} \; \hat{R}_n(f) + \lambda\,\Omega(f)
```

The five parts map onto this formula: the data defines R̂, the model is the family 𝓕, the loss is ℓ (with Ω and λ), the optimizer computes the argmin, and evaluation estimates R(f̂) on held-out data. The gap R(f̂) − R̂(f̂) between test and training performance is the *generalization gap*, the central subject of chapter [0.6](06-learning-as-function-approximation.md).

### Three sources of error

Let f\* be the best possible predictor, f\_𝓕 the best one inside the model family, fₙ the exact minimizer of the empirical risk on n examples, and f̃ₙ what the optimizer actually returns. The excess error splits into three parts (Bottou and Bousquet, "The Tradeoffs of Large Scale Learning", NeurIPS 2007):

```math
\underbrace{R(\tilde{f}_n) - R(f^{\ast})}_{\text{excess error}} = \underbrace{R(f_{\mathcal{F}}) - R(f^{\ast})}_{\text{approximation}} + \underbrace{R(f_n) - R(f_{\mathcal{F}})}_{\text{estimation}} + \underbrace{R(\tilde{f}_n) - R(f_n)}_{\text{optimization}}
```

- **Approximation error** shrinks as the model family grows richer.
- **Estimation error** grows with the family's richness and shrinks with more data.
- **Optimization error** shrinks with more computation.

With a fixed compute budget, it can pay to optimize less precisely on more data. That trade-off is why stochastic gradient descent, which takes cheap, noisy steps, dominates large-scale learning.

### Parameters and hyperparameters

*Parameters* (weights) are learned by the optimizer. *Hyperparameters* are choices made outside it: the model family, λ, the learning rate, the number of steps. Hyperparameters are chosen on the validation set, or by cross-validation (rotating which part of the data plays the validation role, chapter [3.6](../part-03-data/06-splitting-and-validation.md)), never on the test set. Choosing them on the test set turns it into a second training set and makes the final number optimistic.

## [L3] Rust: swappable parts

In Rust, the recipe maps naturally onto traits: `Model`, `Loss` and `Optimizer` are independent, and one generic `train` function combines any three implementations. The example swaps squared loss for the robust Huber loss on data with gross outliers. Built with Rust 1.97 and no dependencies; three tests (in the [code bundle](code/)) pass and clippy reports no warnings.

```rust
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
```

The program generates y = 3x − 1 plus small noise, adds a gross outlier (+20) to every 20th training point, and evaluates on clean test data:

```rust
use recipe_rs::{Huber, Linear, Momentum, Sgd, Squared, mean_loss, train};

fn main() {
    // DATA: y = 3x - 1 plus small noise; every 20th training point is a gross outlier.
    let mut state: u64 = 7;
    let mut uniform = move || {
        state ^= state << 13;
        state ^= state >> 7;
        state ^= state << 17;
        (state >> 11) as f64 / (1u64 << 53) as f64 * 2.0 - 1.0 // in [-1, 1)
    };
    let make = |n: usize, outliers: bool, u: &mut dyn FnMut() -> f64| {
        let xs: Vec<Vec<f64>> = (0..n).map(|_| vec![u()]).collect();
        let ys: Vec<f64> = xs
            .iter()
            .enumerate()
            .map(|(i, x)| {
                3.0 * x[0] - 1.0 + 0.1 * u() + if outliers && i % 20 == 0 { 20.0 } else { 0.0 }
            })
            .collect();
        (xs, ys)
    };
    let (train_x, train_y) = make(200, true, &mut uniform);
    let (test_x, test_y) = make(200, false, &mut uniform);

    // MODEL + LOSS + OPTIMIZER: swap any part without touching the others.
    let mut a = Linear::new(1);
    train(
        &mut a,
        &Squared,
        &mut Sgd { lr: 0.1 },
        &train_x,
        &train_y,
        3_000,
    );
    let mut b = Linear::new(1);
    train(
        &mut b,
        &Huber { delta: 1.0 },
        &mut Sgd { lr: 0.5 },
        &train_x,
        &train_y,
        3_000,
    );
    let mut c = Linear::new(1);
    train(
        &mut c,
        &Huber { delta: 1.0 },
        &mut Momentum::new(0.1, 0.9),
        &train_x,
        &train_y,
        3_000,
    );

    // EVALUATION: squared error on clean test data.
    for (name, m) in [
        ("squared loss + SGD", &a),
        ("Huber loss + SGD", &b),
        ("Huber loss + momentum", &c),
    ] {
        println!(
            "{name:22} intercept = {:6.3}, slope = {:5.3}, test MSE = {:.4}",
            m.params[0],
            m.params[1],
            mean_loss(m, &Squared, &test_x, &test_y)
        );
    }
}
```

```text
squared loss + SGD     intercept = -0.003, slope = 2.978, test MSE = 0.9981
Huber loss + SGD       intercept = -0.951, slope = 2.998, test MSE = 0.0055
Huber loss + momentum  intercept = -0.951, slope = 2.998, test MSE = 0.0055
```

**Reading it.** Ten outliers of +20 among 200 points drag the squared-loss intercept from −1 up to about 0, a shift of 10 × 20 / 200 = 1, and the test error is about 180 times worse. The Huber loss caps each point's influence, so the outliers barely move the fit. Changing one part of the recipe, the loss, changed the outcome completely, without touching the model, the optimizer or the data. Momentum reached the same answer; its advantage shows on harder, badly conditioned problems (chapter 13.6).

## [L4] Where each part fails in production

When a model disappoints, ask which of the five parts is failing. Each has typical failures with recognizable symptoms.

| Part | Typical failure | Symptom | Fix |
| --- | --- | --- | --- |
| Data | Leakage, label noise, sampling bias, drift, training–serving skew | Strong offline results, weak live results | Time-based splits, data validation, shared feature pipelines, monitoring |
| Model | Too simple (underfitting) or too flexible (overfitting) | Training error stays high, or a large gap between training and test error | Change the model family, add features, regularize |
| Loss | Optimizes a proxy instead of the goal; ignores class imbalance or error costs | The metric improves, the business outcome does not | Align the loss with the real objective; weight classes; add constraints |
| Optimizer | Divergence, slow convergence, sensitivity to random seeds | Loss becomes NaN, plateaus early, or varies run to run | Tune the learning rate and schedule, scale features, clip gradients, fix seeds |
| Evaluation | A reused test set, the wrong metric, an unrepresentative test set | Production performance below what was reported | Fresh hold-out sets, metrics per data slice, online A/B tests |

## [L5] Who owns each part

In an organization, the five parts usually belong to different people, and many failures happen at the hand-offs.

| Part | Usual owners | The question they must answer |
| --- | --- | --- |
| Data | Data engineers, domain experts, labeling teams | Is this data representative, correct and legally usable? |
| Model | ML engineers and scientists | Is this the simplest family that does the job? |
| Loss | Product owners together with ML | Does lowering this number move the outcome we care about? |
| Optimizer | ML engineers and the training-platform team | Is training reliable, reproducible and affordable? |
| Evaluation | ML, product, and independent reviewers for high-stakes uses | Would we be comfortable if the live results matched this test? |

The biggest lever on a team's results is often iteration speed: how many times per week it can go around the loop. Investments in data tooling, fast training and automated evaluation pay off across every project.

## [L6] The recipe in foundation models

The five parts still apply at the frontier, but their relative importance has shifted.

- **Data is the main lever.** Model families have converged, so much of the difference between frontier models comes from data: filtering, deduplication, the mixture of sources, and increasingly synthetic data generated by other models.
- **Models have converged** on Transformer variants, including mixture-of-experts designs (chapter 14.10).
- **Losses come in stages:** next-token cross-entropy for pretraining, then supervised fine-tuning, then reward-based objectives from human preferences or verifiable outcomes (chapters 16.11 and 16.12).
- **Optimizers** are Adam-style methods run across thousands of accelerators, where stability at scale is an engineering discipline of its own (chapter 16.10).
- **Evaluation is the bottleneck.** Benchmarks saturate quickly, test data leaks into training data, and measuring reliability over long agentic tasks is an open problem (chapter 16.16).

One more twist: with in-context learning, part of the optimization happens inside the trained model's forward pass, as it adapts to examples in the prompt (see the Frontier layer of chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md)).

## Summary

- Every learning method combines data, a model, a loss, an optimizer and an evaluation.
- Training minimizes empirical risk on the training set; what matters is risk on new data, estimated on a held-out test set used once.
- Excess error splits into approximation (model too limited), estimation (too little data for the model) and optimization (search not finished).
- Choose hyperparameters on validation data, never on the test set.
- When results disappoint, find the failing part; most often it is the data or the loss.

## Exercises

1. **L1.** Name the five parts for a weather app that predicts tomorrow's temperature.
2. **L2.** In `recipe.py`, add an evaluation of the training-set accuracy and compare it with test accuracy. What does the gap tell you?
3. **L2.** Change `recipe.py` to choose the learning rate as well as λ on the validation set.
4. **L3.** For a model family that grows richer (say, polynomials of increasing degree), sketch how approximation and estimation error change, and where their sum is smallest.
5. **L3.** Add an absolute-error loss to the Rust crate and compare it with Huber loss on the outlier data.
6. **L4.** A recommender improved its offline accuracy by 5% but live engagement fell. List one plausible cause for each of the five parts.
7. **L5.** Draw up an ownership table like the one above for a real or imagined project, and identify the riskiest hand-off.
8. **L6.** Explain why, at a fixed compute budget, it can be better to train a model for less time on more data.

## Interview questions

**L2. Why do we need separate validation and test sets?** The validation set is used to make choices, so it is gradually fitted; the test set, used once at the end, is the only unbiased estimate of performance. Reusing the test set for decisions turns it into training data.

**L3. What is empirical risk minimization, and what can go wrong with it?** Minimizing average training loss over a model family, as a stand-in for expected loss on new data. With a rich family and little data it overfits; regularization, more data, or a simpler family control the gap.

**L4. Your model looks great offline and poor in production. Where do you look first?** Data: leakage in the offline evaluation, training–serving skew, or drift since training. Then evaluation: whether the test set represents live traffic and whether the metric matches the business goal.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1–L2 | James and colleagues, [*An Introduction to Statistical Learning*](https://statlearning.com), chapter 2 | Training versus test error, and the bias–variance trade-off, gently |
| L3 | Murphy, [*Probabilistic Machine Learning: An Introduction*](https://probml.github.io/pml-book/book1.html), chapters 4 and 5 | Empirical risk minimization and decision theory, rigorously |
| L4 | Bottou and Bousquet, "The Tradeoffs of Large Scale Learning" (NeurIPS 2007) | The approximation–estimation–optimization decomposition and why SGD wins at scale |
| L5 | Chip Huyen, *Designing Machine Learning Systems* | The recipe inside a real organization and production system |

---

[Contents](../README.md) · [Part 0](README.md) · [← 0.4 The map of the field](04-the-map-of-the-field.md) · [0.6 Learning as function approximation →](06-learning-as-function-approximation.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
