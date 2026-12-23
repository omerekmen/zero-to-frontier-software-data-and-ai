# 0.6 Learning as Function Approximation

[Contents](../README.md) · [Part 0](README.md) · [← 0.5 The ML recipe](05-the-ml-recipe.md) · [0.7 The AI landscape today →](07-the-ai-landscape-today.md) · [Code](code/)

Learning means finding a function that maps inputs to outputs, using only a finite set of examples, and the whole difficulty is *generalization*: doing well on examples never seen. A model that is too simple misses the pattern; one that is too flexible memorizes the noise. Every learning method manages this trade-off.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L2 | The big idea, key concepts | Explain underfitting, overfitting and generalization, and read a training-versus-test error curve |
| L3 | + Simulation | Measure bias and variance in code |
| L4 | + Theory | Derive the bias–variance decomposition and state the no-free-lunch theorem |
| L5–L6 | + Practice, frontier | Choose model capacity from learning curves, and explain why huge models can still generalize |

Prerequisites: chapter [0.5](05-the-ml-recipe.md), and for the L4 layer, expectation and variance (chapter [1.7](../part-01-mathematical-foundations/07-probability.md)).

## [L1] The big idea

Think of two students preparing for an exam. One memorizes the answers to past papers word for word; the other learns the underlying ideas. On the past papers, the memorizer scores perfectly. On a new exam, only the second student does well. A machine-learning model faces the same choice, and the new exam is the real world.

![Training error keeps falling, but test error is lowest at degree 3. Simulation run for this chapter (bias_variance.py): y = sin(2πx) + noise with sd 0.3](images/06-1-training-error-keeps-falling-but-test.png)

*Simulation run for this chapter (bias\_variance.py): y = sin(2πx) + noise with sd 0.3*

The chart fits curves of increasing flexibility (polynomials of degree 0 to 9) to 30 noisy points sampled from a smooth wave:

- **Too simple (left): underfitting.** A flat line or a straight line cannot follow the wave. Training and test errors are both high.
- **Just right (degree 3).** The curve follows the wave without chasing the noise; test error is lowest, close to the noise level that no model can beat.
- **Too flexible (right): overfitting.** The curve bends to pass near every training point, noise included. Training error keeps falling while test error explodes, reaching about 320 at degree 9.

The lesson holds for every model in this series: low error on the training data proves nothing. Only error on new data measures learning.

## [L2] Key concepts

- **Hypothesis space** (ℋ): the set of functions a model can represent, such as all polynomials of degree at most 3. Training picks one function from it.
- **Capacity:** how rich the hypothesis space is: the polynomial degree, the number of parameters, the depth of a network. Higher capacity can fit more patterns, including noise.
- **Generalization gap:** test error minus training error. Overfitting is a large gap.
- **Bias:** error from the model being unable to represent the truth, even with unlimited data. Underfitting models have high bias.
- **Variance:** error from the fitted model changing a lot when trained on a different sample of data. Overfitting models have high variance.
- **Inductive bias:** the assumptions that make a learner prefer some functions over others that fit the data equally well, such as smoothness, linearity, or (for image networks) the idea that nearby pixels matter together. Without some inductive bias, learning from finite data is impossible (the L4 layer explains why).
- **Occam's razor:** among explanations that fit the data, prefer the simpler one. Regularization, Bayesian priors and minimum description length are formal versions of this rule.
- **Interpolation and extrapolation:** predicting between the training examples is far safer than predicting outside their range.

### The levers you control

| Lever | Effect on bias | Effect on variance |
| --- | --- | --- |
| A more flexible model family | Lower | Higher |
| More training data | Unchanged | Lower |
| Stronger regularization (12.2) | Higher | Lower |
| More informative features | Lower | Depends on how many are added |
| Averaging many models (bagging, 12.9) | Unchanged | Lower |
| Stopping training early (13.8) | Higher | Lower |

More data is the only lever that reduces variance without raising bias, which is one reason data matters so much.

## [L3] Measuring bias and variance

Bias and variance are properties of a learning procedure across many possible training sets, so they can be measured by simulation: draw many training sets, fit a model to each, and look at how the predictions spread. This script produced the chart above. Tested with Python 3.13 and NumPy 2.5.3; the output is real.

```python
"""Underfitting, overfitting and the bias-variance decomposition (file: bias_variance.py).

Fit polynomials of increasing degree to 30 noisy samples of sin(2*pi*x),
repeat 500 times, and measure training error, test error, bias^2 and variance.
"""
import numpy as np

rng = np.random.default_rng(seed=0)
n_train, noise_sd, n_runs = 30, 0.3, 500
x_grid = np.linspace(0, 1, 200)                 # where bias and variance are measured
f_true = lambda x: np.sin(2 * np.pi * x)


def design(x, degree):
    """Polynomial features on x rescaled to [-1, 1] (better conditioned)."""
    return np.vander(2 * x - 1, degree + 1, increasing=True)


print("degree  train MSE  test MSE   bias^2  variance  bias^2+var+noise")
for degree in range(10):
    preds = np.empty((n_runs, x_grid.size))
    train_mse = np.empty(n_runs)
    for r in range(n_runs):
        x = rng.uniform(0, 1, n_train)
        y = f_true(x) + rng.normal(0, noise_sd, n_train)
        w, *_ = np.linalg.lstsq(design(x, degree), y, rcond=None)
        train_mse[r] = np.mean((design(x, degree) @ w - y) ** 2)
        preds[r] = design(x_grid, degree) @ w
    bias2 = np.mean((preds.mean(axis=0) - f_true(x_grid)) ** 2)
    variance = np.mean(preds.var(axis=0))
    # Test MSE on fresh noisy points at the grid inputs, averaged over runs
    y_test = f_true(x_grid) + rng.normal(0, noise_sd, (n_runs, x_grid.size))
    test_mse = np.mean((preds - y_test) ** 2)
    print(f"{degree:6d}  {train_mse.mean():9.3f}  {test_mse:8.3f}  {bias2:7.3f}  "
          f"{variance:8.3f}  {bias2 + variance + noise_sd ** 2:9.3f}")
```

```text
degree  train MSE  test MSE   bias^2  variance  bias^2+var+noise
     0      0.567     0.610    0.498     0.023      0.611
     1      0.261     0.314    0.200     0.023      0.314
     2      0.252     0.340    0.202     0.049      0.341
     3      0.081     0.112    0.005     0.017      0.112
     4      0.077     0.132    0.006     0.037      0.132
     5      0.071     0.144    0.000     0.054      0.144
     6      0.068     0.293    0.001     0.202      0.293
     7      0.068     0.538    0.000     0.449      0.539
     8      0.062     5.959    0.030     5.850      5.970
     9      0.059   319.871    1.093   318.614    319.796
```

**Reading it.**

- The last column, bias² + variance + noise (0.3² = 0.09), matches the measured test error to within 0.2% in every row (the small differences come from the finite number of simulated test points): the decomposition derived in the L4 layer, confirmed numerically.
- Bias² falls from 0.498 to almost zero by degree 3: a cubic can already represent one period of a sine wave well.
- Variance then takes over, from 0.017 at degree 3 to about 319 at degree 9. With only 30 points, a degree-9 polynomial swings wildly between and beyond the samples, especially near the edges of the interval.
- Training error never stops falling, because a more flexible family always fits the training sample at least as well.

## [L4] Theory

### The bias–variance decomposition

**Setting.** Targets are y = f(x) + ε, where f is the true function and the noise ε has mean 0 and variance σ², independent of everything else. A learning procedure trained on a random dataset D returns a predictor f̂\_D. Write f̄(x) = E\_D\[f̂\_D(x)\] for its average prediction over all possible training sets.

**Claim.** At any input x, the expected squared error on a new target splits into three non-negative parts:

```math
\mathbb{E}_{D,\varepsilon}\big[(y - \hat{f}_D(\mathbf{x}))^2\big] = \underbrace{\sigma^2}_{\text{noise}} + \underbrace{\big(f(\mathbf{x}) - \bar{f}(\mathbf{x})\big)^2}_{\text{bias}^2} + \underbrace{\mathbb{E}_D\big[(\hat{f}_D(\mathbf{x}) - \bar{f}(\mathbf{x}))^2\big]}_{\text{variance}}
```

**Proof.** Write the error as a sum of three terms:

```math
y - \hat{f}_D = \varepsilon + \big(f - \bar{f}\big) + \big(\bar{f} - \hat{f}_D\big)
```

Square and take expectations. Each cross term vanishes: terms with ε vanish because E\[ε\] = 0 and ε is independent of D; the term 2(f − f̄) E\_D\[f̄ − f̂\_D\] vanishes because E\_D\[f̂\_D\] = f̄ by definition, and f − f̄ does not depend on D. What remains are the three squared terms. ∎

This exact, additive form holds for squared loss. For other losses, such as 0–1 classification error, generalized decompositions exist, but bias and variance interact rather than simply adding.

### The no-free-lunch theorem

David Wolpert proved in 1996 ("The Lack of A Priori Distinctions Between Learning Algorithms", *Neural Computation*) that, averaged uniformly over all possible target functions, every learning algorithm has the same expected error on inputs outside its training set. In a simplified form for finite input and output sets, for any two algorithms A₁ and A₂ and any training set D:

```math
\sum_{f} \mathbb{E}\big[\text{error}_{\text{off-training-set}} \mid f, D, A_1\big] = \sum_{f} \mathbb{E}\big[\text{error}_{\text{off-training-set}} \mid f, D, A_2\big]
```

The intuition: if every labeling of the unseen inputs is equally likely, the training data says nothing about them, so no algorithm can beat guessing. **The consequence is practical:** there is no universally best learner. An algorithm succeeds only when its inductive bias matches the structure of the real problem: smoothness, locality, hierarchy, sparsity. Choosing a model is choosing assumptions about the world.

### A first generalization bound

For a finite hypothesis space and a loss bounded in \[0, 1\], Hoeffding's inequality and a union bound over all |ℋ| hypotheses give: with probability at least 1 − δ over the training sample, every h in ℋ satisfies

```math
\big|R(h) - \hat{R}_n(h)\big| \le \sqrt{\frac{\ln |\mathcal{H}| + \ln (2/\delta)}{2n}}
```

The gap shrinks like 1/√n and grows only with the logarithm of the number of hypotheses: richer spaces need more data, but not proportionally more. Chapter [12.5](../part-12-classical-machine-learning/05-statistical-learning-theory/README.md) extends this to infinite hypothesis spaces with the VC dimension and Rademacher complexity.

### Capacity is rarely the bottleneck

The universal approximation theorems (Cybenko, 1989; Hornik, 1991) show that a neural network with a single, wide enough hidden layer can approximate any continuous function on a bounded region as closely as desired (chapter 13.2). So the hard questions in modern machine learning are not whether a model *can* represent the right function, but whether training will *find* it, and whether it will *generalize* from finite data.

## [L5] Choosing model capacity in practice

Two plots diagnose most capacity problems. A *validation curve* plots training and validation error against model capacity, like the chart above. A *learning curve* plots them against the number of training examples.

| Diagnosis | What the curves show | What to do |
| --- | --- | --- |
| High bias (underfitting) | Training and validation errors are both high and close together; more data barely helps | Add capacity or better features; reduce regularization |
| High variance (overfitting) | Low training error, much higher validation error; the gap narrows as data grows | More data, stronger regularization, a simpler model, ensembling |
| Data-limited | Validation error is still falling at the largest training size | Collecting more data is likely the best investment |
| Near the noise floor | Both errors are close to the irreducible error | Further modeling effort has little to gain; improve the labels or the inputs |

**Practical rules.** Start with a simple baseline and add capacity step by step, checking validation error each time. In modern practice, a flexible model with well-tuned regularization usually beats a hand-picked small model. And weigh the costs: more data, more compute and more engineering time are all ways to move along these curves, at very different prices.

## [L6] Frontier: why huge models generalize

The classical picture predicts that networks with far more parameters than training examples should overfit badly. They often do not. In 2017, [Zhang and colleagues](https://arxiv.org/abs/1611.03530) showed that standard image networks can perfectly fit training labels that were *randomly shuffled*, yet the same networks generalize well on real labels. Capacity measures alone therefore cannot explain why deep learning works.

Explanations under active study include:

- **Implicit regularization:** gradient-based training prefers particular solutions, such as the minimum-norm interpolator in linear regression (chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md), Frontier).
- **Double descent and benign overfitting:** beyond the point where a model can fit the data exactly, test error can fall again (chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md), Frontier).
- **Flatness, margins and compression:** bounds based on how robust or compressible the trained network is, rather than on parameter counts.
- **Scaling laws:** for large language models, test loss falls smoothly as a power law in model size, data and compute ([Kaplan and colleagues, 2020](https://arxiv.org/abs/2001.08361)); [Hoffmann and colleagues (2022)](https://arxiv.org/abs/2203.15556) showed how to split a compute budget between model size and data. In this regime, bigger is reliably better when data grows along with it.

A theory that predicts in advance how well a given deep network will generalize remains one of the field's main open problems.

## Summary

- Learning is choosing a function from a hypothesis space using finite data; the goal is low error on new data.
- Too little capacity underfits (high bias); too much overfits (high variance). Test error is lowest in between.
- Expected squared error = noise + bias² + variance, exactly, and the simulation confirms it.
- No learner is best on every problem: success comes from inductive bias that matches the real world.
- Diagnose with validation and learning curves; more data is the only lever that cuts variance without raising bias.
- Very large networks generalize better than classical theory predicts, and explaining why is an open problem.

## Exercises

1. **L2.** In your own words, explain the difference between bias and variance using the two exam-preparation students.
2. **L2.** Which lever would you pull for each case: training error 2%, test error 25%; training error 20%, test error 21%?
3. **L3.** Run `bias_variance.py` with 300 training points instead of 30. Which degree is now best, and why?
4. **L3.** Add a ridge penalty (chapter [12.2](../part-12-classical-machine-learning/02-regularization/README.md)) to the degree-9 fit and show how bias and variance change as the penalty grows.
5. **L4.** Derive the bias–variance decomposition without looking. Where exactly is the independence of the noise used?
6. **L4.** Use the finite-class bound to estimate how many examples are needed to guarantee a gap below 0.05 with probability 0.95 for |ℋ| = 10⁶.
7. **L5.** Sketch the learning curves you would expect for a high-bias model and a high-variance model, and write the action each implies.
8. **L6.** Reproduce the random-label experiment on a small scale (for example a small network on MNIST with shuffled labels). How long does fitting random labels take compared with real ones?

**Answer sketch for 6.** Solve √((ln 10⁶ + ln 40) / 2n) ≤ 0.05: ln 10⁶ ≈ 13.816 and ln 40 ≈ 3.689, so n ≥ 17.504 / (2 × 0.0025) ≈ 3,501 examples.

## Interview questions

**L2. What is overfitting, and how do you detect it?** The model fits noise in the training data and does worse on new data. Detect it by a large gap between training and validation error; confirm with learning curves.

**L3. Explain the bias–variance trade-off.** Expected error splits into noise, bias² (error from a too-limited model) and variance (sensitivity to the particular training sample). Making a model more flexible lowers bias and raises variance; the best capacity balances them, and more data shifts the balance toward more flexible models.

**L4. What does the no-free-lunch theorem mean in practice?** No algorithm is best across all possible problems; performance comes from assumptions that match the problem. It justifies trying several model families and choosing by validation, and it explains why domain knowledge (expressed as features, architectures or priors) matters.

**L6. Why do overparameterized networks generalize?** Not fully known. Leading ideas: implicit regularization by gradient descent, benign overfitting and double descent, and generalization bounds based on margins, flatness or compressibility. A strong answer mentions Zhang and colleagues' random-label experiment as the evidence that parameter counts alone cannot explain it.

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L2 | James and colleagues, [*An Introduction to Statistical Learning*](https://statlearning.com), section 2.2 | The bias–variance trade-off with clear pictures |
| L3 | Hastie, Tibshirani and Friedman, [*The Elements of Statistical Learning*](https://web.stanford.edu/~hastie/ElemStatLearn/), chapter 7 | Model assessment and selection in depth |
| L4 | Shalev-Shwartz and Ben-David, *Understanding Machine Learning: From Theory to Algorithms* (2014), chapters 2–5 | PAC learning, the bias–complexity trade-off and the no-free-lunch theorem, rigorously |
| L6 | [Zhang and colleagues, "Understanding deep learning requires rethinking generalization" (2017)](https://arxiv.org/abs/1611.03530) | The experiment that reopened the theory of generalization |

---

[Contents](../README.md) · [Part 0](README.md) · [← 0.5 The ML recipe](05-the-ml-recipe.md) · [0.7 The AI landscape today →](07-the-ai-landscape-today.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
