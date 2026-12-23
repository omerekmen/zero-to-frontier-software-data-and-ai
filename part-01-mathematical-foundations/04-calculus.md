# 1.4 Calculus

[Contents](../README.md) · [Part I](README.md) · [← 1.3 Linear algebra in depth](03-linear-algebra-in-depth.md) · [1.5 Matrix calculus →](05-matrix-calculus.md) · [Code](code/)

Training a model means repeatedly asking one question: if I nudge this parameter, how much does the loss change? Calculus is the mathematics of that question. This chapter builds derivatives from slopes, collects the rules and the specific derivatives ML relies on, explains the chain rule that backpropagation is built from, and covers Taylor series, integrals and gradients in many variables. It ends with the numerical side: how to compute and check derivatives in floating point without fooling yourself.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | The big idea | Explain a derivative as a slope and as sensitivity, and say why a minimum has zero slope |
| L2 | + Limits through Python | Differentiate the functions ML uses, apply the chain rule, run gradient descent and Newton's method in one variable, use Taylor approximations, compute integrals, and find gradients in many variables |
| L3 | + Derivations, in practice, Rust | Derive the key derivatives and rules; compute and check gradients numerically with the right step size; handle kinks, vanishing gradients and overflow |

Prerequisites: chapter [1.1](01-math-warm-up.md). Chapter [1.5](05-matrix-calculus.md) extends everything here to vectors and matrices, and chapter [1.6](06-automatic-differentiation.md) turns the chain rule into an algorithm.

## [L1] The big idea: a derivative is a rate of change

A car's speedometer shows how fast its position is changing at this instant. A derivative is the same idea for any function: how fast the output changes as the input changes, at one particular input. On a graph it is the slope of the curve at that point, the slope of the *tangent line* that just touches it there.

You can find that slope without any new rules. Pick a second point near the first, draw the straight line through both (a *secant*), and measure its slope. Then slide the second point closer. For *f*(*x*) = *x*² at *x* = 1, the secant to *x* = 2 has slope 3, the secant to *x* = 1.5 has slope 2.5, and as the second point closes in the slope settles at exactly 2:

![Secant slopes 3 and 2.5 approach the tangent slope 2 as the points close in. f(x) = x² sampled every 0.1 from −0.5 to 2.5; points from ch1_4_calculus.py](images/04-1-secant-slopes-3-and-2-5.png)

*f(x) = x² sampled every 0.1 from −0.5 to 2.5; points from ch1\_4\_calculus.py*

Three facts about the derivative carry most of machine learning:

- **It is a sensitivity.** Change the input by a small amount and the output changes by about the derivative times that amount. If a loss has derivative 2 with respect to some weight, raising that weight by 0.01 raises the loss by about 0.02.
- **Its sign gives the direction.** A positive derivative means the function is going up, a negative one means it is going down. To make a loss smaller, move each weight a little against the sign of its derivative. That is gradient descent, the training algorithm behind almost every model in this series.
- **It is zero at the bottom of a valley.** At a minimum the curve is momentarily flat, so the derivative is 0. Finding where the derivative vanishes is how many models are fitted exactly, as linear regression is in chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md).

The second main idea of calculus runs the other way. An *integral* adds up a quantity that changes continuously, such as distance travelled from a speed that keeps changing, and on a graph it is the area under a curve. In ML, integrals turn probability densities into probabilities (chapter [1.7](07-probability.md)) and define expected values, the averages that losses estimate.

## [L2] Limits, continuity and the definition of the derivative

### Limits

The *limit* of *f*(*x*) as *x* approaches *a* is the value the outputs settle towards as the inputs get closer to *a*, whether or not *f*(*a*) itself is defined. We write limₓ→ₐ *f*(*x*) = *L*. The precise version: for every tolerance ε > 0 there is a closeness δ > 0 such that |*f*(*x*) − *L*| < ε whenever 0 < |*x* − *a*| < δ. Two limits appear constantly:

```math
\lim_{h \to 0} \frac{e^{h} - 1}{h} = 1, \qquad \lim_{n \to \infty} \Big(1 + \frac{1}{n}\Big)^{n} = e
```

The first is the reason eˣ is its own derivative (shown in the L3 layer); the second is how e was introduced in chapter [1.1](01-math-warm-up.md).

### Continuity

A function is *continuous* at *a* if limₓ→ₐ *f*(*x*) = *f*(*a*): no jumps, no holes. Polynomials, eˣ, sigmoid and ReLU are continuous everywhere; log *x* is continuous for *x* > 0; the step function used in the original perceptron jumps at 0. Continuity is the minimum needed for small input changes to cause small output changes, which training relies on.

### The derivative

The derivative of *f* at *x* is the limit of secant slopes:

```math
f'(x) = \frac{df}{dx} = \lim_{h \to 0} \frac{f(x + h) - f(x)}{h}
```

When this limit exists, *f* is *differentiable* at *x*. For *f*(*x*) = *x*² the quotient is ((*x* + *h*)² − *x*²)/*h* = 2*x* + *h*, which tends to 2*x*. At *x* = 3 the quotients for *h* = 0.1, 0.01 and 0.001 are 6.1, 6.01 and 6.001, closing in on 6.

Two notations are used side by side. Lagrange's *f*′(*x*) is compact. Leibniz's d*f*/d*x* reads as “a small change in *f* per small change in *x*”, and it makes the chain rule look like fraction cancellation, which is why ML papers favour it. Higher derivatives are the derivative of the derivative: *f*″ or d²*f*/d*x*² measures *curvature*, how fast the slope itself changes.

Differentiable implies continuous, but not the reverse. |*x*| and ReLU are continuous with a corner at 0, where the left slope (−1 or 0) and the right slope (1) disagree, so no single derivative exists there. The L3 layer explains what software does at such points.

## [L2] Derivative rules and the derivatives ML uses

Nobody takes limits by hand after the first week. A short list of basic derivatives plus four combination rules covers every formula in this series, and automatic differentiation (chapter [1.6](06-automatic-differentiation.md)) is nothing more than these rules applied by a program.

### Basic derivatives

| *f*(*x*) | *f*′(*x*) | Note |
| --- | --- | --- |
| *c* (a constant) | 0 |  |
| *x*ⁿ | *n x*ⁿ⁻¹ | for any real n, e.g. √*x* = *x*^(1/2) has derivative 1/(2√*x*) |
| eˣ | eˣ | its own derivative |
| *a*ˣ | *a*ˣ log *a* |  |
| log *x* | 1/*x* | for *x* > 0 |
| sin *x*, cos *x* | cos *x*, −sin *x* | used in positional encodings and Fourier features |

### Combination rules

| Rule | Formula |
| --- | --- |
| Sum and constant multiple | (*af* + *bg*)′ = *af*′ + *bg*′ |
| Product | (*fg*)′ = *f*′*g* + *fg*′ |
| Quotient | (*f*/*g*)′ = (*f*′*g* − *fg*′)/*g*² |
| Chain | (*f*(*g*(*x*)))′ = *f*′(*g*(*x*)) · *g*′(*x*), the subject of the next section |

### The derivatives of ML's building blocks

These are worth knowing by heart, because they explain how models behave during training. Each one was checked symbolically with SymPy in the Python layer.

| Function | Derivative | What it explains |
| --- | --- | --- |
| Sigmoid σ(*z*) = 1/(1 + e⁻ᶻ) | σ(*z*)(1 − σ(*z*)) | At most 0.25 (at *z* = 0) and close to 0 for large \|*z*\|: saturated units learn slowly |
| tanh *z* | 1 − tanh² *z* | At most 1, also saturates |
| ReLU max(0, *z*) | 0 for *z* < 0, 1 for *z* > 0 | Gradients pass unchanged through active units; units stuck below 0 stop learning (“dead ReLUs”) |
| Softplus log(1 + eᶻ) | σ(*z*) | A smooth ReLU whose derivative is the sigmoid |
| Squared error ½(ŷ − *y*)² | ŷ − *y* | The gradient is just the error |
| Log-loss −\[*y* log σ(*z*) + (1 − *y*) log(1 − σ(*z*))\] | σ(*z*) − *y* | The same tidy form as squared error, which is why the sigmoid and the log-loss are always paired |

The last row deserves a moment. The log-loss contains logarithms and the sigmoid contains exponentials, yet its derivative with respect to the score is simply prediction minus label. The log undoes the exponential, the factor σ(1 − σ) cancels, and the gradient never saturates for a confidently wrong prediction, unlike squared error on a sigmoid output.

## [L2] The chain rule

Models are compositions of simple functions, so the one rule that matters most is the rule for differentiating a composition:

```math
\frac{d}{dx} f\big(g(x)\big) = f'\big(g(x)\big)\, g'(x) \qquad\text{or, with } y = g(x),\ z = f(y):\qquad \frac{dz}{dx} = \frac{dz}{dy}\,\frac{dy}{dx}
```

The intuition is gears. If *y* turns 3 times as fast as *x*, and *z* turns 2 times as fast as *y*, then *z* turns 6 times as fast as *x*: rates of change multiply along a chain. A longer chain multiplies more factors, one *local derivative* per link.

### A chain in ML

Take a one-input model with a sigmoid output and a squared-error loss, *L* = (σ(*wx* + *b*) − *y*)². Break it into links, each with an easy derivative:

| Link | Value | Local derivative |
| --- | --- | --- |
| *z* = *wx* + *b* | the score | ∂*z*/∂*w* = *x* |
| *p* = σ(*z*) | the prediction | d*p*/d*z* = *p*(1 − *p*) |
| *L* = (*p* − *y*)² | the loss | d*L*/d*p* = 2(*p* − *y*) |

Multiplying along the chain:

```math
\frac{\partial L}{\partial w} = \frac{dL}{dp}\,\frac{dp}{dz}\,\frac{\partial z}{\partial w} = 2(p - y)\; p(1 - p)\; x
```

With *w* = 2, *b* = −1, *x* = 1 and *y* = 1: *z* = 1, *p* = 0.7311, and ∂*L*/∂*w* = 2 × (−0.2689) × 0.1966 × 1 = −0.1058. SymPy, differentiating the whole formula at once, gives −0.105754. The negative sign says that increasing *w* lowers the loss, so gradient descent will increase it.

### Forward and backward

Notice the order of work. To evaluate the formula you go *forward*: compute *z*, then *p*, then *L*, keeping each value. To get the derivative you can then go *backward*, starting from d*L*/d*L* = 1 and multiplying by one local derivative per link, reusing the stored values. That backward sweep is *backpropagation*. Chapter [1.6](06-automatic-differentiation.md) shows why it costs only a small constant factor more than the forward pass, however many parameters the model has.

### When an input affects the output along several paths

If *x* reaches the output through two routes, say *f*(*g*(*x*), *h*(*x*)), the contributions add:

```math
\frac{d}{dx} f\big(g(x), h(x)\big) = \frac{\partial f}{\partial g}\, g'(x) + \frac{\partial f}{\partial h}\, h'(x)
```

This is the multivariable chain rule (partial derivatives are defined two sections below). In a network, a weight or activation used in several places gets the sum of the gradients from every place it is used; residual connections, shared embeddings and recurrent networks all rely on this.

## [L2] Using derivatives to optimize

### Critical points and the second derivative

At a smooth minimum or maximum the derivative is 0; such points are *critical points*. The second derivative tells them apart: *f*″ > 0 means the curve bends upwards like a bowl (a minimum), *f*″ < 0 means it bends downwards (a maximum), and *f*″ = 0 is inconclusive (*x*³ at 0 is neither). A critical point can be a *local* minimum without being the *global* one, which is the central worry of non-convex optimization.

A function with *f*″ ≥ 0 everywhere is *convex*: every chord lies above the graph, and any critical point is a global minimum. Squared error, log-loss and their regularized versions are convex in the parameters of linear models, which is why those models train reliably; neural-network losses are not, which is why chapter [1.9](09-optimization.md) spends so long on them.

### Gradient descent in one dimension

When solving *f*′(*w*) = 0 by algebra is impossible, walk downhill instead:

```math
w_{t+1} = w_t - \eta\, f'(w_t)
```

The *learning rate* η sets the step size. Minimizing *g*(*w*) = (*w* − 3)² + 1, whose minimum is at *w* = 3, from *w* = 0, the Python layer gives:

| Learning rate | First six iterates | What happens |
| --- | --- | --- |
| 0.1 | [0.6, 1.08, 1.464, 1.7712, 2.017, 2.2136](../part-00-orientation/01-how-to-use-this-series.md) | Steady approach; the distance to 3 shrinks by 0.8 each step |
| 0.9 | [5.4, 1.08, 4.536, 1.7712, 3.983, 2.2136](../part-00-orientation/09-your-workstation.md) | Overshoots back and forth; the distance shrinks by 0.8 but flips side |
| 1.1 | [6.6, −1.32, 8.184, −3.2208, 10.465, −5.958](01-math-warm-up.md) | Diverges; the distance grows by 1.2 each step |

The pattern has a one-line explanation. Here *g*′(*w*) = 2(*w* − 3), so *w*ₜ₊₁ − 3 = (1 − 2η)(*w*ₜ − 3): each step multiplies the error by 1 − η*g*″. Descent converges exactly when |1 − η*g*″| < 1, that is 0 < η < 2/*g*″, here η < 1. Rates 0.1 and 0.9 give factors 0.8 and −0.8, which is why their iterates coincide every other step. The same bound, with *g*″ replaced by the largest eigenvalue of the Hessian, governs gradient descent on real models (chapters [1.9](09-optimization.md) and [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md)).

### Newton's method

If you know the curvature, you can choose the step instead of guessing it. Approximate the function by its tangent parabola and jump to that parabola's minimum:

```math
w_{t+1} = w_t - \frac{f'(w_t)}{f''(w_t)} \qquad\text{(to minimize)}, \qquad x_{t+1} = x_t - \frac{h(x_t)}{h'(x_t)} \qquad\text{(to solve } h(x) = 0\text{)}
```

On a quadratic such as *g*, one Newton step lands exactly on the minimum. Near a solution in general, Newton's method converges *quadratically*: the number of correct digits roughly doubles per step. Solving *x*² − 2 = 0 from *x* = 1, the errors are 8.6 × 10⁻², 2.5 × 10⁻³, 2.1 × 10⁻⁶, 1.6 × 10⁻¹² and then 0 in double precision, after five steps. The price is the second derivative, which for a model with millions of parameters becomes a matrix with millions squared entries; chapter [1.9](09-optimization.md) covers the methods that approximate it.

## [L2] Taylor series

Near a point, a smooth function looks like a polynomial whose coefficients are its derivatives there. The *Taylor expansion* of *f* around *x* is

```math
f(x + h) = f(x) + f'(x)\,h + \frac{f''(x)}{2!}\,h^2 + \frac{f'''(x)}{3!}\,h^3 + \cdots + \frac{f^{(n)}(x)}{n!}\,h^n + O(h^{n+1})
```

The O(*h*ⁿ⁺¹) term, read “of order *h* to the n + 1”, says the error of stopping after the hⁿ term shrinks like *h*ⁿ⁺¹ as *h* → 0. Stopping after the linear term gives the tangent line; after the quadratic term, the tangent parabola.

### Series worth knowing

| Function | Series around 0 | Valid for |
| --- | --- | --- |
| eˣ | 1 + *x* + *x*²/2! + *x*³/3! + … | all *x* |
| log(1 + *x*) | *x* − *x*²/2 + *x*³/3 − … | −1 < *x* ≤ 1 |
| 1/(1 − *x*) | 1 + *x* + *x*² + *x*³ + … | \|*x*\| < 1 (the geometric series) |
| sin *x*, cos *x* | *x* − *x*³/3! + …, 1 − *x*²/2! + … | all *x* |
| σ(*x*) | 1/2 + *x*/4 − *x*³/48 + … | \|*x*\| < π |

The approximations improve fast. For e^0.5 = 1.648721…, the Taylor polynomials of order 0 to 5 give 1.0, 1.5, 1.625, 1.645833, 1.648438 and 1.648698, with errors falling from 0.65 to 2.3 × 10⁻⁵. And log(1.1) = 0.095310 against *x* − *x*²/2 = 0.095000.

### Why ML leans on Taylor

- **Gradient descent works because of the first-order term.** f(*w* − η*g*) ≈ *f*(*w*) − η*g*² with *g* = *f*′(*w*), which is below *f*(*w*) for small enough η. The neglected quadratic term, η²*g*²*f*″/2, is what makes large steps fail, and requiring it to be smaller than the gain gives the η < 2/*f*″ rule from the previous section.
- **Newton's method is the second-order term.** Minimizing *f*(*w*) + *f*′(*w*)*h* + *f*″(*w*)*h*²/2 over *h* gives *h* = −*f*′/*f*″.
- **Finite differences are judged by it.** Expanding *f*(*x* ± *h*) shows that the forward difference has error proportional to *h* and the central difference to *h*², the key fact behind gradient checking in the L3 layer.
- **Numerically careful code uses it.** For tiny *x*, computing log(1 + *x*) directly loses digits because 1 + *x* rounds; `math.log1p(x)` and `math.expm1(x)` evaluate these accurately (chapter [1.12](12-numerical-computing.md)).
- **Theory uses it everywhere.** Convergence proofs bound the remainder term, and the neural tangent kernel of chapter [12.1](../part-12-classical-machine-learning/01-linear-regression/README.md) is a first-order Taylor expansion of a whole network around its initial weights.

## [L2] Integrals

### Area as a limit of sums

To find the area under *f* between *a* and *b*, slice the interval into n strips of width Δ*x* = (*b* − *a*)/n, approximate each strip by a rectangle, and add. As the strips get thinner the sum approaches the *definite integral*:

```math
\int_a^b f(x)\,dx = \lim_{n \to \infty} \sum_{i=0}^{n-1} f(x_i)\,\Delta x
```

Area below the axis counts as negative. For ∫₀¹ *x*² d*x* = 1/3, left-endpoint sums with 10, 100 and 1,000 strips give 0.285, 0.32835 and 0.332834; replacing rectangles by trapezoids gives 0.335, 0.33335 and 0.333334. The rectangle error shrinks like 1/n and the trapezoid error like 1/n², the same first-order versus second-order story as finite differences.

### The fundamental theorem of calculus

Integration and differentiation undo each other. If *F*′ = *f* (*F* is an *antiderivative* of *f*), then

```math
\int_a^b f(x)\,dx = F(b) - F(a), \qquad \frac{d}{dx}\int_a^x f(t)\,dt = f(x)
```

So ∫₀¹ *x*² d*x* = \[*x*³/3\]₀¹ = 1/3. Reading the derivative table backwards gives the basic antiderivatives: ∫*x*ⁿ d*x* = *x*ⁿ⁺¹/(n + 1) + *C* for n ≠ −1, ∫(1/*x*) d*x* = log|*x*| + *C*, and ∫eˣ d*x* = eˣ + *C*. Two techniques, *substitution* (the chain rule backwards) and *integration by parts* (the product rule backwards), handle most of the rest.

Integrals over infinite ranges are limits too. The most important one in statistics is the Gaussian integral

```math
\int_{-\infty}^{\infty} e^{-x^2}\,dx = \sqrt{\pi} \approx 1.7724538509
```

which SciPy's `quad` reproduces to all ten printed digits. It is why the normal density has the constant 1/√(2π) in front (chapter [1.7](07-probability.md)).

### Where integrals appear in ML

| Use | Integral | Example |
| --- | --- | --- |
| Probability of a range | *P*(*a* ≤ *X* ≤ *b*) = ∫ₐᵇ *p*(*x*) d*x* | Chance a measurement lands in a tolerance band |
| Expected value | 𝔼\[*g*(*X*)\] = ∫ *g*(*x*) *p*(*x*) d*x* | The expected loss that training minimizes |
| Normalizing constant | *Z* = ∫ *p̃*(*x*) d*x* | Bayesian evidence, energy-based models |
| Area under a curve | ∫₀¹ TPR d(FPR) | ROC AUC for classifiers |

In many dimensions these integrals have no closed form and grids are hopeless: 10 points per axis in 100 dimensions is 10¹⁰⁰ points. *Monte Carlo* integration replaces the integral by an average over random samples, 𝔼\[*g*(*X*)\] ≈ (1/n)Σ *g*(*x*ᵢ). With 100,000 samples from a standard normal, the average of *x*² is 1.0003 against the exact 1. Its error shrinks like 1/√n whatever the dimension, which is why sampling underlies so much of probabilistic ML (chapters [1.7](07-probability.md) and [1.8](08-statistics-and-inference.md)).

## [L2] Several variables: partial derivatives and the gradient

A loss depends on many parameters at once, *f*: ℝⁿ → ℝ. The *partial derivative* ∂*f*/∂*x*ᵢ is the ordinary derivative in *x*ᵢ with every other input held fixed. For *f*(*x*, *y*) = *x*² + 3*y*², ∂*f*/∂*x* = 2*x* and ∂*f*/∂*y* = 6*y*.

### The gradient

Collect the partial derivatives into a vector, the *gradient*:

```math
\nabla f(\mathbf{x}) = \Big(\frac{\partial f}{\partial x_1}, \ldots, \frac{\partial f}{\partial x_n}\Big)^{\!\top}, \qquad \nabla (x^2 + 3y^2) = (2x,\ 6y)^\top
```

At (1, 1) the gradient is (2, 6). It has three meanings, all used constantly:

- **Sensitivity in any direction.** The rate of change of *f* along a unit vector **u** is the *directional derivative* ∇*f*ᵀ**u**. Along (1, 1)/√2 it is (2 + 6)/√2 = 5.6569.
- **The steepest uphill direction.** By Cauchy–Schwarz, ∇*f*ᵀ**u** ≤ ‖∇*f*‖, with equality when **u** points along ∇*f*. So the gradient points uphill most steeply, at rate ‖∇*f*‖ = √40 = 6.3246, and −∇*f* points downhill most steeply. Gradient descent in many dimensions is **w** ← **w** − η∇*L*(**w**).
- **Perpendicular to level sets.** Moving along a contour line of *f* does not change its value, so the directional derivative along the contour is 0, and the gradient is orthogonal to it. Contour plots of losses, with gradients crossing contours at right angles, are the standard picture of optimization.

### Second derivatives: the Hessian

The matrix of second partial derivatives, *H*ᵢⱼ = ∂²*f*/∂*x*ᵢ∂*x*ⱼ, is the *Hessian*. For smooth *f* the order of differentiation does not matter, so *H* is symmetric, and chapter [1.3](03-linear-algebra-in-depth.md) applies: its eigenvectors are the principal directions of curvature and its eigenvalues the curvatures along them. For *x*² + 3*y*², *H* = \[\[2, 0\], \[0, 6\]\]: the bowl is three times as steep in *y* as in *x*. A positive definite Hessian at a critical point means a local minimum; mixed signs mean a *saddle point*, downhill in some directions and uphill in others, the typical critical point of a neural-network loss.

The multivariable Taylor expansion ties it together:

```math
f(\mathbf{x} + \mathbf{h}) \approx f(\mathbf{x}) + \nabla f(\mathbf{x})^\top \mathbf{h} + \tfrac{1}{2}\, \mathbf{h}^\top H(\mathbf{x})\, \mathbf{h}
```

The linear term drives gradient descent, and the quadratic term decides how large a step is safe: in many dimensions the one-variable rule η < 2/*f*″ becomes η < 2/λₘₐₓ(*H*). When the output is a vector rather than a number, the gradient generalizes to the *Jacobian* matrix, the starting point of chapter [1.5](05-matrix-calculus.md).

## [L2] Worked example by hand: the logistic-regression gradient

Chapter [1.1](01-math-warm-up.md) computed the logistic loss of the model *p* = σ(*wx* + *b*) with *w* = 2, *b* = −1 on three examples, (*x*, *y*) = (0, 0), (1, 1), (2, 1), and found 0.2250. Now we find which way to move *w* and *b* to lower it.

**Step 1: write the loss per example in terms of the score.** With *z* = *wx* + *b*, the log-loss of one example simplifies to log(1 + eᶻ) − *yz* (expand log σ(*z*) and log(1 − σ(*z*)) to check). The average over the three examples is *L*(*w*, *b*).

**Step 2: apply the chain rule.** The derivative of log(1 + eᶻ) − *yz* with respect to *z* is σ(*z*) − *y* = *p* − *y*, from the table above. Since ∂*z*/∂*w* = *x* and ∂*z*/∂*b* = 1:

```math
\frac{\partial L}{\partial w} = \frac{1}{n}\sum_{i} (p_i - y_i)\, x_i, \qquad \frac{\partial L}{\partial b} = \frac{1}{n}\sum_{i} (p_i - y_i)
```

With many features this becomes the vector formula ∇*L* = (1/n) *X*ᵀ(**p** − **y**), which is chapter [1.2](02-vectors-and-matrices.md)'s matrix product doing the sum.

**Step 3: plug in.** The predictions are *p* = (0.2689, 0.7311, 0.9526), so *p* − *y* = (0.2689, −0.2689, −0.0474). Then

| Partial derivative | Computation | Value |
| --- | --- | --- |
| ∂*L*/∂*w* | (0.2689 × 0 − 0.2689 × 1 − 0.0474 × 2) / 3 | −0.1213 |
| ∂*L*/∂*b* | (0.2689 − 0.2689 − 0.0474) / 3 | −0.0158 |

Both are negative, so increasing *w* and *b* lowers the loss. The first example's error (predicting 0.27 for a 0) is cancelled in ∂*L*/∂*b* by the second's (predicting 0.73 for a 1); only the third example's small shortfall remains.

**Step 4: take a step and check.** One gradient-descent step with learning rate 1 gives *w* = 2.1213 and *b* = −0.9842, and the loss falls from 0.2250 to 0.2112. A central-difference check in the Python layer reproduces both partial derivatives to six decimals, −0.121264 and −0.015809.

## [L2] Python

The script reproduces every number in this chapter. It uses SymPy for exact symbolic derivatives (install it with `pip install sympy`), NumPy for numerical work and SciPy's `quad` for integration. Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1 and SymPy 1.14.0.

```python
"""Chapter 1.4 Calculus: derivatives, the chain rule, Taylor series, integrals, gradients.

Run:  python3 ch1_4_calculus.py
Tested with Python 3.15.2, NumPy 2.5.5, SciPy 1.18.1, SymPy 1.14.0.
"""
import math

import numpy as np
import sympy as sp
from scipy.integrate import quad

np.set_printoptions(precision=6, suppress=True)

# --- 1. The derivative as a limit of slopes ---------------------------------
f = lambda x: x**2  # noqa: E731
print("slope of x^2 between 3 and 3+h:")
for h in (0.1, 0.01, 0.001):
    print(f"  h = {h:<6} -> {(f(3 + h) - f(3)) / h:.4f}")

# --- 2. Symbolic derivatives of the functions ML uses -------------------------
x, z, w, b, y = sp.symbols("x z w b y", real=True)
sigma = 1 / (1 + sp.exp(-z))
print("\nd/dz sigmoid  =", sp.simplify(sp.diff(sigma, z)),
      "| equals sigma(1 - sigma):", sp.simplify(sp.diff(sigma, z) - sigma * (1 - sigma)) == 0)
print("d/dz tanh     =", sp.simplify(sp.diff(sp.tanh(z), z)))
print("d/dz softplus =", sp.simplify(sp.diff(sp.log(1 + sp.exp(z)), z)), "(the sigmoid)")
p = sigma
logloss = -(y * sp.log(p) + (1 - y) * sp.log(1 - p))
print("d/dz log-loss =", sp.simplify(sp.diff(logloss, z)), "(that is, sigma(z) - y)")
L = (1 / (1 + sp.exp(-(w * x + b))) - y) ** 2
dL_dw = sp.diff(L, w)
print("dL/dw for L = (sigma(wx + b) - y)^2 at w=2, b=-1, x=1, y=1:",
      round(float(dL_dw.subs({w: 2, b: -1, x: 1, y: 1})), 6))

# --- 3. Finite differences: truncation error versus rounding error ----------
true = math.e                     # derivative of exp at x = 1
print("\n   h        forward error   central error")
fd_rows = []
for k in range(1, 16):
    h = 10.0**-k
    fwd = (math.exp(1 + h) - math.exp(1)) / h
    cen = (math.exp(1 + h) - math.exp(1 - h)) / (2 * h)
    ef, ec = abs(fwd - true), abs(cen - true)
    fd_rows.append((k, ef, ec))
    print(f"  1e-{k:<2}   {ef:.2e}        {ec:.2e}")
best_f = min(fd_rows, key=lambda r: r[1])
best_c = min(fd_rows, key=lambda r: r[2])
print(f"best h: forward 1e-{best_f[0]} (error {best_f[1]:.1e}), central 1e-{best_c[0]} (error {best_c[2]:.1e})")

# --- 4. Gradient descent in one dimension -------------------------------------
g = lambda v: (v - 3) ** 2 + 1        # noqa: E731  minimum value 1 at v = 3
dg = lambda v: 2 * (v - 3)            # noqa: E731
for lr in (0.1, 0.9, 1.1):
    v, path = 0.0, []
    for _ in range(6):
        v = v - lr * dg(v)
        path.append(round(v, 4))
    print(f"\nlearning rate {lr}: w after each of 6 steps {path}", end="")
print()

# --- 5. Newton's method: square root of 2 -------------------------------------
r = 1.0
print("\nNewton on x^2 - 2 = 0:")
for i in range(5):
    r = r - (r * r - 2) / (2 * r)
    print(f"  step {i + 1}: {r:.15f}  error {abs(r - math.sqrt(2)):.1e}")

# --- 6. Taylor polynomials ----------------------------------------------------
xv = 0.5
print(f"\nTaylor polynomials of exp at 0, evaluated at {xv}:")
approx = 0.0
for n in range(6):
    approx += xv**n / math.factorial(n)
    print(f"  order {n}: {approx:.6f}  error {abs(approx - math.exp(xv)):.1e}")
print(f"log(1 + 0.1) = {math.log1p(0.1):.6f}; x - x^2/2 = {0.1 - 0.1**2 / 2:.6f}")

# --- 7. Integrals ---------------------------------------------------------------
print("\nintegral of x^2 on [0, 1] (exact 1/3):")
for n in (10, 100, 1000):
    xs = np.linspace(0, 1, n + 1)
    left = np.sum(xs[:-1] ** 2) / n
    trap = np.trapezoid(xs**2, xs)
    print(f"  n = {n:<5} left Riemann sum {left:.6f}   trapezoid {trap:.6f}")
val, err = quad(lambda t: math.exp(-t * t), -np.inf, np.inf)
print(f"Gaussian integral: quad {val:.10f}, sqrt(pi) {math.sqrt(math.pi):.10f}")
rng = np.random.default_rng(0)
samples = rng.normal(size=100_000)
print(f"Monte Carlo E[X^2] for X ~ N(0,1) with 100,000 samples: {np.mean(samples**2):.4f} (exact 1)")

# --- 8. Partial derivatives and the gradient ----------------------------------
F = lambda v: v[0] ** 2 + 3 * v[1] ** 2   # noqa: E731


def num_grad(func, v, h=1e-5):
    grad = np.zeros_like(v)
    for i in range(v.size):
        e = np.zeros_like(v)
        e[i] = h
        grad[i] = (func(v + e) - func(v - e)) / (2 * h)
    return grad


pt = np.array([1.0, 1.0])
gr = num_grad(F, pt)
u_dir = np.array([1.0, 1.0]) / math.sqrt(2)
print(f"\ngradient of x^2 + 3y^2 at (1, 1): numeric {gr}, exact [2, 6]")
print(f"directional derivative along (1,1)/sqrt2: {gr @ u_dir:.4f}; "
      f"steepest rate = |gradient| = {np.linalg.norm(gr):.4f}")

# --- 9. Gradient check for logistic regression ----------------------------------
Xd = rng.normal(size=(50, 5))
yd = (rng.random(50) < 0.5).astype(float)
wv = rng.normal(size=5)


def loss(wvec):
    zz = Xd @ wvec
    return np.mean(np.logaddexp(0, zz) - yd * zz)      # stable form of the log-loss


def grad(wvec):
    pp = 1 / (1 + np.exp(-(Xd @ wvec)))
    return Xd.T @ (pp - yd) / len(yd)


ga, gn = grad(wv), num_grad(loss, wv)
rel = np.linalg.norm(ga - gn) / np.linalg.norm(ga + gn)
print(f"\ngradient check, logistic loss: relative error {rel:.1e}")

# --- 10. Vanishing gradients and a stable log-sigmoid ---------------------------
zs = np.linspace(-10, 10, 2001)
sig = 1 / (1 + np.exp(-zs))
print(f"\nmax of sigmoid'(z) = {np.max(sig * (1 - sig)):.4f}; product over 10 layers <= {0.25**10:.1e}")
zbig = -800.0
with np.errstate(over="ignore", divide="ignore"):
    naive = np.log(1 / (1 + np.exp(-zbig)))
stable = -np.logaddexp(0, -zbig)
print(f"log sigmoid(-800): naive {naive}, stable {stable}")

# --- 11. Rows for the chapter's tangent chart -------------------------------------
xs = np.round(np.arange(-0.5, 2.5001, 0.1), 2)
secants = [(f(x2) - f(1.0)) / (x2 - 1.0) for x2 in (2.0, 1.5)]
print(f"\ntangent chart: {xs.size} points of x^2 on [{xs[0]}, {xs[-1]}]; tangent slope at 1 is 2; "
      f"secant slopes from 1 to 2 and to 1.5: {secants}")

# --- 12. Worked example: gradient of the logistic loss from chapter 1.1 -----------
xs1 = np.array([0.0, 1.0, 2.0])
ys1 = np.array([0.0, 1.0, 1.0])


def loss1(params):
    wq, bq = params
    zz = wq * xs1 + bq
    return np.mean(np.logaddexp(0, zz) - ys1 * zz)


wq, bq = 2.0, -1.0
pq = 1 / (1 + np.exp(-(wq * xs1 + bq)))
grad_w = np.mean((pq - ys1) * xs1)
grad_b = np.mean(pq - ys1)
print(f"\nworked example: p = {np.round(pq, 4)}, p - y = {np.round(pq - ys1, 4)}")
print(f"  dL/dw = {grad_w:.6f}, dL/db = {grad_b:.6f}; numeric {num_grad(loss1, np.array([wq, bq]))}")
step = np.array([wq, bq]) - 1.0 * np.array([grad_w, grad_b])
print(f"  loss {loss1(np.array([wq, bq])):.4f} -> {loss1(step):.4f} after one step with learning rate 1 "
      f"(w = {step[0]:.4f}, b = {step[1]:.4f})")
```

Output:

```text
slope of x^2 between 3 and 3+h:
  h = 0.1    -> 6.1000
  h = 0.01   -> 6.0100
  h = 0.001  -> 6.0010

d/dz sigmoid  = 1/(4*cosh(z/2)**2) | equals sigma(1 - sigma): True
d/dz tanh     = cosh(z)**(-2)
d/dz softplus = exp(z)/(exp(z) + 1) (the sigmoid)
d/dz log-loss = (-y + (1 - y)*exp(z))/(exp(z) + 1) (that is, sigma(z) - y)
dL/dw for L = (sigma(wx + b) - y)^2 at w=2, b=-1, x=1, y=1: -0.105754

   h        forward error   central error
  1e-1    1.41e-01        4.53e-03
  1e-2    1.36e-02        4.53e-05
  1e-3    1.36e-03        4.53e-07
  1e-4    1.36e-04        4.53e-09
  1e-5    1.36e-05        5.86e-11
  1e-6    1.36e-06        1.63e-10
  1e-7    1.40e-07        5.86e-11
  1e-8    6.60e-09        6.60e-09
  1e-9    2.15e-07        6.60e-09
  1e-10   1.55e-06        6.73e-07
  1e-11   3.26e-05        1.04e-05
  1e-12   4.32e-04        2.10e-04
  1e-13   4.56e-04        4.56e-04
  1e-14   9.34e-03        9.34e-03
  1e-15   3.90e-01        1.68e-01
best h: forward 1e-8 (error 6.6e-09), central 1e-5 (error 5.9e-11)

learning rate 0.1: w after each of 6 steps [0.6, 1.08, 1.464, 1.7712, 2.017, 2.2136]
learning rate 0.9: w after each of 6 steps [5.4, 1.08, 4.536, 1.7712, 3.983, 2.2136]
learning rate 1.1: w after each of 6 steps [6.6, -1.32, 8.184, -3.2208, 10.465, -5.958]

Newton on x^2 - 2 = 0:
  step 1: 1.500000000000000  error 8.6e-02
  step 2: 1.416666666666667  error 2.5e-03
  step 3: 1.414215686274510  error 2.1e-06
  step 4: 1.414213562374690  error 1.6e-12
  step 5: 1.414213562373095  error 0.0e+00

Taylor polynomials of exp at 0, evaluated at 0.5:
  order 0: 1.000000  error 6.5e-01
  order 1: 1.500000  error 1.5e-01
  order 2: 1.625000  error 2.4e-02
  order 3: 1.645833  error 2.9e-03
  order 4: 1.648438  error 2.8e-04
  order 5: 1.648698  error 2.3e-05
log(1 + 0.1) = 0.095310; x - x^2/2 = 0.095000

integral of x^2 on [0, 1] (exact 1/3):
  n = 10    left Riemann sum 0.285000   trapezoid 0.335000
  n = 100   left Riemann sum 0.328350   trapezoid 0.333350
  n = 1000  left Riemann sum 0.332834   trapezoid 0.333334
Gaussian integral: quad 1.7724538509, sqrt(pi) 1.7724538509
Monte Carlo E[X^2] for X ~ N(0,1) with 100,000 samples: 1.0003 (exact 1)

gradient of x^2 + 3y^2 at (1, 1): numeric [2. 6.], exact [2, 6]
directional derivative along (1,1)/sqrt2: 5.6569; steepest rate = |gradient| = 6.3246

gradient check, logistic loss: relative error 3.0e-11

max of sigmoid'(z) = 0.2500; product over 10 layers <= 9.5e-07
log sigmoid(-800): naive -inf, stable -800.0

tangent chart: 31 points of x^2 on [-0.5, 2.5]; tangent slope at 1 is 2; secant slopes from 1 to 2 and to 1.5: [3.0, 2.5]

worked example: p = [0.2689 0.7311 0.9526], p - y = [ 0.2689 -0.2689 -0.0474]
  dL/dw = -0.121264, dL/db = -0.015809; numeric [-0.121264 -0.015809]
  loss 0.2250 -> 0.2112 after one step with learning rate 1 (w = 2.1213, b = -0.9842)
```

**Reading it.** SymPy writes the sigmoid's derivative in its own form, 1/(4 cosh²(z/2)), and then confirms that it equals σ(1 − σ) exactly; symbolic tools often return correct but unfamiliar forms, so test equalities rather than comparing printouts. The finite-difference table is the subject of the L3 layer. Everything else matches the hand computations above.

## [L3] Derivations

### The exponential and the logarithm

From the definition and the limit (eʰ − 1)/*h* → 1:

```math
\frac{d}{dx} e^{x} = \lim_{h \to 0} \frac{e^{x+h} - e^{x}}{h} = e^{x} \lim_{h \to 0} \frac{e^{h} - 1}{h} = e^{x}
```

For the logarithm, let *y* = log *x*, so *x* = eʸ. Then d*x*/d*y* = eʸ = *x*, and inverting gives d*y*/d*x* = 1/*x*.

### The product and chain rules

**Product.** Add and subtract *f*(*x*)*g*(*x* + *h*):

```math
\frac{f(x+h)g(x+h) - f(x)g(x)}{h} = \frac{f(x+h) - f(x)}{h}\, g(x+h) + f(x)\, \frac{g(x+h) - g(x)}{h} \ \longrightarrow\ f'g + fg'
```

(using that *g* is continuous, so *g*(*x* + *h*) → *g*(*x*)).

**Chain.** Differentiability means *g*(*x* + *h*) = *g*(*x*) + *g*′(*x*)*h* + *o*(*h*), where *o*(*h*) is a remainder that vanishes faster than *h*. Write *k* = *g*(*x* + *h*) − *g*(*x*) = *g*′(*x*)*h* + *o*(*h*). Applying the same expansion to *f* at *g*(*x*):

```math
f\big(g(x+h)\big) = f\big(g(x)\big) + f'\big(g(x)\big)\, k + o(k) = f\big(g(x)\big) + f'\big(g(x)\big)\, g'(x)\, h + o(h)
```

The coefficient of *h* is the derivative of the composition. The proof shows what the chain rule really says: the best linear approximation of a composition is the composition of the best linear approximations. Chapter [1.5](05-matrix-calculus.md) generalizes exactly this statement to matrices.

### The sigmoid

With σ(*z*) = (1 + e⁻ᶻ)⁻¹, the chain rule gives

```math
\sigma'(z) = \frac{e^{-z}}{(1 + e^{-z})^2} = \frac{1}{1 + e^{-z}} \cdot \frac{e^{-z}}{1 + e^{-z}} = \sigma(z)\,\big(1 - \sigma(z)\big)
```

because e⁻ᶻ/(1 + e⁻ᶻ) = 1 − σ(*z*). The maximum of *s*(1 − *s*) over *s* ∈ (0, 1) is 1/4, at *s* = 1/2.

### The log-loss in terms of the score

Using log σ(*z*) = −log(1 + e⁻ᶻ) and log(1 − σ(*z*)) = −*z* − log(1 + e⁻ᶻ):

```math
-y \log \sigma(z) - (1 - y)\log\big(1 - \sigma(z)\big) = \log(1 + e^{-z}) + (1 - y)\,z = \log(1 + e^{z}) - y\,z
```

The last step uses log(1 + e⁻ᶻ) + *z* = log(1 + eᶻ). Differentiating, d/d*z* log(1 + eᶻ) = σ(*z*), so the derivative is σ(*z*) − *y*. The form log(1 + eᶻ) − *yz* is also the numerically safe way to compute the loss, as `np.logaddexp(0, z)`.

### How accurate finite differences are

Expand *f*(*x* ± *h*) by Taylor's theorem:

```math
\frac{f(x+h) - f(x)}{h} = f'(x) + \frac{f''(x)}{2}\,h + O(h^2), \qquad \frac{f(x+h) - f(x-h)}{2h} = f'(x) + \frac{f'''(x)}{6}\,h^2 + O(h^4)
```

The even-order terms cancel in the central difference, so its *truncation error* is O(*h*²) against O(*h*) for the forward difference. Floating point adds a *rounding error*: each value of *f* carries a relative error of about ε = 2.2 × 10⁻¹⁶ (machine epsilon, chapter [1.12](12-numerical-computing.md)), and dividing their difference by *h* turns it into roughly ε|*f*|/*h*. The total error is about ε|*f*|/*h* + |*f*‴|*h*²/6 for central differences. Minimizing over *h* gives

```math
h^{*}_{\text{central}} \approx \Big(\frac{3\,\varepsilon\,|f|}{|f'''|}\Big)^{1/3} \sim \varepsilon^{1/3} \approx 6 \times 10^{-6}, \qquad h^{*}_{\text{forward}} \sim \varepsilon^{1/2} \approx 1.5 \times 10^{-8}
```

which is exactly where the measured errors bottom out: central differences are best at *h* = 10⁻⁵ with an error of 5.9 × 10⁻¹¹, forward differences at 10⁻⁸ with an error of 6.6 × 10⁻⁹.

### The fundamental theorem

Let *F*(*x*) = ∫ₐˣ *f*(*t*) d*t*. Then (*F*(*x* + *h*) − *F*(*x*))/*h* is the average value of *f* over \[*x*, *x* + *h*\], which tends to *f*(*x*) when *f* is continuous. So *F*′ = *f*, and any two antiderivatives differ by a constant, which gives ∫ₐᵇ *f* = *F*(*b*) − *F*(*a*).

## [L3] In practice: numerical derivatives, gradient checks, kinks, vanishing gradients

### Three ways to get a derivative

| Method | How | Accuracy | Cost for n parameters | Use it for |
| --- | --- | --- | --- | --- |
| Symbolic | Manipulate formulas (SymPy, Mathematica) | Exact | Expressions can grow enormously | Deriving and checking formulas by hand |
| Numerical | Finite differences | Limited by truncation and rounding | 2n evaluations of the function | Testing other methods; black-box functions |
| Automatic | Apply the chain rule to the program's operations (chapter [1.6](06-automatic-differentiation.md)) | Exact up to rounding | A small multiple of one evaluation (reverse mode) | Training every modern model |

### Choosing the step size

Making *h* smaller does not keep making a finite difference better. Two errors compete: the truncation error from Taylor's theorem shrinks with *h*, while the rounding error from subtracting two nearly equal numbers grows like 1/*h*.

![Central differences are most accurate at h ≈ 1e-5; smaller steps make it worse. Computed in ch1_4_calculus.py, section 3 · h from 1e-1 to 1e-15](images/04-2-central-differences-are-most-accurate-at.png)

*Computed in ch1\_4\_calculus.py, section 3 · h from 1e-1 to 1e-15*

The V shape is the whole story. Use central differences with *h* ≈ 10⁻⁵ to 10⁻⁶ in float64, scaled by max(1, |*x*|) so that *x* + *h* actually differs from *x*. The best step depends on precision: the Rust layer shows that in float32 the error bottoms out at *h* = 10⁻², at 3.6 × 10⁻⁵, matching ε^(1/3) ≈ 4.9 × 10⁻³ for float32's machine epsilon. Never run gradient checks in float32.

### Gradient checking

Every hand-written or custom gradient (a new layer, a custom loss, a CUDA kernel) should be checked against central differences before it is trusted:

1. Work in float64, with randomness such as dropout switched off, at a random point rather than at a symmetric initialization where errors can cancel.
2. Compute the relative error ‖**g** − **g**ₙᵤₘ‖ / (‖**g**‖ + ‖**g**ₙᵤₘ‖), which is scale-free.
3. Read it with rough thresholds: below about 10⁻⁷ the gradient is right; 10⁻⁵ to 10⁻⁷ deserves a closer look, especially near kinks; above about 10⁻³ there is almost certainly a bug. The logistic gradient in the Python layer checks at 3.0 × 10⁻¹¹; the Rust test shows a typical bug (a forgotten factor of 2) scoring above 0.1.
4. For a model with millions of parameters, check a random sample of a few hundred coordinates, since each costs two forward passes.

### Kinks

ReLU, absolute value, max-pooling and the hinge loss have corners where no derivative exists. Convex analysis replaces the derivative there by a *subgradient*, any slope between the left and right derivatives, and optimization still works. Frameworks simply pick one value: PyTorch and JAX return 0 for the derivative of ReLU at exactly 0. In practice inputs rarely land exactly on a kink, but gradient checks can, so check at random points, and expect disagreement if a finite difference straddles a corner.

### Vanishing and exploding gradients

Backpropagation multiplies one local derivative per layer. The sigmoid's derivative is at most 0.25, so through 10 sigmoid layers the product is at most 0.25¹⁰ ≈ 9.5 × 10⁻⁷, even before weights are counted. Early layers then barely learn: the *vanishing gradient* problem that held back deep networks for years. Factors persistently above 1 do the opposite and explode. ReLU-family activations, residual connections, normalization layers and careful initialization (Part XIII) exist largely to keep these products near 1.

### Overflow and the log-of-a-sigmoid problem

Computing log σ(*z*) as written fails for large negative *z*: e⁸⁰⁰ overflows, σ becomes 0, and log 0 is −∞. The Python layer shows the naive formula returning −inf at *z* = −800, while the algebraically identical −log(1 + e⁻ᶻ), computed as `-np.logaddexp(0, -z)`, returns the correct −800. The practical rule: let the library combine the final activation with the loss. Use PyTorch's `BCEWithLogitsLoss` or `cross_entropy` on raw scores (logits), never a sigmoid or softmax followed by a separate log.

## [L3] Rust: a numerical-calculus toolkit

The crate `calculus` (Rust 1.100.1, edition 2024, no dependencies) packages the numerical tools from this chapter with the errors made explicit: central differences with a precision-aware default step, numerical gradients, a gradient checker, composite Simpson's rule and Newton's method. Functions are passed as closures, so the same code differentiates a library function, a sigmoid or a whole loss. Each failure mode (an odd number of Simpson intervals, a zero derivative in Newton's method, non-convergence, a non-finite step) is a typed error rather than a NaN that surfaces three modules later.

```rust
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
```

The example in `src/main.rs` compares the best finite-difference step in float64 and float32, checks a logistic-loss gradient (using a numerically safe log(1 + eᶻ)), integrates the Gaussian and solves *x*² = 2:

```rust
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
```

`cargo test` passes all four tests and clippy is clean. `cargo run --release` printed:

```text
central difference of exp at 1, error against e
  h        f64 error   f32 error
  1e-1    4.53e-3    4.53e-3
  1e-2    4.53e-5    3.58e-5
  1e-3    4.53e-7    4.74e-5
  1e-4    4.53e-9    8.82e-4
  1e-5    5.86e-11    1.16e-2
  1e-6    1.63e-10    9.57e-2
  1e-7    5.86e-11    8.58e-1
  1e-8    6.60e-9    2.72e0
  1e-9    6.60e-9    2.72e0
best h: f64 1e-5 (5.9e-11), f32 1e-2 (3.6e-5)
theory, h ~ cbrt(eps): f64 6.1e-6, f32 4.9e-3

gradient check, logistic loss: relative error 3.0e-11
Simpson, integral of exp(-x^2) on [-8, 8]: 1.772453850906 (sqrt(pi) = 1.772453850906)
Newton, sqrt(2) = 1.414213562373095 in 6 steps
```

**Reading it.** The float64 column reproduces the Python table exactly, because both languages end up calling the system math library's `exp`. In float32 the best step is 10⁻², three orders of magnitude larger, and the best achievable error is about 600,000 times worse. At *h* = 10⁻⁸ the float32 error is 2.72, the full value of e: 1 + 10⁻⁸ rounds to exactly 1 in float32, so the difference quotient is 0. That one line is the case for computing gradient checks in float64. Note also how the loss avoids overflow: log(1 + eᶻ) is written as max(*z*, 0) + log(1 + e^(−|*z*|)), so the exponential never sees a large positive argument.

## Summary

- A derivative is a slope, a rate of change and a sensitivity: output change ≈ derivative × input change. It is zero at a smooth minimum.
- A handful of rules (power, exp, log, sum, product, quotient, chain) differentiate everything. The building blocks: σ′ = σ(1 − σ) ≤ 1/4, ReLU′ ∈ {0, 1}, and the log-loss gradient with respect to the score is σ(*z*) − *y*.
- The chain rule multiplies local derivatives along a composition; computing them backwards from the output is backpropagation.
- Gradient descent multiplies the error by 1 − η*f*″ each step, so it needs η < 2/*f*″; Newton's method uses curvature and converges quadratically.
- Taylor series explain why first-order methods work, how big a step can be, and how accurate finite differences are.
- Integrals accumulate; in ML they define probabilities and expectations, and Monte Carlo estimates them with error ∝ 1/√n in any dimension.
- In many variables the gradient points uphill most steeply and the Hessian holds the curvature; η < 2/λₘₐₓ(*H*).
- Numerically: use central differences with *h* ≈ 10⁻⁵ in float64, check gradients by relative error, compute losses from logits with stable formulas, and watch for vanishing products of small derivatives.

## Cheat sheet

| Topic | Facts to keep at hand |
| --- | --- |
| Definition | *f*′(*x*) = lim (*f*(*x* + *h*) − *f*(*x*))/*h* |
| Basic | (*x*ⁿ)′ = *nx*ⁿ⁻¹ · (eˣ)′ = eˣ · (log *x*)′ = 1/*x* · (sin *x*)′ = cos *x* |
| Rules | (*fg*)′ = *f*′*g* + *fg*′ · (*f*/*g*)′ = (*f*′*g* − *fg*′)/*g*² · (*f*∘*g*)′ = *f*′(*g*)*g*′ |
| ML functions | σ′ = σ(1 − σ) · tanh′ = 1 − tanh² · softplus′ = σ · d(log-loss)/d*z* = σ(*z*) − *y* |
| Optimization | GD: *w* ← *w* − η*f*′, stable if η < 2/*f*″ · Newton: *w* ← *w* − *f*′/*f*″ |
| Taylor | *f*(*x* + *h*) = *f* + *f*′*h* + *f*″*h*²/2 + O(*h*³) · eˣ = Σ *x*ⁿ/n! · log(1 + *x*) = *x* − *x*²/2 + … |
| Integrals | ∫ₐᵇ *f* = *F*(*b*) − *F*(*a*) · ∫*x*ⁿ = *x*ⁿ⁺¹/(n + 1) · ∫ e^(−*x*²) over ℝ = √π |
| Many variables | ∇*f* = (∂*f*/∂*x*ᵢ) · directional derivative ∇*f*ᵀ**u** · Hessian *H*ᵢⱼ = ∂²*f*/∂*x*ᵢ∂*x*ⱼ |
| Finite differences | central error O(*h*²), best *h* ≈ ε^(1/3) · forward error O(*h*), best *h* ≈ √ε |
| Gradient check | relative error < 10⁻⁷ fine · > 10⁻³ bug · float64 only |

## Exercises

1. **L1.** A loss has derivative −4 with respect to some weight. If you raise the weight by 0.01, does the loss go up or down, and by about how much?
2. **L2.** Differentiate *f*(*x*) = *x*³e^(2*x*) and *g*(*x*) = log(1 + *x*²).
3. **L2.** Show that tanh′(*z*) = 1 − tanh²(*z*) and that tanh(*z*) = 2σ(2*z*) − 1.
4. **L2.** For *g*(*w*) = 5(*w* − 1)², what is the largest learning rate for which gradient descent converges, and which rate reaches the minimum in one step?
5. **L2.** Use the second-order Taylor polynomial of √*x* around 4 to approximate √4.1, and compute the error.
6. **L2.** Find the gradient and the Hessian of *f*(*x*, *y*) = *x*²*y* + *y*³ at (1, 2). Is (1, 2) a critical point?
7. **L3.** Using Taylor's theorem and a rounding error of ε|*f*|/*h*, find the step that minimizes the total error of a central difference. Evaluate it for float32 and float64.
8. **L3.** For K classes with scores *z*₁, …, *z*ₖ and softmax probabilities *p*ⱼ = e^(*z*ⱼ) / Σₖ e^(*z*ₖ), show that the cross-entropy −log *p*ᵧ has derivative *p*ⱼ − \[*j* = *y*\] with respect to *z*ⱼ.
9. **L3.** Write a two-layer network (linear, ReLU, linear, squared error) in NumPy with a hand-derived backward pass. Gradient-check it, then plant a bug (drop the ReLU mask in the backward pass) and report the relative error.
10. **L3.** Add a float32 version of `derivative` to the Rust crate and measure the best step for sin at 0.5. Does it match ε^(1/3)?

**Answer sketches.** (1) Down, by about 0.04. (2) *f*′ = (3*x*² + 2*x*³)e^(2*x*); *g*′ = 2*x*/(1 + *x*²). (3) Use the quotient rule on (eᶻ − e⁻ᶻ)/(eᶻ + e⁻ᶻ); for the identity, multiply numerator and denominator by e⁻ᶻ. (4) *g*″ = 10, so η < 0.2; η = 0.1 makes the factor 1 − η*g*″ zero and lands on *w* = 1 in one step. (5) √*x* ≈ 2 + (*x* − 4)/4 − (*x* − 4)²/64 gives 2.02484375 against 2.02484567, an error of 1.9 × 10⁻⁶. (6) ∇*f* = (2*xy*, *x*² + 3*y*²) = (4, 13), so not a critical point; *H* = \[\[2*y*, 2*x*\], \[2*x*, 6*y*\]\] = \[\[4, 2\], \[2, 12\]\]. (7) *h*∗ = (3ε|*f*|/|*f*‴|)^(1/3), about 5 × 10⁻³ in float32 and 6 × 10⁻⁶ in float64 for |*f*| ≈ |*f*‴|. (8) −log *p*ᵧ = −*z*ᵧ + log Σₖ e^(*z*ₖ); differentiate each term. (9) A correct backward pass scores around 10⁻⁹ to 10⁻¹¹; the planted bug scores far above 10⁻³. (10) Expect a best step around 10⁻² to 10⁻³, consistent with 4.9 × 10⁻³.

## Interview questions

**L2. Why is the sigmoid paired with the log-loss rather than with squared error?** With the log-loss, the gradient with respect to the score is *p* − *y*: large when the model is confidently wrong. With squared error it is 2(*p* − *y*)*p*(1 − *p*), which almost vanishes when *p* is near 0 or 1, so a confidently wrong model learns very slowly. The log-loss is also convex in the weights of a linear model.

**L2. Explain the chain rule and how it relates to backpropagation.** The derivative of a composition is the product of the local derivatives along the chain. Backpropagation evaluates that product from the output backwards, reusing intermediate values stored during the forward pass, so the gradient with respect to every parameter costs about as much as one more forward pass.

**L3. How do you verify that a hand-written gradient is correct?** Compare it with central differences at a random point in float64, with *h* around 10⁻⁵ scaled to the parameter's size, using the relative error; investigate anything above about 10⁻⁵, avoid points on kinks, and switch off randomness. For large models, check a random subset of coordinates.

**L3. What causes vanishing gradients, and what are the standard remedies?** Backpropagated gradients are products of per-layer factors; saturating activations such as the sigmoid contribute factors of at most 0.25, so the product shrinks exponentially with depth. Remedies: ReLU-family activations, residual connections, normalization layers, careful initialization, and for recurrent networks gating (LSTM, GRU).

**L3. Your training loss suddenly becomes NaN. Name derivative-related causes you would check.** A learning rate too large for the curvature (divergence, then overflow); log or division applied to a probability that reached 0 (use logit-based losses); exp of a large score in a hand-written softmax or sigmoid; exploding gradients in a deep or recurrent network (clip gradient norms); and a buggy custom backward pass (gradient-check it).

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1 | [3Blue1Brown, *Essence of Calculus*](https://www.3blue1brown.com/topics/calculus) | Visual lessons that build derivatives and integrals from pictures |
| L1 | Silvanus P. Thompson, [*Calculus Made Easy*](https://www.gutenberg.org/ebooks/33283) (1910, free on Project Gutenberg) | A famously gentle classic, still a pleasure to read |
| L2 | Deisenroth, Faisal and Ong, [*Mathematics for Machine Learning*](https://mml-book.github.io/), chapter 5 | Partial derivatives, gradients and the chain rule in ML notation; leads into chapter [1.5](05-matrix-calculus.md) |
| L3 | Stanford CS231n notes, [“Neural networks part 3”](https://cs231n.github.io/neural-networks-3/), section on gradient checks | Practical rules for checking gradients in deep learning code |
| L3 | Nocedal and Wright, *Numerical Optimization* (2nd edition, Springer, 2006), chapter 8 | Finite differences and the cost of computing derivatives, rigorously |

---

[Contents](../README.md) · [Part I](README.md) · [← 1.3 Linear algebra in depth](03-linear-algebra-in-depth.md) · [1.5 Matrix calculus →](05-matrix-calculus.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
