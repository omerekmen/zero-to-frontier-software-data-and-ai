# 1.1 Math warm-up

[Contents](../README.md) · [Part I](README.md) · [1.2 Vectors and matrices →](02-vectors-and-matrices.md) · [Code](code/)

Machine learning is written in a small vocabulary of mathematics: numbers, sets, functions, powers and logarithms, and sums. This chapter teaches that vocabulary from nothing, with a line of Python beside each idea, so that every formula later in the series reads like a sentence you can say aloud and check by computer.

## Level map

| Level | Read these layers | You come away able to |
| --- | --- | --- |
| L1 | Every layer, in order | Read any formula in Parts I–III and XII aloud; use exponent, log and sum rules by hand and in Python; recognize the function shapes ML uses |
| L2 and above | The phrasebook and the cheat sheet | Check notation quickly; the rest is a recap you can skip |

Prerequisites: school arithmetic (fractions, negative numbers, powers like 2³) and the Python setup from chapter [0.9](../part-00-orientation/09-your-workstation.md). Nothing else.

## [L1] The big idea: a formula is a sentence

A formula is a compact sentence with a strict grammar. Once you know the grammar, a line that looks frightening turns into a short instruction. Here is the most common formula in machine learning, the *mean squared error* (MSE) of a model's predictions:

```math
\text{MSE} = \frac{1}{n} \sum_{i=1}^{n} \left( y_i - \hat{y}_i \right)^2
```

Read aloud, it says: “There are n examples. For each example i, take the true value yᵢ, subtract the prediction ŷᵢ, and square the difference. Add those n squares together, then divide by n.” In other words, the MSE is the average squared mistake. The big Σ means “add up”, the little i = 1 under it and n over it say which items to add, and the hat on ŷ marks a value the model produced rather than one we observed.

That is the whole method of this chapter. Each section introduces one part of the grammar, shows how to say it in words, and shows how to compute it in Python. By the end you can read the logistic-regression loss, a formula with logarithms, a sum and a nested function, and check it by hand.

Two habits make the rest of the series easier:

- **Say it aloud.** If you cannot say what a formula does in a plain sentence, slow down and take it apart symbol by symbol.
- **Compute a tiny case.** Pick three numbers and work the formula by hand or in Python. A formula you have computed once is a formula you understand.

## [L1] Numbers and sets

A *set* is a collection of distinct things, written in curly braces: {0, 1} is the set holding 0 and 1. Order and repeats do not matter, so {1, 0, 1} is the same set. Machine learning uses sets to say what values are allowed: a yes/no label lives in {0, 1}, a digit label in {0, 1, …, 9}, and a probability in the interval from 0 to 1.

Five number sets have their own letters. Each one contains the one before it.

| Symbol | Name | What is in it | Where ML uses it |
| --- | --- | --- | --- |
| ℕ | Natural numbers | 0, 1, 2, 3, … (some books start at 1) | Counts: examples, epochs, layers |
| ℤ | Integers | …, −2, −1, 0, 1, 2, … | Class indices, offsets |
| ℚ | Rational numbers | Fractions such as 3/4 or −7/2 | Rarely named directly |
| ℝ | Real numbers | Every point on the number line, including √2 and π | Weights, inputs, losses: nearly everything |
| ℝⁿ | n-tuples of reals | Lists of n real numbers, such as (1.5, −2, 0) in ℝ³ | Feature vectors, chapter [1.2](02-vectors-and-matrices.md) |

### The set grammar

| Notation | Say it as | Example |
| --- | --- | --- |
| *x* ∈ *A* | “x is in A” | 1 ∈ {0, 1} |
| *x* ∉ *A* | “x is not in A” | 2 ∉ {0, 1} |
| *A* ⊆ *B* | “A is a subset of B”: everything in A is in B | {0, 1} ⊆ ℤ |
| *A* ∪ *B* | “A union B”: in A or in B or both | {0, 1} ∪ {2} = {0, 1, 2} |
| *A* ∩ *B* | “A intersect B”: in both | {0, 1} ∩ {1, 2} = {1} |
| {*x* ∈ ℝ : *x* > 0} | “the reals x such that x is positive” | the positive numbers |
| ∅ | the empty set | {0} ∩ {1} = ∅ |
| *A* × *B* | pairs (a, b) with a from A and b from B | ℝ × ℝ = ℝ², the plane |

### Intervals

A square bracket includes the endpoint and a round bracket excludes it. \[0, 1\] is every number from 0 to 1 including both ends; (0, 1) leaves out 0 and 1; \[0, ∞) is every number from 0 upwards. Probabilities live in \[0, 1\]. A sigmoid output lives in (0, 1), because it gets close to 0 and 1 but never reaches them.

### Writing very large and very small numbers

ML constantly mixes huge and tiny numbers. Scientific notation writes them as a number between 1 and 10 times a power of ten: 3 × 10⁻⁴ = 0.0003, a typical learning rate, and 1.75 × 10¹¹ is 175 billion, a parameter count. Python and most papers write 3 × 10⁻⁴ as `3e-4`.

Two more pieces of number vocabulary appear often. The *absolute value* |*x*| is the distance of x from 0, so |−3| = 3. The *floor* ⌊*x*⌋ rounds down to an integer and the *ceiling* ⌈*x*⌉ rounds up, so ⌊2.7⌋ = 2 and ⌈2.1⌉ = 3; you meet them when splitting a dataset into batches.

## [L1] Functions

A *function* takes an input and returns exactly one output. We write *f*: *A* → *B*, said “f maps A to B”: A is the *domain*, the inputs allowed, and B the *codomain*, where outputs land. The rule itself is written *f*(*x*) = 2*x* − 1, or *x* ↦ 2*x* − 1, said “x goes to 2x minus 1”. So *f*(3) = 5.

In machine learning, a *model* is a function from inputs to predictions, and training means choosing which function. A house-price model maps a list of features to a price; a spam filter maps an email to a number between 0 and 1.

**Composition** chains functions: (*g* ∘ *f*)(*x*) = *g*(*f*(*x*)), said “g after f”. Apply f first, then feed its output to g. A neural network is a long composition of simple functions, so this one idea carries a lot of weight. For example, with *f*(*x*) = 2*x* − 1, then ReLU, then the sigmoid, the input 1.5 becomes 2, stays 2, and ends at 0.8808.

**Inverse.** The inverse *f*⁻¹ undoes *f*: if *f*(*x*) = *y* then *f*⁻¹(*y*) = *x*. The exponential and the logarithm are a pair of inverses. Not every function has one: *x*² sends both 2 and −2 to 4, so from 4 alone you cannot tell which input you started with.

### The functions you will meet everywhere

| Function | Formula | Output range | Where ML uses it |
| --- | --- | --- | --- |
| Linear | *ax* + *b* | all of ℝ | Linear regression, the inside of every neural layer |
| Square | *x*² | \[0, ∞) | Squared error; penalizes big mistakes heavily |
| Absolute value | \|*x*\| | \[0, ∞) | Absolute error; robust to outliers |
| Exponential | eˣ | (0, ∞) | Turning scores into positive weights (softmax) |
| Logarithm | log *x*, for *x* > 0 | all of ℝ | Log-likelihood and cross-entropy losses |
| Sigmoid | σ(*x*) = 1 / (1 + e⁻ˣ) | (0, 1) | Turning a score into a probability |
| Tanh | (eˣ − e⁻ˣ) / (eˣ + e⁻ˣ) | (−1, 1) | Older networks, gates inside recurrent networks |
| ReLU | max(0, *x*) | \[0, ∞) | The default switch inside neural networks |

![Four function shapes do most of the work in machine learning. Computed by ch1_1_warmup.py · x from −3 to 3 in steps of 0.25; log from 0.05 to 3](images/01-1-four-function-shapes-do-most-of.png)

*Computed by ch1\_1\_warmup.py · x from −3 to 3 in steps of 0.25; log from 0.05 to 3*

Each panel has its own vertical scale. The sigmoid flattens out near 0 and 1, which is why it can stand for a probability. ReLU is two straight lines joined at 0. The exponential grows faster with every step, and the logarithm climbs ever more slowly and is not defined at 0 or below, a fact that causes real bugs when a model predicts a probability of exactly 0.

## [L1] Exponents and logarithms

### Powers

A power *a*ⁿ means “multiply a by itself n times”, so 2³ = 2 × 2 × 2 = 8. The rules below all follow from that picture, and they extend the meaning of a power to zero, negative and fractional exponents.

| Rule | Example |
| --- | --- |
| *a*ᵐ × *a*ⁿ = *a*ᵐ⁺ⁿ | 2² × 2³ = 2⁵ = 32 |
| *a*ᵐ / *a*ⁿ = *a*ᵐ⁻ⁿ | 10⁵ / 10² = 10³ |
| (*a*ᵐ)ⁿ = *a*ᵐⁿ | (2²)³ = 2⁶ = 64 |
| *a*⁰ = 1, for *a* ≠ 0 | 7⁰ = 1 |
| *a*⁻ⁿ = 1 / *a*ⁿ | 10⁻³ = 0.001 |
| *a*^(1/n) = the n-th root of a | 9^(1/2) = √9 = 3 |
| (*ab*)ⁿ = *a*ⁿ*b*ⁿ | (2 × 5)³ = 8 × 125 = 1000 |

### The number e

One base is special: e ≈ 2.71828. It comes from compound growth. Grow 1 by 100% in one step and you get 2. Split the growth into n small steps of 1/n each and you get (1 + 1/n)ⁿ, which climbs towards e as n grows: 2.5937 for n = 10, 2.71692 for n = 1,000, and 2.71828 for n = 1,000,000 (all computed in the Python layer). The function eˣ, also written exp(*x*), is the only function whose rate of growth equals its own value, which makes it the natural language of growth, decay and probability.

### Logarithms

A *logarithm* answers the question “what power?”. log₂ 8 = 3 because 2³ = 8, and log₁₀ 1000 = 3 because 10³ = 1000. In general:

```math
\log_b x = y \quad \Longleftrightarrow \quad b^{y} = x \qquad (b \gt 0,\ b \neq 1,\ x \gt 0)
```

In this series, log without a base means the natural logarithm, base e (some books write ln). log₂ appears when information is measured in bits, in chapter [1.10](10-information-theory.md). Every logarithm rule is a power rule read backwards:

| Rule | Why it holds | Example |
| --- | --- | --- |
| log(*xy*) = log *x* + log *y* | powers add when you multiply | log 6 = log 2 + log 3 = 1.791759 |
| log(*x*/*y*) = log *x* − log *y* | powers subtract when you divide | log(1/2) = −log 2 |
| log(*x*ᵏ) = *k* log *x* | (*a*ᵐ)ᵏ = *a*ᵐᵏ | log 1000 = 3 log 10 |
| log 1 = 0 and log e = 1 | e⁰ = 1 and e¹ = e |  |
| log\_b *x* = log *x* / log *b* | change of base | log₂ 8 = log 8 / log 2 = 3 |
| log is defined only for *x* > 0 | no power of a positive base is 0 or negative | log 0 is −∞ in the limit |

### Why machine learning works in logarithms

Models multiply many probabilities together: the chance of a whole dataset is the product of the chances of each example. Multiply 200 probabilities of 0.01 and the true answer is 10⁻⁴⁰⁰. A computer cannot store that number. The smallest positive value a standard 64-bit float can hold is about 5 × 10⁻³²⁴, so the product silently becomes exactly 0.0, an error called *underflow* (chapter [1.12](12-numerical-computing.md) explains why).

Taking logarithms turns the product into a sum, and sums of moderate numbers are safe: 200 × log 0.01 = −921.034. Because the logarithm only ever goes up when its input goes up, the parameters that make the log-probability largest also make the probability largest. That is why nearly every training objective in this series is written with a log: log-likelihood, cross-entropy and log-loss are all this trick in different clothes.

The flip side is that log 0 is undefined. A classifier that predicts probability 0 for something that then happens receives an infinite loss, so libraries clip predictions to a range such as \[10⁻⁷, 1 − 10⁻⁷\] before taking logs.

## [L1] Sums and products

The Greek capital sigma, Σ, means “add up”. The letter under it is the *index*, which counts through the items, and the numbers under and over it say where the counting starts and stops:

```math
\sum_{i=1}^{n} x_i = x_1 + x_2 + \cdots + x_n
```

Say it as “the sum of x-sub-i for i from 1 to n”. The index name does not matter: Σᵢ xᵢ and Σⱼ xⱼ are the same sum. When the range is obvious, papers drop it and write Σᵢ xᵢ. In code, a sum is a loop that keeps a running total, or `sum(...)` in Python, or `np.sum` on an array.

The capital pi, Π, means “multiply together” in the same way: Πᵢ₌₁ⁿ pᵢ = p₁ × p₂ × … × pₙ. You see it most in likelihoods, the product of the probabilities of each example, and the logarithm turns it straight back into a sum: log Πᵢ pᵢ = Σᵢ log pᵢ.

### Rules that save work

| Rule | In words |
| --- | --- |
| Σᵢ (*a* xᵢ + *b*) = *a* Σᵢ xᵢ + *nb* | Constants factor out; a constant added n times gives nb |
| Σᵢ (xᵢ + yᵢ) = Σᵢ xᵢ + Σᵢ yᵢ | A sum of sums can be split |
| Σᵢ Σⱼ aᵢ bⱼ = (Σᵢ aᵢ)(Σⱼ bⱼ) | A double sum of separate parts factors |
| (Σᵢ xᵢ)² ≠ Σᵢ xᵢ² | The square of a sum is not the sum of squares |

### Three sums worth knowing

- **The mean.** The average of n numbers is x̄ = (1/n) Σᵢ xᵢ. Most losses are means over examples, like the MSE above.
- **Counting up.** 1 + 2 + … + n = n(n + 1)/2. The story goes that Gauss found it as a schoolboy by pairing 1 with 100, 2 with 99, and so on: 50 pairs of 101 make 5,050.
- **The geometric series.** 1 + r + r² + … + rᵏ⁻¹ = (1 − rᵏ)/(1 − r) for r ≠ 1. With r = 0.9 and k = 50 terms it is 9.948462, and as k grows it approaches 1/(1 − r) = 10. Reinforcement learning uses this sum to discount future rewards, and momentum in optimization (chapter [1.9](09-optimization.md)) is a running geometric sum of past gradients.

### Nested indices

With data, two indices often appear together: xᵢⱼ can mean feature j of example i. A sum over both, Σᵢ Σⱼ xᵢⱼ, adds every entry in a table of numbers. Chapter [1.2](02-vectors-and-matrices.md) shows how such double sums become single matrix operations, which is how real code computes them quickly.

## [L1] A phrasebook: symbols and Greek letters

### Symbols

| Symbol | Say it as | Example in ML |
| --- | --- | --- |
| = , ≠ | equals, does not equal |  |
| ≈ | is approximately | e ≈ 2.718 |
| := | is defined as | *L*(**w**) := mean squared error |
| ∝ | is proportional to (equal up to a constant factor) | posterior ∝ likelihood × prior |
| <, ≤, >, ≥ | less than, at most, greater than, at least | 0 ≤ *p* ≤ 1 |
| ∀ | for all | ∀*i*: *yᵢ* ∈ {0, 1} |
| ∃ | there exists | ∃**w** with zero training error |
| ⇒ | implies |  |
| ⇔ | if and only if |  |
| → | tends to, or maps to | *n* → ∞; *f*: ℝ → ℝ |
| ∞ | infinity |  |
| max, min | the largest, the smallest value | max(0, *x*) is ReLU |
| argmax, argmin | the input that gives the largest or smallest value | the predicted class is argmax over class scores |
| *n*! | n factorial: 1 × 2 × … × n | 4! = 24 |
| C(*n*, *k*), also written as n over k in tall brackets | n choose k: ways to pick k of n items | C(5, 2) = 10 |
| ∂ | partial derivative (chapter [1.4](04-calculus.md)) | ∂*L*/∂*w* |
| ∇ | gradient (chapter [1.4](04-calculus.md)) | ∇*L* |
| ∫ | integral (chapter [1.4](04-calculus.md)) |  |
| 𝔼 | expected value (chapter [1.7](07-probability.md)) | 𝔼\[*X*\] |

### Greek letters and their usual jobs

Greek letters are just more names. The same letter can mean different things in different papers, but these habits are common enough to be worth learning.

| Letter | Name | Usually means in ML |
| --- | --- | --- |
| α | alpha | learning rate, or a significance level in statistics |
| β | beta | momentum coefficient, or regression coefficients |
| γ | gamma | discount factor in reinforcement learning |
| δ, Δ | delta | a small change, or an error signal |
| ε | epsilon | a small positive number, or random noise |
| η | eta | learning rate |
| θ, Θ | theta | the parameters of a model, all together |
| λ | lambda | regularization strength, or an eigenvalue (chapter [1.3](03-linear-algebra-in-depth.md)) |
| μ | mu | a mean |
| π | pi | the number 3.14159…, or a policy in reinforcement learning |
| σ, Σ | sigma | standard deviation, the sigmoid function; capital: a sum, or a covariance matrix |
| φ, ψ | phi, psi | feature maps, or the parameters of a second network |
| ω, Ω | omega | weights, or a set of all outcomes (chapter [1.7](07-probability.md)) |

When σ or Σ appears, read the context: σ(*z*) with an argument is the sigmoid, σ alone near a mean μ is a standard deviation, a big Σ with limits is a sum, and a bold or matrix-shaped Σ is a covariance matrix.

## [L1] Worked example: reading the logistic loss

Here is the loss that trains a yes/no classifier, *logistic regression*, written for a model with one input. It uses every piece of grammar from this chapter at once:

```math
L(w, b) = -\frac{1}{n} \sum_{i=1}^{n} \Big[\, y_i \log \sigma(w x_i + b) + (1 - y_i) \log\big(1 - \sigma(w x_i + b)\big) \Big]
```

### Take it apart

1. **w xᵢ + b** is a linear function of the input xᵢ, with weight w and offset b. Call its value the *score* zᵢ.
2. **σ(zᵢ)** squashes the score into (0, 1). Read it as the model's probability that yᵢ = 1. Call it pᵢ.
3. **yᵢ ∈ {0, 1}** is the true label. Because it is 0 or 1, exactly one of the two terms in the square brackets survives: if yᵢ = 1 the bracket is log pᵢ, and if yᵢ = 0 it is log(1 − pᵢ). Either way, it is the log of the probability the model gave to what actually happened.
4. **Σ and 1/n** average that over the n examples.
5. **The minus sign** turns “log-probability, which we want high” into “loss, which we want low”. Logs of numbers below 1 are negative, so the minus makes the loss positive.

In one sentence: the logistic loss is the average, over examples, of minus the log of the probability the model assigned to the true label.

### Compute a tiny case by hand

Take w = 2, b = −1 and three examples: (x, y) = (0, 0), (1, 1) and (2, 1).

| x | y | score z = 2x − 1 | p = σ(z) | probability given to the true label | loss term = −log of it |
| --- | --- | --- | --- | --- | --- |
| 0 | 0 | −1 | 0.2689 | 1 − 0.2689 = 0.7311 | 0.3133 |
| 1 | 1 | 1 | 0.7311 | 0.7311 | 0.3133 |
| 2 | 1 | 3 | 0.9526 | 0.9526 | 0.0486 |

The mean of the last column is (0.3133 + 0.3133 + 0.0486) / 3 = 0.2250. The third example costs least because the model was most confident and right. A confident wrong answer, say p = 0.01 for a true label of 1, would cost −log 0.01 = 4.6 on its own, which shows why this loss punishes overconfidence so hard. The Python layer below reproduces these numbers.

## [L1] Python: the chapter in code

The script below runs every idea in this chapter. It needs only Python and NumPy (tested with Python 3.15.2 and NumPy 2.5.5). Save it as `ch1_1_warmup.py`, or take it from the Part I [code bundle](code/), and run `python3 ch1_1_warmup.py`.

```python
"""Chapter 1.1 Math warm-up: every idea in the chapter as a few lines of Python.

Run:  python3 ch1_1_warmup.py
Needs only the standard library and NumPy.
"""
import math

import numpy as np

# --- 1. Numbers and sets -------------------------------------------------
labels = {0, 1}                      # the label set of a yes/no problem
classes = set(range(1, 11))          # {1, ..., 10}, e.g. ten digit classes
print("1 in labels:", 1 in labels, "| 7 in classes:", 7 in classes)
print("union:", labels | {2}, "| intersection:", labels & {1, 2})


def in_unit_interval(p):
    """Is p in the closed interval [0, 1], where probabilities live?"""
    return 0.0 <= p <= 1.0


print("0.3 in [0,1]:", in_unit_interval(0.3), "| 1.2 in [0,1]:", in_unit_interval(1.2))
print("learning rate 3e-4 =", 3e-4)

# --- 2. Functions ---------------------------------------------------------


def linear(x, a=2.0, b=-1.0):
    return a * x + b


def sigmoid(x):
    return 1.0 / (1.0 + math.exp(-x))


def relu(x):
    return max(0.0, x)


print("\n   x  linear  square   |x|    exp(x)  sigmoid  relu")
for x in [-2, -1, 0, 1, 2]:
    print(f"{x:4d} {linear(x):7.1f} {x**2:7.1f} {abs(x):5.1f} {math.exp(x):9.4f} "
          f"{sigmoid(x):8.4f} {relu(x):5.1f}")

# Composition: a tiny "network" is relu after linear, then sigmoid.
x = 1.5
print("\nsigmoid(relu(linear(1.5))) =", round(sigmoid(relu(linear(x))), 4))

# --- 3. Exponents and logarithms -----------------------------------------
print("\ne =", math.e, "| (1 + 1/n)^n for n = 10, 1000, 1e6:",
      [round((1 + 1 / n) ** n, 6) for n in (10, 1000, 10**6)])
print("log(e) =", math.log(math.e), "| log2(8) =", math.log2(8), "| log10(1000) =", math.log10(1000))
print("log(6) =", round(math.log(6), 6), "= log(2) + log(3) =", round(math.log(2) + math.log(3), 6))

probs = [0.01] * 200                 # 200 independent events, each with probability 0.01
print("\nproduct of 200 probabilities of 0.01:", math.prod(probs))
print("sum of their logs:", round(sum(math.log(p) for p in probs), 3))
print("smallest normal float:", np.finfo(float).tiny, "| smallest subnormal:", np.finfo(float).smallest_subnormal)

# --- 4. Sums and products -------------------------------------------------
n = 100
print("\nsum 1..100 =", sum(range(1, n + 1)), "| Gauss n(n+1)/2 =", n * (n + 1) // 2)
r, k = 0.9, 50
print("geometric sum of 0.9^i, i=0..49:", round(sum(r**i for i in range(k)), 6),
      "| formula (1 - r^k)/(1 - r):", round((1 - r**k) / (1 - r), 6))

y_true = [3.0, 5.0, 2.5, 7.0]
y_pred = [2.5, 5.0, 4.0, 8.0]
mse_loop = 0.0
for yt, yp in zip(y_true, y_pred):
    mse_loop += (yt - yp) ** 2
mse_loop /= len(y_true)
mse_sum = sum((yt - yp) ** 2 for yt, yp in zip(y_true, y_pred)) / len(y_true)
mse_np = np.mean((np.array(y_true) - np.array(y_pred)) ** 2)
print("MSE three ways:", mse_loop, mse_sum, float(mse_np))

# --- 5. Worked example: the logistic (binary cross-entropy) loss ---------
w, b = 2.0, -1.0
xs = [0.0, 1.0, 2.0]
ys = [0, 1, 1]
total = 0.0
print("\n  x  y     z   sigma(z)  loss term")
for xi, yi in zip(xs, ys):
    z = w * xi + b
    p = sigmoid(z)
    term = -(yi * math.log(p) + (1 - yi) * math.log(1 - p))
    total += term
    print(f"{xi:3.0f} {yi:2d} {z:5.1f} {p:9.4f} {term:10.4f}")
print(f"mean loss L = {total / len(xs):.4f}")

# --- 6. Rows for the chapter's function-gallery chart --------------------
grid = [round(-3 + 0.25 * i, 2) for i in range(25)]
rows = []
for xv in grid:
    rows.append(("sigmoid", xv, round(sigmoid(xv), 4)))
    rows.append(("relu", xv, round(relu(xv), 4)))
    rows.append(("exp", xv, round(math.exp(xv), 4)))
for xv in [0.05, 0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 2.5, 3.0]:
    rows.append(("log", xv, round(math.log(xv), 4)))
print("\nchart rows:", len(rows))
```

Output:

```text
1 in labels: True | 7 in classes: True
union: {0, 1, 2} | intersection: {1}
0.3 in [0,1]: True | 1.2 in [0,1]: False
learning rate 3e-4 = 0.0003

   x  linear  square   |x|    exp(x)  sigmoid  relu
  -2    -5.0     4.0   2.0    0.1353   0.1192   0.0
  -1    -3.0     1.0   1.0    0.3679   0.2689   0.0
   0    -1.0     0.0   0.0    1.0000   0.5000   0.0
   1     1.0     1.0   1.0    2.7183   0.7311   1.0
   2     3.0     4.0   2.0    7.3891   0.8808   2.0

sigmoid(relu(linear(1.5))) = 0.8808

e = 2.718281828459045 | (1 + 1/n)^n for n = 10, 1000, 1e6: [2.593742, 2.716924, 2.71828]
log(e) = 1.0 | log2(8) = 3.0 | log10(1000) = 3.0
log(6) = 1.791759 = log(2) + log(3) = 1.791759

product of 200 probabilities of 0.01: 0.0
sum of their logs: -921.034
smallest normal float: 2.2250738585072014e-308 | smallest subnormal: 5e-324

sum 1..100 = 5050 | Gauss n(n+1)/2 = 5050
geometric sum of 0.9^i, i=0..49: 9.948462 | formula (1 - r^k)/(1 - r): 9.948462
MSE three ways: 0.875 0.875 0.875

  x  y     z   sigma(z)  loss term
  0  0  -1.0    0.2689     0.3133
  1  1   1.0    0.7311     0.3133
  2  1   3.0    0.9526     0.0486
mean loss L = 0.2250

chart rows: 85
```

**Reading it.** The underflow line is the one to remember: the product of 200 ordinary probabilities is exactly 0.0, while the sum of their logs is an ordinary number. The three MSE computations agree, which is the point of the loop-versus-NumPy comparison: NumPy does the same arithmetic as the loop, only much faster on large arrays.

## Summary

- A formula is a sentence: read it aloud, then compute a tiny case to be sure you understood it.
- Sets say which values are allowed: labels in {0, 1}, probabilities in \[0, 1\], weights in ℝ, feature vectors in ℝⁿ.
- A model is a function; a neural network is a composition of simple functions. Sigmoid, ReLU, exp and log are the four shapes you will meet most.
- Logarithms turn products into sums and very small numbers into ordinary ones. That is why ML objectives are written as log-likelihoods, and why a predicted probability of exactly 0 breaks a log-loss.
- Σ is a loop that adds; Π is a loop that multiplies; a mean is a sum divided by n.

## Cheat sheet

| Topic | Facts to keep at hand |
| --- | --- |
| Powers | *a*ᵐ*a*ⁿ = *a*ᵐ⁺ⁿ · (*a*ᵐ)ⁿ = *a*ᵐⁿ · *a*⁰ = 1 · *a*⁻ⁿ = 1/*a*ⁿ · *a*^(1/2) = √*a* |
| Logs | log(*xy*) = log *x* + log *y* · log(*x*ᵏ) = *k* log *x* · log 1 = 0 · log\_b *x* = log *x* / log *b* · only for *x* > 0 |
| e | e ≈ 2.71828 · log e = 1 · exp and log undo each other |
| Sums | Σ(*a*xᵢ + *b*) = *a*Σxᵢ + *nb* · 1 + … + *n* = *n*(*n* + 1)/2 · Σᵢ₌₀^(k−1) *r*ⁱ = (1 − *r*ᵏ)/(1 − *r*) |
| Functions | σ(*x*) = 1/(1 + e⁻ˣ) in (0, 1) · ReLU(*x*) = max(0, *x*) · (*g* ∘ *f*)(*x*) = *g*(*f*(*x*)) |
| Intervals | \[ \] includes the end, ( ) excludes it |
| Python | `math.log`, `math.exp`, `math.prod`, `sum(...)`, `np.mean`, `np.log` |

## Exercises

1. **L1.** Read aloud: (1/n) Σᵢ |yᵢ − ŷᵢ|. What does it measure, and how does it differ from the MSE?
2. **L1.** Simplify 2⁵ × 2⁻³, then log₂ 32 − log₂ 4.
3. **L1.** Compute σ(0), σ(2), ReLU(−0.5) and ReLU(0.5) by hand, then check them in Python.
4. **L1.** Show that log(0.5 × 0.5 × 0.5) = 3 log 0.5, and give its value to four decimals.
5. **L1.** Write Σᵢ₌₁⁴ (2i + 1) out in full and compute it two ways: term by term, and with the rules for sums.
6. **L1.** In Python, multiply 300 probabilities of 0.1 together, then 400. One gives a tiny number and the other gives 0.0. Explain why, using the smallest float printed in the Python layer.
7. **L1.** Redo the worked example with w = 1 and b = 0. Is the loss higher or lower than with w = 2, b = −1? What does that say about which parameters fit the data better?
8. **L1, stretch.** Prove 1 + 2 + … + n = n(n + 1)/2 by writing the sum forwards and backwards, one line above the other, and adding the lines.

**Answer sketches.** (1) The mean absolute error, the average size of the mistakes; it grows linearly with each error, so one big outlier counts far less than in the MSE. (2) 2² = 4, and 5 − 2 = 3. (3) 0.5, 0.8808, 0 and 0.5. (4) log(0.125) = −2.0794 = 3 × (−0.6931). (5) 3 + 5 + 7 + 9 = 24, and 2 × (1 + 2 + 3 + 4) + 4 × 1 = 20 + 4 = 24. (6) 0.1³⁰⁰ = 10⁻³⁰⁰ is above the smallest normal float, about 2.2 × 10⁻³⁰⁸, so it is stored; 10⁻⁴⁰⁰ is below even the smallest subnormal, 5 × 10⁻³²⁴, so it underflows to 0. (7) The probabilities become 0.5, 0.7311 and 0.8808, the loss terms 0.6931, 0.3133 and 0.1269, and the mean 0.3778, higher than 0.2250, so w = 2, b = −1 fits better. (8) Each column adds to n + 1, there are n columns, and the total counts the sum twice.

## Interview questions

**L2. Why do we maximize the log-likelihood instead of the likelihood?** The likelihood is a product of many probabilities and underflows to 0 for any realistic dataset. The log turns it into a sum of moderate numbers, and because the log is increasing, the same parameters maximize both. Sums are also easier to differentiate and to average over mini-batches.

**L2. What is the output range of the sigmoid, and why is it used for binary classification?** The open interval (0, 1). It turns any real score into something that behaves like a probability, it is smooth, so gradients exist everywhere, and paired with the log-loss its gradient with respect to the score is simply p − y (derived in chapter [1.5](05-matrix-calculus.md)).

**L2. A classifier outputs probability 0 for the class that turns out to be true. What happens to the log-loss, and what do libraries do about it?** The loss term is −log 0, which is infinite, so one example can dominate or break training. Libraries clip predicted probabilities away from 0 and 1 before taking logs, or compute the loss directly from the raw score in a numerically stable form (chapter [1.12](12-numerical-computing.md)).

## Further reading

| Level | Resource | Why read it |
| --- | --- | --- |
| L1 | [Khan Academy, Algebra 2](https://www.khanacademy.org/math/algebra2) | Free practice on exponents, logarithms, functions and series, with instant feedback |
| L1 | Deisenroth, Faisal and Ong, [*Mathematics for Machine Learning*](https://mml-book.github.io/) (Cambridge University Press, 2020), chapters 1–2 | The standard bridge from school math to ML math; the PDF is free |
| L1 | Jeremy Kun, [*A Programmer's Introduction to Mathematics*](https://pimbook.org/) | Mathematics explained for people who already think in code, with code for each chapter |
| L1–L2 | [Wikipedia, Glossary of mathematical symbols](https://en.wikipedia.org/wiki/Glossary_of_mathematical_symbols) | A quick lookup when a paper uses a symbol you have not met |

---

[Contents](../README.md) · [Part I](README.md) · [1.2 Vectors and matrices →](02-vectors-and-matrices.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../LICENSE) · Code: [MIT](../LICENSE-CODE)</sub>
