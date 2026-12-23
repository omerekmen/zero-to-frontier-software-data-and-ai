# 12.13 Time series

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.12 Probabilistic models](../12-probabilistic-models/README.md) · [12.14 Recommender systems →](../14-recommender-systems/README.md) · [Code](code/)

A time series is a list of values in the order in which they happened. Forecasting asks what comes next, and how sure one can be. This chapter covers the classical models (exponential smoothing, ARIMA and state-space models), forecasting with machine learning, and what decides between them: tests that hide the future, ranges that keep their promise, and the question whether anything beats “the same as last year”.

## Level map

Read up to your level, then skim the next one. Each layer assumes the ones before it.

| Level | Read | You will be able to |
| --- | --- | --- |
| L1 | The big idea | Explain what makes data in time different, what a forecast with a range says, and why every test has to hide the future |
| L2 | Formal setup, worked example, Python | Compute autocorrelations, a forecast that returns to its mean, exponential smoothing and a Kalman filter by hand, and implement them so that they match statsmodels and published results |
| L3 | Derivations, in practice, Rust | Derive the models; forecast thousands of series, tomorrow’s electricity and demand that is mostly zero; measure what a law has changed; repair ranges that promise too much; build it all in Rust |
| L4 | Theory and proofs, at scale | Say why two random walks look related, how little a unit root test sees, how far ahead one can see, what estimating costs, and why averages win; plan for millions of series and for numbers that have to add up |
| L5 | Architecture and trade-offs | Choose between a rule of thumb, classical models, one model for all series and a pre-trained one; decide what to forecast, how often to fit, and how to run it |
| L6 | Frontier | Discuss pre-trained forecasting models and what their benchmarks prove, text as an input, and weather forecasts by learned models |

**Prerequisites**

| Chapter | Used in | From level |
| --- | --- | --- |
| [1.7 Probability](../../part-01-mathematical-foundations/07-probability.md) | Variance, covariance, the normal distribution | L2 |
| [1.8 Statistics and inference](../../part-01-mathematical-foundations/08-statistics-and-inference.md) | Maximum likelihood, p-values, confidence intervals | L2 |
| [12.1 Linear regression](../01-linear-regression/README.md) | Least squares, and why correlated errors break its tests | L2 |
| [12.4 Evaluation and metrics](../04-evaluation-and-metrics/README.md) | Cross-validation and leaks | L2 |
| [1.3 Linear algebra in depth](../../part-01-mathematical-foundations/03-linear-algebra-in-depth.md) | Covariance matrices, eigenvalues | L3 |
| [12.9 Ensembles](../09-ensembles/README.md) | Boosting, for forecasts from a table | L3 |
| [2.7 Rust from zero](../../part-02-programming-and-tools/07-rust-from-zero.md) | Rust | L3 |
| [12.12 Probabilistic models](../12-probabilistic-models/README.md) | Hidden chains, conditioning a normal distribution | L3 |
| [12.5 Statistical learning theory](../05-statistical-learning-theory/README.md) | What a finite sample can promise | L4 |

## [L1] The big idea

Every summer, more people fly. In the 1950s the airlines knew that as well as we do. From 1949 to 1960 the number of passengers grew from year to year, and within every year it rose in spring, was highest in July and August, and fell in autumn. Whoever had to order aircraft two years ahead needed a number for July 1960, and a feeling for how wrong it could be.

A **time series** is a list of values in the order in which they happened: passengers per month, megawatts per half hour, sales per day. The picture shows the whole idea of this chapter. A model has seen the years up to 1958 and nothing else. It finds a trend and a season, carries them on, and draws a range around them. Its forecasts are off by 8.5% on average, and all 24 months lie inside the range. The range gets wider with every month, because the future gets darker the further one looks.

![Known until 1958, the model is off by 8.5% in the two years that follow. first_picture.csv from first_picture.py · the airline model, fitted to the years 1949 to 1958](images/1-known-until-1958-the-model-is.png)

*first\_picture.csv from first\_picture.py · the airline model, fitted to the years 1949 to 1958*

**Order is information.** In the earlier chapters, the rows of a table could be shuffled and nothing was lost. Here, yesterday says something about today. That makes a forecast possible, and it breaks the tools that were built for independent rows. A test with shuffled rows lets the model learn from the future. For the electricity demand in this chapter, such a test promises an error of 77 megawatts. The honest test finds 219.

**Four parts of a series.**

- The **level**: where the values are now.
- The **trend**: where they are heading.
- The **season**: what comes back every day, week or year.
- The **rest**: what nobody could have known. No model removes it.

**Three families of methods.**

- **Exponential smoothing** keeps an estimate of level, trend and season, and corrects it a little after every new value.
- **ARIMA** asks how much the next value owes to the last values and to the last surprises.
- **Machine learning** turns the series into a table: one row per moment, with everything that was known by then, and the value to come as the target. It can learn from thousands of series at once, and from the weather, prices and holidays.

**What wins?** Often something simple. On the 3,003 series of a famous competition, the average of three classical methods beats each of the three. It also beats picking the best one for every series. And still, “the same as last year” is better than this average for 29% of the series. So the first forecast of every project should be such a rule of thumb. What cannot beat it is not worth running.

**What can go wrong.** A forecast that has seen something it could not have known. A range that is too narrow: those of the automatic methods in this chapter promise 95% and hold between 73% and 94%. Two series that rise together and have nothing to do with each other. And a good forecast that answers the wrong question: for spare parts that are hardly ever needed, “none” has the smallest average error, and leaves the shelf empty.

**Where it is used.** To order goods, plan shifts, run power stations and buy computing capacity; to see whether a law or a campaign has changed anything; to fill gaps in measurements; and to notice when something no longer behaves as it should.

## [L2] Formal setup

**The series** is a sequence of random variables y₁, y₂, …, seen up to time n. A **forecast** for the **horizon** h describes the distribution of y\_{n+h} given y₁, …, y\_n: by its mean, its median, a range, or a set of quantiles.

**Stationary** is a series whose mean and variance are the same at all times, and in which the covariance of two values depends only on how far apart they are. Then one long series can take the place of many repetitions, and the past says something about the future. The **autocovariance** at lag k and the **autocorrelation** are

```math
\gamma_k = \mathrm{Cov}(y_t, y_{t-k}), \qquad \rho_k = \frac{\gamma_k}{\gamma_0}
```

The **partial autocorrelation** at lag k is what y\_{t−k} still tells about y\_t when the k − 1 values in between are known. A series without any correlation between different times is called **white noise**.

Few real series are stationary. Two steps bring them closer. The logarithm helps when the swings grow with the level. **Differences** remove what wanders: y\_t − y\_{t−1} takes away the level, and y\_t − y\_{t−m} a season of length m. With the backshift B, defined by B y\_t = y\_{t−1}, they are written (1 − B)y\_t and (1 − Bᵐ)y\_t.

**ARMA models** (Box and Jenkins, 1970) build a stationary series from shocks e\_t, which are independent with mean 0 and variance σ²:

```math
\begin{aligned}
y_t =\;& \varphi_1 y_{t-1} + \dots + \varphi_p y_{t-p} \\
&+ e_t + \theta_1 e_{t-1} + \dots + \theta_q e_{t-q}
\end{aligned}
```

The first line remembers values, the second remembers surprises. The two autocorrelations show which kind of memory a series has:

| Model | Autocorrelation | Partial autocorrelation |
| --- | --- | --- |
| AR(p), only values | Fades out | 0 after lag p |
| MA(q), only surprises | 0 after lag q | Fades out |
| ARMA(p, q) | Fades out | Fades out |
| Random walk | Stays close to 1 | Close to 1 at lag 1, then 0 |

**ARIMA(p, d, q)(P, D, Q)\_m** first takes d differences, and D differences over a season of length m. What is left is an ARMA process with weights at the short lags and at the lags m, 2m, …:

```math
\begin{aligned}
&\varphi(B)\,\Phi(B^m)\,(1-B)^d(1-B^m)^D\,y_t \\
&\qquad = \theta(B)\,\Theta(B^m)\,e_t
\end{aligned}
```

The **airline model** (0, 1, 1)(0, 1, 1)₁₂ has only two weights, and it fits surprisingly many monthly series.

**Exponential smoothing** (Brown, 1959; Holt, 1957; Winters, 1960) keeps a level ℓ, a trend b and one value s for every place in the season. Each one-step error e\_t = y\_t − ŷ\_t moves them by a share of itself:

```math
\begin{aligned}
\hat y_t &= \ell_{t-1} + \phi b_{t-1} + s_{t-m} \\
\ell_t &= \ell_{t-1} + \phi b_{t-1} + \alpha e_t \\
b_t &= \phi b_{t-1} + \beta e_t \\
s_t &= s_{t-m} + \gamma e_t
\end{aligned}
```

The weights α, β and γ say how fast the parts follow the data. With ϕ below 1 the trend fades out as the horizon grows, which is often wise.

**State-space models** contain both families. A state x\_t that nobody sees moves by a matrix T and shows one value at a time. This is the hidden chain of 12.12 with a state made of real numbers:

```math
\begin{aligned}
y_t &= z_t^\top x_t + \varepsilon_t, & \varepsilon_t &\sim N(0, r) \\
x_{t+1} &= T x_t + \eta_t, & \eta_t &\sim N(0, Q)
\end{aligned}
```

The **Kalman filter** (Kalman, 1960) carries the mean a\_t and the covariance P\_t of the state, given all values before time t. The value y\_t was expected at z\_tᵀa\_t. Its error v\_t has a known variance f\_t, and it corrects the state in proportion to the **gain**:

```math
\begin{aligned}
v_t &= y_t - z_t^\top a_t, \qquad f_t = z_t^\top P_t z_t + r \\
a &= a_t + \frac{P_t z_t}{f_t}\,v_t, \qquad P = P_t - \frac{P_t z_t z_t^\top P_t}{f_t} \\
a_{t+1} &= T a, \qquad P_{t+1} = T P T^\top + Q
\end{aligned}
```

If y\_t is missing, the second line is left out.

**Fitting.** If the model is right, the errors v\_t are independent and normal with the variances f\_t. So the likelihood of a whole series is a product over its one-step forecasts, and the parameters that maximise it can be searched. Models with different numbers of parameters are compared by AICc = −2 ln L + 2kn/(n − k − 1), where L is the largest likelihood and k counts everything that was fitted (Hurvich and Tsai, 1989). Smaller is better.

**Scores** decide what a good forecast is, and so they decide which one wins:

| Score | Formula for one value | Smallest for |
| --- | --- | --- |
| Squared error | (y − ŷ)² | The mean |
| Absolute error | \|y − ŷ\| | The median |
| Pinball loss at τ | τ(y − q) above q, (1 − τ)(q − y) below | The quantile τ |
| MASE | Mean absolute error, divided by that of “the same as one season ago” on the past | The median |
| sMAPE | 200\|y − ŷ\|/(\|y\| + \|ŷ\|), in percent | Close to the median; avoid it near 0 |

MASE (Hyndman and Koehler, 2006) has no unit, so it can be averaged over series of dollars, tons and people. Below 1 means a smaller error than the rule of thumb had on the past.

**Tests.** Learn from the values up to time n, forecast n + 1, …, n + h, and compare. Then move n forward and repeat. This is called a **rolling origin** or a backtest. Nothing that was unknown at time n may enter: no later value, no average that contains one, and no weather that had not been forecast by then.

## [L2] Worked example

Six small problems, one for each idea. Everything can be checked by hand, and worked\_example.py prints it.

**1. What a series remembers.** The values 4, 6, 5, 3, 2, 4 have the mean 4. The gaps to the mean are 0, 2, 1, −1, −2, 0, and their squares add up to 10. For lag 1, multiply every gap by the one before and add up: 0 + 2 − 1 + 2 + 0 = 3. For lag 2, by the one two steps before: 0 − 2 − 2 + 0 = −4.

| Lag | 1 | 2 | 3 |
| --- | --- | --- | --- |
| Sum of products | 3 | −4 | −4 |
| Autocorrelation | 0.3 | −0.4 | −0.4 |

The partial autocorrelation at lag 2 asks what is left when the value in between is known: (−0.4 − 0.3²)/(1 − 0.3²) = −0.538.

**2. A series that returns.** Its mean is 10, and of every gap to the mean 80% is left one step later: an AR(1) with φ = 0.8. The shocks have the variance 1, and the last value is 15. The forecast goes back to 10, and the variance of its error grows by 0.64ʰ with every step more:

| Steps ahead | 1 | 2 | 3 | 5 | 10 | Far away |
| --- | --- | --- | --- | --- | --- | --- |
| Forecast | 14 | 13.2 | 12.56 | 11.64 | 10.54 | 10 |
| Variance | 1 | 1.64 | 2.05 | 2.48 | 2.75 | 1/(1 − 0.64) = 2.78 |
| 95% within ± | 1.96 | 2.51 | 2.81 | 3.09 | 3.25 | 3.27 |

Far away, the last value no longer matters. The forecast is the mean, and its range is that of the series itself.

**3. Exponential smoothing by one half.** The values are 10, 12, 11, 15. Start with the level 10. Every new value moves it halfway towards itself: 10, 11, 11, 13. The forecast is 13. It is a weighted mean of all values, with the weights 1/8, 1/8, 1/4 and 1/2.

**4. The same values, and a Kalman filter.** Suppose the level wanders by shocks of variance 1, and every value shows it with noise of variance 2. Nothing is known before the first value, so the filter believes it entirely:

| Value | Variance before | Gain | Level after | Variance after |
| --- | --- | --- | --- | --- |
| 10 | Unlimited | 1 | 10 | 2 |
| 12 | 2 + 1 = 3 | 3/(3 + 2) = 0.6 | 10 + 0.6 · 2 = 11.2 | 3 · 0.4 = 1.2 |
| 11 | 2.2 | 2.2/4.2 = 0.524 | 11.095 | 1.048 |
| 15 | 2.05 | 0.506 | 13.071 | 1.012 |

The gain falls towards 1/2: with the variance 2 before a value, the gain is 2/(2 + 2) = 1/2, the variance after it 1, and before the next one 2 again. So in the long run, this filter is the exponential smoothing of problem 3. What it does better is the start, where it knows how little it knows.

**5. Which number is the best forecast?** The demand of the last five months was 0, 0, 0, 0, 5. A missing part costs 9, and one left over costs 1:

| Forecast | Mean absolute error | Mean squared error | Cost |
| --- | --- | --- | --- |
| 0, the median | 1.0 | 5 | 9 |
| 1, the mean | 1.6 | 4 | 8 |
| 5, the 90% quantile | 4.0 | 20 | 4 |

Three scores, three winners. Whoever chooses the score chooses the forecast.

**6. An error without a unit.** The past was 10, 14, 11, 13. Its steps are 4, 3 and 2, so “the same as last time” was wrong by 3 on average. The forecasts 13, 13 miss the values 15, 12 by 2 and 1, which is 1.5 on average. MASE is 1.5/3 = 0.5.

## [L2] Python

Four scripts build the models from scratch and check them against statsmodels or a published result. The listings show the methods. Helpers, the comparisons and the data are in the [code bundle](code/).

| Script | What it shows |
| --- | --- |
| series.py | Autocorrelation, partial autocorrelation, and a test for what a model has left over |
| kalman.py | The Kalman filter, the smoother, and fitting |
| arima.py | Seasonal ARIMA with the exact likelihood |
| ets.py | Exponential smoothing with the best start, and the choice of its parts |
| scores.py | MASE, sMAPE, pinball loss, and test windows that move forward in time |

**The data.** The yearly flow of the Nile from 1871 to 1970, and the airline passengers of Box and Jenkins. Later sections add road casualties in Great Britain, the 3,003 series of the M3 competition, 414 hourly series of the M4 competition, the electricity demand of the Australian state of Victoria, 2,674 spare parts, and overnight trips in Australia. data.py downloads them and checks every file.

### Memory: series.py

levinson turns the best forecast from k − 1 values into the best one from k values (derivation 4). The weight of the newest value is the partial autocorrelation.

```python
"""What a series remembers: autocorrelation, partial autocorrelation, and a test for what a
model has left over."""

import numpy as np
from scipy.stats import chi2

type Array = np.ndarray


def difference(x: Array, lag: int = 1) -> Array:
    return x[lag:] - x[:-lag]


def acf(x: Array, lags: int) -> Array:
    """The correlation of the series with itself, 0 to `lags` steps earlier."""
    x = x - x.mean()
    return np.array([x[k:] @ x[: len(x) - k] for k in range(lags + 1)]) / (x @ x)


def levinson(r: Array) -> tuple[Array, Array]:
    """The best linear forecast from the last values, for one value more in every round
    (Durbin and Levinson). Returns the weights of the last round, and the newest weight of
    every round, which is the partial autocorrelation."""
    phi, partial, left = np.zeros(0), np.ones(len(r)), 1.0
    for k in range(1, len(r)):
        partial[k] = (r[k] - phi @ r[k - 1 : 0 : -1]) / left
        phi = np.append(phi - partial[k] * phi[::-1], partial[k])
        left *= 1 - partial[k] ** 2
    return phi, partial


def pacf(x: Array, lags: int) -> Array:
    return levinson(acf(x, lags))[1]


def ljung_box(x: Array, lags: int, fitted: int = 0) -> tuple[float, float]:
    """Is anything left to remember? The statistic and its p-value."""
    n, r = len(x), acf(x, lags)[1:]
    q = n * (n + 2) * np.sum(r**2 / (n - np.arange(1, lags + 1)))
    return float(q), float(chi2.sf(q, lags - fitted))
```

The autocorrelations of the airline passengers show what the differences do:

| Lag | 1 | 2 | 3 | 12 | 13 |
| --- | --- | --- | --- | --- | --- |
| Logarithm | 0.954 | 0.899 | 0.851 | 0.762 | 0.717 |
| Its yearly difference | 0.714 | 0.623 | 0.480 | −0.243 | −0.143 |
| Both differences | −0.341 | 0.105 | −0.202 | −0.387 | 0.152 |

The logarithm remembers everything. The yearly difference removes the season, but its level still wanders. After both differences, two clear spikes are left, at the lags 1 and 12. That is the footprint of the airline model: one weight for the last surprise, and one for the surprise of a year ago.

Simulated series confirm the table of the formal setup. With φ = 0.8, the autocorrelation fades (0.81, 0.65, 0.53) and the partial one stops (0.81, 0.01). With θ = 0.8 it is the other way round: 0.49, 0.02 against 0.49, −0.30, 0.21. All results agree with statsmodels to 13 digits or more.

### Hidden levels: kalman.py

The function run is the filter of the formal setup, line by line. smooth goes back in time and lets later values correct earlier states. fit searches the variances with the largest likelihood.

```python
"""Linear state-space models with one value per time: the Kalman filter, the smoother, and
fitting by maximum likelihood. A missing value (NaN) is a step without an update."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize

type Array = np.ndarray


@dataclass
class Model:
    """value = see @ state + noise; next state = move @ state + shock."""

    see: Array  # one row for all times, or one row per time
    move: Array
    shock: Array  # covariance
    noise: float  # variance
    mean: Array  # of the first state
    cov: Array


@dataclass
class Filtered:
    """Before and after each value: the state, its covariance; and the value's forecast."""

    before: Array
    before_cov: Array
    after: Array
    after_cov: Array
    forecast: Array
    variance: Array


def run(model: Model, y: Array) -> Filtered:
    n, k = len(y), len(model.mean)
    see = np.broadcast_to(model.see, (n, k))
    a, p = model.mean, model.cov
    before, after = np.empty((n, k)), np.empty((n, k))
    before_cov, after_cov = np.empty((n, k, k)), np.empty((n, k, k))
    forecast, variance = np.empty(n), np.empty(n)
    for t in range(n):
        before[t], before_cov[t] = a, p
        seen = p @ see[t]
        forecast[t], variance[t] = see[t] @ a, see[t] @ seen + model.noise
        if not np.isnan(y[t]):
            gain = seen / variance[t]
            a = a + gain * (y[t] - forecast[t])
            p = p - np.outer(gain, seen)
        after[t], after_cov[t] = a, p
        a, p = model.move @ a, model.move @ p @ model.move.T + model.shock
    return Filtered(before, before_cov, after, after_cov, forecast, variance)


def log_likelihood(f: Filtered, y: Array, skip: int = 0) -> float:
    """The sum over the one-step forecasts, without the first `skip` values."""
    use = ~np.isnan(y)
    use[:skip] = False
    gap, v = (y - f.forecast)[use], f.variance[use]
    return float(-0.5 * np.sum(np.log(2 * np.pi * v) + gap**2 / v))


def smooth(model: Model, f: Filtered) -> tuple[Array, Array]:
    """The states and their covariances, given all values (Rauch, Tung and Striebel)."""
    state, cov = f.after.copy(), f.after_cov.copy()
    for t in range(len(state) - 2, -1, -1):
        ahead = f.before_cov[t + 1]
        back = np.linalg.solve(ahead, model.move @ f.after_cov[t]).T
        state[t] += back @ (state[t + 1] - f.before[t + 1])
        cov[t] += back @ (cov[t + 1] - ahead) @ back.T
    return state, cov


def fit(build: Callable[[Array], Model], y: Array, start: Array, skip: int) -> Array:
    """The logarithms of the variances with the largest likelihood."""

    def loss(x: Array) -> float:
        return -log_likelihood(run(build(x), y), y, skip)

    return minimize(loss, start, method="Nelder-Mead", options={"xatol": 1e-5}).x


def local_level(x: Array) -> Model:
    """A level that wanders: x holds the logarithms of the noise and the shock variance."""
    one = np.eye(1)
    return Model(one[0], one, np.exp(x[1]) * one, np.exp(x[0]), np.zeros(1), 1e9 * one)
```

**The Nile** is modelled as a level that wanders under noise. The fit gives the noise a variance of 15,099 and the shocks of the level 1,469, exactly the values in Durbin and Koopman (2012). In the years 1, 2, 3, 5 and 10 the gain is 1, 0.523, 0.383, 0.297 and 0.268, and then it stays at 0.267. From there on, the filter is an exponential smoothing with α = 0.267.

**Filtering or smoothing?** In 1898 the river carried 1,100 units, and by then the filter put its level at 1,133. In hindsight the level was 1,000 ± 48, because the flow stayed low from 1899 on, when the building of a dam at Aswan began. Both numbers are right. The first one could have been known in 1898, the second one could not. Only the first may appear in a test of forecasts.

**Gaps** need no special treatment. Without the years 1891 to 1910 and 1931 to 1950, the filter simply goes on without corrections, and the range widens until values return. The level of 1900, in the middle of the first gap, is 903 with a standard deviation of 99; at its edge, in 1890, the standard deviation is 60.

![Where measurements are missing, the doubt grows until they return. nile.csv from kalman.py · 60 of the 100 years are known to the model](images/2-where-measurements-are-missing-the-doubt.png)

*nile.csv from kalman.py · 60 of the 100 years are known to the model*

### Values and surprises: arima.py

The errors of an ARMA process come from a small Kalman filter too. Its state holds what is known so far about the next r values. stable keeps the search inside the stationary models: any numbers become partial autocorrelations between −1 and 1, and these become weights. The variance σ² need not be searched, because its best value is the mean of the scaled squared errors.

```python
"""Seasonal ARIMA models, fitted by exact maximum likelihood. An order is written
((p, d, q), (P, D, Q)), as in the airline model ((0, 1, 1), (0, 1, 1))."""

from dataclasses import dataclass

import numpy as np
from scipy.linalg import solve_discrete_lyapunov
from scipy.optimize import minimize

from series import difference, levinson

type Array = np.ndarray
type Order = tuple[tuple[int, int, int], tuple[int, int, int]]


def stable(x: Array) -> Array:
    """Any numbers to the weights of a stationary autoregression: they become partial
    autocorrelations, which only have to lie between -1 and 1 (Monahan, 1984)."""
    phi = np.zeros(0)
    for r in x / np.sqrt(1 + x**2):
        phi = np.append(phi - r * phi[::-1], r)
    return phi


def spread(weights: Array, season: int) -> Array:
    """1 - w1 B^s - w2 B^2s - ... as a polynomial in B, the step back by one."""
    out = np.zeros(len(weights) * season + 1)
    out[0], out[season::season] = 1, -weights
    return out


def errors(y: Array, ar: Array, ma: Array) -> tuple[Array, Array]:
    """The one-step errors of an ARMA process and their variances in units of the shock's:
    a Kalman filter whose state holds the next forecasts (Harvey). `ar` and `ma` are
    polynomials with a leading 1."""
    r = max(len(ar) - 1, len(ma))
    move = np.zeros((r, r))
    move[: len(ar) - 1, 0] = -ar[1:]
    move[: r - 1, 1:] = np.eye(r - 1)
    load = np.append(ma, np.zeros(r - len(ma)))
    shock = np.outer(load, load)
    a, p = np.zeros(r), solve_discrete_lyapunov(move, shock)
    gap, variance = np.empty(len(y)), np.empty(len(y))
    for t, value in enumerate(y):
        gap[t], variance[t] = value - a[0], p[0, 0]
        gain = p[:, 0] / p[0, 0]
        a, p = a + gain * gap[t], p - np.outer(gain, p[0])
        a, p = move @ a, move @ p @ move.T + shock
    return gap, variance


@dataclass
class Arima:
    order: Order
    season: int
    ar: Array  # polynomials without the differences
    ma: Array
    mean: float
    sigma2: float
    log_likelihood: float
    y: Array
    shocks: Array  # the one-step errors at the end of the series

    @property
    def aicc(self) -> float:
        (p, d, q), (sp, sd, sq) = self.order
        n = len(self.y) - d - sd * self.season
        k = p + q + sp + sq + 1 + (d + sd == 0)
        return -2 * self.log_likelihood + 2 * k * n / (n - k - 1)

    def forecast(self, horizon: int) -> tuple[Array, Array]:
        """Mean and standard deviation of the next values."""
        (_, d, _), (_, sd, _) = self.order
        whole = self.ar
        for lag in [1] * d + [self.season] * sd:
            whole = np.convolve(whole, spread(np.ones(1), lag))
        y, e = list(self.y - self.mean), list(self.shocks)
        for _ in range(horizon):
            past = sum(w * y[-i] for i, w in enumerate(whole[1:], 1))
            y.append(sum(w * e[-i] for i, w in enumerate(self.ma[1:], 1)) - past)
            e.append(0.0)
        # what a shock does to the values after it
        psi = np.append(self.ma, np.zeros(horizon))[:horizon]
        for j in range(1, horizon):
            back = min(j, len(whole) - 1)
            psi[j] -= whole[1 : back + 1] @ psi[j - back : j][::-1]
        sd_ahead = np.sqrt(self.sigma2 * np.cumsum(psi**2))
        return np.array(y[-horizon:]) + self.mean, sd_ahead


def fit(y: Array, order: Order, season: int = 1) -> Arima:
    (p, d, q), (sp, sd, sq) = order
    w = y
    for lag in [1] * d + [season] * sd:
        w = difference(w, lag)
    free = d + sd == 0  # the mean is a parameter only without differences

    def polynomials(x: Array) -> tuple[Array, Array]:
        a, b, c, e = np.split(x, np.cumsum([p, sp, q]))
        ar = np.convolve(spread(stable(a), 1), spread(stable(b), season))
        ma = np.convolve(spread(stable(c), 1), spread(stable(e), season))
        return ar, ma

    def loss(x: Array) -> float:
        shift = x[-1] * w.std() if free else 0.0
        gap, v = errors(w - shift, *polynomials(x[: p + sp + q + sq]))
        return 0.5 * float(np.sum(np.log(v)) + len(w) * np.log(np.mean(gap**2 / v)))

    start = np.zeros(p + sp + q + sq + free)
    if p:  # the weights that the autocorrelations suggest
        r = np.array([w[k:] @ w[: len(w) - k] for k in range(p + 1)])
        partial = levinson(r / r[0])[1][1:]
        start[:p] = partial / np.sqrt(1 - partial**2)
    if free:
        start[-1] = w.mean() / w.std()
    x = minimize(loss, start, method="BFGS").x if len(start) else start
    ar, ma = polynomials(x[: p + sp + q + sq])
    mean = float(x[-1] * w.std()) if free else 0.0
    gap, v = errors(w - mean, ar, ma)
    sigma2 = float(np.mean(gap**2 / v))
    total = -loss(x) - 0.5 * len(w) * (np.log(2 * np.pi) + 1)
    return Arima(order, season, ar, ma, mean, sigma2, total, y, gap)
```

**The airline passengers.** Fitted to their logarithm, the model finds the same four numbers as statsmodels: the weights −0.4018 and −0.5569, the variance 0.001348 and the log-likelihood 244.70. What it leaves over passes for noise (Ljung–Box test, p = 0.37). Among 36 orders with both differences it has the smallest AICc, −483.2, ahead of (2, 1, 1)(0, 1, 1) with −481.8. Fitted to the first ten years only, it forecasts the last two with an error of 8.5%. The same month of the last known year is off by 15.5%.

### Level, trend and season: ets.py

Exponential smoothing has a state as well, but only one source of chance: the error of the forecast is also what moves the state (Hyndman et al., 2002). In a short series the start matters. All errors are linear in the first state, so for given weights the best start is a least-squares problem (derivation 7). Only α, β, γ and ϕ are left to search.

```python
"""Exponential smoothing with a level, a trend and a season that add up. The state
(level, trend, last season) moves by a share of every one-step error."""

from dataclasses import dataclass
from itertools import product

import numpy as np
from scipy.optimize import minimize

type Array = np.ndarray


@dataclass
class Shape:
    """Which parts the model has; a damped trend fades out with the horizon."""

    trend: bool
    damped: bool
    season: int  # 1: none

    @property
    def size(self) -> int:
        return 1 + self.trend + (self.season if self.season > 1 else 0)

    def matrices(self, x: Array) -> tuple[Array, Array, Array]:
        """forecast = see @ state; next state = move @ state + gain * error."""
        alpha, beta, gamma, phi = x
        see, gain = np.zeros(self.size), np.zeros(self.size)
        move = np.eye(self.size)
        see[0], gain[0] = 1, alpha
        if self.trend:
            see[1] = move[0, 1] = move[1, 1] = phi if self.damped else 1
            gain[1] = beta
        if self.season > 1:  # the oldest value of the season is used, then goes last
            first = 1 + self.trend
            see[first], gain[-1] = 1, gamma
            move[first:, first:] = np.roll(np.eye(self.season), 1, axis=1)
        return see, move, gain


@dataclass
class Smoothing:
    shape: Shape
    weights: Array  # alpha, beta, gamma, phi
    state: Array  # after the last value
    sigma2: float
    aicc: float

    def forecast(self, horizon: int) -> tuple[Array, Array]:
        """Mean and standard deviation of the next values."""
        see, move, gain = self.shape.matrices(self.weights)
        mean, psi, state, effect = np.empty(horizon), np.ones(horizon), self.state, gain
        for h in range(horizon):
            mean[h], state = see @ state, move @ state
            if h + 1 < horizon:
                psi[h + 1], effect = see @ effect, move @ effect
        return mean, np.sqrt(self.sigma2 * np.cumsum(psi**2))


def best_start(shape: Shape, x: Array, y: Array) -> tuple[Array, Array]:
    """The errors are linear in the first state, so the best one is a least-squares
    problem. Returns the errors and the first state."""
    see, move, gain = shape.matrices(x)
    zero, seen = np.empty(len(y)), np.empty((len(y), shape.size))
    state, row = np.zeros(shape.size), see
    for t, value in enumerate(y):  # start at 0, and note what a first state would add
        zero[t], seen[t] = value - see @ state, row
        state = move @ state + gain * zero[t]
        row = row @ move - (row @ gain) * see
    first = np.linalg.lstsq(seen, zero, rcond=None)[0]
    return zero - seen @ first, first


def fit(y: Array, shape: Shape) -> Smoothing:
    used = [True, shape.trend, shape.season > 1, shape.damped]

    def whole(x: Array) -> Array:
        """beta <= alpha and gamma <= 1 - alpha, as usual for exponential smoothing."""
        out = np.array([0.0, 0.0, 0.0, 1.0])
        out[used] = x
        return out * [1, out[0], 1 - out[0], 1]

    def loss(x: Array) -> float:
        return np.log(np.mean(best_start(shape, whole(x), y)[0] ** 2))

    limits = [(1e-4, 0.9999)] * 3 + [(0.8, 0.98)]
    limits = [pair for pair, u in zip(limits, used, strict=True) if u]
    starts = [[max(low, first) for low, _ in limits] for first in (0.1, 0.5)]
    runs = [minimize(loss, s, method="L-BFGS-B", bounds=limits) for s in starts]
    x = whole(min(runs, key=lambda r: r.fun).x)
    error, state = best_start(shape, x, y)
    _, move, gain = shape.matrices(x)
    for e in error:
        state = move @ state + gain * e
    n, sigma2 = len(y), float(np.mean(error**2))
    k = sum(used) + shape.size - (shape.season > 1) + 1  # a season adds up to anything
    aicc = n * (np.log(2 * np.pi * sigma2) + 1) + 2 * k * n / max(n - k - 1, 0.1)
    return Smoothing(shape, x, state, sigma2 * n / max(n - k + 1, 1), aicc)


def choose(y: Array, season: int = 1) -> Smoothing:
    """The shape with the smallest AICc."""
    trends = [(False, False), (True, False), (True, True)]
    fits = [fit(y, Shape(*trend, m)) for trend, m in product(trends, {1, season})]
    return min(fits, key=lambda f: f.aicc)
```

**The airline passengers again.** For the first ten years, the smallest AICc goes to a trend that does not fade and a season, with α = 0.77 and with β and γ at 0. So the level follows the data, while the growth and the pattern of the year stay as they are. The last two years are 5.8% off, less than with ARIMA, with a MASE of 0.49. statsmodels stops its search at α = 1 with squared errors of 0.15071, against 0.14347 here. On the logarithm, the forecasts of the two differ by 0.011 at most.

**The Nile again.** With a level only, the best α is 0.246, close to the 0.267 of the Kalman filter. The two models are relatives (derivation 6), but they treat the start differently.

## [L3] Derivations

Eight short derivations: four for ARIMA models, two for the Kalman filter, one for the start of an exponential smoothing, and one for the scores.

### 1. Why a series returns, or does not

Take y\_t = φy\_{t−1} + e\_t and put the equation into itself again and again:

```math
y_t = e_t + \varphi e_{t-1} + \varphi^2 e_{t-2} + \varphi^3 e_{t-3} + \dots
```

The sum settles if |φ| < 1. The shocks are independent, so their variances add up to γ₀ = σ²(1 + φ² + φ⁴ + …) = σ²/(1 − φ²). Multiply the first equation by y\_{t−k} and take the mean: γ\_k = φγ\_{k−1}, and so ρ\_k = φᵏ. With φ = 1 nothing fades. The value is the sum of all shocks so far, its variance grows with time, and there is no mean to return to: a random walk.

With more lags the argument is the same for a matrix. The series is stationary if all eigenvalues of T, in the state-space form, lie inside the unit circle.

### 2. What a shock does later

Write any of these models as a sum over its shocks, y\_t = e\_t + ψ₁e\_{t−1} + ψ₂e\_{t−2} + … . For an ARIMA model, comparing the two sides of φ(B)ψ(B) = θ(B), with the differences counted as a part of φ(B), gives the weights one after another:

```math
\psi_0 = 1, \qquad \psi_j = \theta_j + \varphi_1 \psi_{j-1} + \dots + \varphi_p \psi_{j-p}
```

A forecast made at time n knows all shocks up to n. What it misses of the value h steps later is e\_{n+h} + ψ₁e\_{n+h−1} + … + ψ\_{h−1}e\_{n+1}. So the variance of the error is

```math
\sigma^2 \left(1 + \psi_1^2 + \dots + \psi_{h-1}^2\right)
```

For an AR(1) the weights are φʲ, and the sum has a limit. For a random walk they are all 1, and the error grows like √h. For a level smoothed with α, they are α from the first step on.

### 3. Two models, one series

The moving average y\_t = e\_t + θe\_{t−1} has the autocorrelation θ/(1 + θ²) at lag 1 and 0 after it. Replace θ by 1/θ and nothing changes. The data cannot tell the two apart, but only one of them can be used. To forecast, one needs the last shock, and it has to be found from the values:

```math
e_t = y_t - \theta e_{t-1} = y_t - \theta y_{t-1} + \theta^2 y_{t-2} - \dots
```

If |θ| < 1, a wrong guess at the start fades out. If |θ| > 1, it explodes. The first kind is called **invertible**, and it is the one that every program returns. The equation also says that a moving average is an autoregression without end, with fading weights. That is why a long autoregression can stand in for it (Theory, result 1).

### 4. The best weights, one at a time

The best linear forecast from the last k values leaves an error that is uncorrelated with each of them. That is one equation per lag (Yule and Walker):

```math
\sum_{j=1}^{k} \varphi_j\, \rho_{|i-j|} = \rho_i, \qquad i = 1, \dots, k
```

Solved directly, they cost about k³ operations. But a stationary series looks the same forwards and backwards. Suppose the weights for k − 1 values are known. The value one step further back can be forecast from the same k − 1 values with the same weights in reverse order. What is new in it is the error of that forecast, and one number says how much it helps:

```math
\begin{aligned}
\pi_k &= \frac{\rho_k - \sum_{j \lt k} \varphi_{k-1,j}\,\rho_{k-j}}{v_{k-1}} \\
\varphi_{k,j} &= \varphi_{k-1,j} - \pi_k\,\varphi_{k-1,k-j}, \qquad \varphi_{k,k} = \pi_k \\
v_k &= v_{k-1}\,(1 - \pi_k^2)
\end{aligned}
```

Here v\_k is the share of the variance that is left, starting with v₀ = 1. This is the recursion of Durbin and Levinson, with about k² operations for all orders up to k. π\_k is the partial autocorrelation. Since v\_k cannot be negative, it lies between −1 and 1. And every choice of such numbers belongs to exactly one stationary autoregression, which is what the function stable uses.

### 5. The Kalman filter is one rule, used twice

Let the state, given all values before time t, be normal with mean a and covariance P. The value y = zᵀx + ε is then normal too, with mean zᵀa and variance f = zᵀPz + r, and its covariance with the state is Pz. Conditioning one part of a normal distribution on another (12.12) gives

```math
x \mid y \;\sim\; N\!\left(a + \frac{Pz}{f}(y - z^\top a),\;\; P - \frac{P z z^\top P}{f}\right)
```

The step to the next time is a linear map plus noise, which turns a and P into Ta and TPTᵀ + Q. That is the whole filter. The covariances do not depend on the values, so they can be computed in advance. And the density of the whole series is the product of the densities of the one-step errors, because p(y₁, …, y\_n) is the product of all p(y\_t | values before t).

### 6. Three names for one model

Let a level wander by shocks of variance q under noise of variance r. The variance before each value follows

```math
P_{t+1} = \frac{P_t\, r}{P_t + r} + q
```

and settles where P² − qP − qr = 0, that is at P = (q + √(q² + 4qr))/2. The gain settles with it, at K = P/(P + r), and satisfies K²/(1 − K) = q/r. From then on the level moves by K times the last error: this is **exponential smoothing** with α = K. With q = 1 and r = 2 it gives 1/2, as in the worked example. With 1,469 and 15,099, it gives the 0.267 of the Nile.

Now look at the values themselves. Each one is y\_t = a\_t + v\_t, and a\_t = a\_{t−1} + Kv\_{t−1}. Subtract the value before:

```math
y_t - y_{t-1} = v_t - (1 - K)\, v_{t-1}
```

This is an **ARIMA(0, 1, 1)** with θ = −(1 − α). Muth found it in 1960: exponential smoothing, until then a rule of thumb, is the best possible forecast for a level that wanders.

### 7. The best start of an exponential smoothing

The state follows x\_{t+1} = Tx\_t + g(y\_t − zᵀx\_t) = Dx\_t + gy\_t with D = T − gzᵀ. Let e⁰\_t be the errors of a run that starts at 0. A run that starts at x₀ has the errors

```math
e_t = e_t^0 - z^\top D^t x_0
```

because the start only travels through the powers of D. So the best x₀ is a least-squares problem with the rows zᵀDᵗ, and each row comes from the one before: row · T − (row · g) zᵀ. No matrix has to be multiplied by another. The formula also shows when the start is forgotten: when all eigenvalues of D lie inside the unit circle.

### 8. Which number is best for which score

Let Y be the future value and q the forecast. The mean pinball loss at τ has the slope

```math
-\tau\, P(Y \gt q) + (1 - \tau)\, P(Y \lt q) = P(Y \lt q) - \tau
```

for a continuous Y. It is 0 where q is the quantile τ. For τ = 1/2 the loss is half the absolute error, so its best forecast is the median. For the squared error the slope is −2E\[Y − q\], which is 0 at the mean.

A shop pays c for every unit that is missing and d for every unit left over. Divided by c + d, that is the pinball loss at τ = c/(c + d). With 9 and 1, the best stock is the 90% quantile of the demand. This is the oldest result of inventory theory, and it says that a forecast for a decision is hardly ever a mean.

## [L3] In practice

Six jobs that come up again and again: thousands of unknown series, a plan for tomorrow, one model for many series, the effect of a decision, demand that is mostly zero, and ranges that keep their promise.

### 1. Thousands of series and no time: which\_model.py

The M3 competition (Makridakis and Hibon, 2000) asked for forecasts of 3,003 series from business, demography and finance. Nothing is known about them except the numbers and the calendar. Nobody can look at each one, so a program has to choose. The package statsforecast fits three automatic methods: exponential smoothing and ARIMA, each with a search for the best form, and the Theta method (Assimakopoulos and Nikolopoulos, 2000), an exponential smoothing with half the slope of a straight line. The table shows MASE for the values that came next:

| Method | Yearly | Quarterly | Monthly | Other | All 3,003 |
| --- | --- | --- | --- | --- | --- |
| The same as one season ago | 3.172 | 1.425 | 1.146 | 3.089 | 1.764 |
| Exponential smoothing | 2.695 | 1.143 | 0.863 | 1.801 | 1.382 |
| Theta | 2.598 | 1.103 | 0.861 | 2.014 | 1.362 |
| ARIMA | 2.882 | 1.191 | 0.876 | 1.852 | 1.443 |
| Average of the three | 2.601 | 1.075 | 0.829 | 1.801 | 1.328 |
| The best one per series, chosen on the end of its past | 2.801 | 1.158 | 0.856 | 1.836 | 1.406 |

**The average wins.** Theta, the best single method, is worse by 0.034, with a 95% range over the series from 0.009 to 0.057. For the monthly series, the average reaches a sMAPE of 13.85. That is what the winner of the competition had in the year 2000.

**Choosing is worse than not choosing.** Every series was also cut at an earlier point, and the method with the smallest error there was used. It sounds careful, and it is worse than using Theta for everything. The method that won on the past wins again in 34% of the series. A die with three faces would do as well. The three methods are close to each other, and one test on a few values cannot tell them apart (Theory, result 6).

### 2. Tomorrow’s electricity: demand.py

Every midnight, a grid operator needs the demand of the next day for each half hour. The data are the electricity demand of Victoria with the temperature in Melbourne. The models learn from 2012 and 2013 and are tested on 2014. A linear model gets one level for every half hour, apart for working days, Saturdays and Sundays, and lines with a bend for the temperature. Boosting gets the same facts as they are. The mean error in megawatts depends on what the model may know:

| Known at midnight | Linear | Boosting |
| --- | --- | --- |
| The calendar, and the demand of the last two weeks | 249 | 211 |
| … and yesterday’s temperature | 249 | 210 |
| … and today’s temperature, as if the weather forecast were perfect | 173 | 135 |
| … and the demand half an hour before | 59 | 45 |

The same half hour yesterday is off by 367 megawatts, the same one a week ago by 343.

**The last line is a leak.** At midnight, nobody knows the demand at half past four in the afternoon. The model answers another question, that of the next half hour, and it would fail on the first day in use. The line above it is half a leak: weather forecasts exist, but they are not perfect. An honest test uses the weather forecasts as they were issued on that day, not the weather that came.

**The peak.** On January 16, 2014, at 38.8 degrees, the demand at 5 p.m. was 9,345 megawatts. In the two years of training it had never been above 8,897. Boosting said 7,633, although it knew the temperature. A tree can only return averages of what it has seen (12.8). The linear model said 8,533, because its line goes on. Above 7,500 megawatts its error is 848, and that of boosting 1,327. So the better model on average is the worse one in the hours that decide whether the lights stay on. Without the weather, “the same as yesterday” beats both of them in these hours, with 992: heat waves last for days.

![At the record, boosting is 1,712 megawatts too low and the linear model 812. demand.csv from demand.py · both models have the features of the third line of the table](images/3-at-the-record-boosting-is-1.png)

*demand.csv from demand.py · both models have the features of the third line of the table*

**A test with shuffled rows** promises an error of 77 megawatts for the second line of the table. If the model only learns from the past, the error on four months of 2013 is 219. The half hours before and after every shuffled test row are in the training data, and they give the answer away.

### 3. One model for many series: lags.py

An ARIMA model learns its weights from one series. Many short series together can teach much more, if they are put into one table. Every row holds what was known at some hour of some series, in units of the mean of its last week. Then a small series looks like a large one. The target is the value h hours later, and h is a feature like the others.

```python
"""Forecasting as regression: every row holds what was known at some hour, and the target is
the value h hours later. One model learns from all series at once."""

import numpy as np
from xgboost import XGBRegressor

from data import Series

type Array = np.ndarray


def features(y: Array, now: Array, ahead: Array) -> Array:
    """What is known at the times `now` about the value `ahead` steps later, in units of
    the level of the last week. The lags count back from the same hour of the last day."""
    # the hour of the target, on the last day on which it is known
    base = now + ahead - 24 * ((ahead + 23) // 24)
    known = np.stack([y[np.maximum(base - 24 * d, 0)] for d in range(7)], axis=1)
    recent = np.stack([y[now - lag] for lag in (0, 1, 2, 24, 25, 168)], axis=1)
    total = np.concatenate([[0], np.cumsum(y)])
    day, week = ((total[now + 1] - total[now + 1 - w]) / w for w in (24, 168))
    level = np.maximum(week, 1e-9)
    x = np.column_stack([known, recent, known.mean(1), day]) / level[:, None]
    return np.column_stack([x, ahead, level])


def table(
    series: list[Series], horizon: int, step: int, seed: int
) -> tuple[Array, Array]:
    """Rows from every series: a random horizon for every `step`-th time."""
    rng = np.random.default_rng(seed)
    rows, targets = [], []
    for s in series:
        now = np.arange(24 * 8, len(s.past) - horizon, step)
        ahead = rng.integers(1, horizon + 1, len(now))
        x = features(s.past, now, ahead)
        rows.append(x[:, :-1])
        targets.append(s.past[now + ahead] / x[:, -1])
    return np.concatenate(rows), np.concatenate(targets)


def forecast(model: XGBRegressor, s: Series, horizon: int) -> Array:
    now, ahead = np.full(horizon, len(s.past) - 1), np.arange(1, horizon + 1)
    x = features(s.past, now, ahead)
    return model.predict(x[:, :-1]) * x[:, -1]


def boost(depth: int) -> XGBRegressor:
    return XGBRegressor(
        n_estimators=600,
        learning_rate=0.05,
        max_depth=depth,
        subsample=0.8,
        colsample_bytree=0.8,
        objective="reg:absoluteerror",
        n_jobs=2,
    )
```

The data are the 414 hourly series of the M4 competition (Makridakis, Spiliotis and Assimakopoulos, 2020), with 700 to 960 values each. The next two days are to be forecast. The depth of the trees was chosen by hiding the last two days of the past: MASE was 0.887 for depth 8, 0.840 for 12 and 0.838 for 16. On the real future:

| Method | MASE | sMAPE |
| --- | --- | --- |
| The same hour of the last day | 1.193 | 13.91 |
| The same hour of the last week | 2.867 | 12.70 |
| One model for all 414 series | 0.794 | 9.10 |
| Best value of any entry in 2018 (Zhao and Feng, 2020) | 0.801 | 8.913 |

A table of 254,140 rows and 16 features, and one model with settings close to the default, reach the level of the best entries of the competition. The first two lines also show how much a score decides. By MASE, the last day is far better than the last week. By sMAPE, it is worse.

### 4. Did the law work? seatbelts.py

Since January 31, 1983, drivers in Great Britain have to wear a seat belt. In the twelve months before, 1,625 car drivers per month were killed or badly hurt, and in the twelve months after, 1,278. That is 21.4% less. But the numbers had been wandering for years, petrol had become expensive, and every December is worse than the June before. Harvey and Durbin (1986) took these apart with a state-space model of the logarithm: a level that wanders, twelve effects of the months, a weight for the price of petrol, and a step at the month of the law. In kalman.py this needs a state of 14 numbers:

| Part | Estimate | Meaning |
| --- | --- | --- |
| Price of petrol | −0.277 ± 0.098 | 10% dearer petrol goes with 2.6% fewer casualties |
| The law | −0.238 ± 0.046 | 21.1% fewer, with a 95% range from 13.6% to 28.0% |

statsmodels gives the same numbers. The simple comparison was right this time, but only the model can say how sure one may be.

**The same question as a forecast.** Fit the model to the months before the law and let it run on. It says what would have happened without the law, if nothing else had changed. In the 23 months that follow, 6,728 fewer drivers were killed or badly hurt than expected, and 65% of the months lie below the 90% range.

![After the law, 65% of the months fall below what the old pattern allows. seatbelts.csv from seatbelts.py · the model was fitted to 1969 to January 1983](images/4-after-the-law-65-of-the.png)

*seatbelts.csv from seatbelts.py · the model was fitted to 1969 to January 1983*

What no such model can say is whether something else changed in the same month. That question belongs to causal inference (12.16).

**A lost year.** If the values of 1974 are deleted, the smoother fills them in from both sides, with an average error of 9.4%. A straight line across the gap is off by 19.5%, because it knows no season.

### 5. Demand that is mostly zero: spare\_parts.py

A dealer keeps 2,493 spare parts. Of their monthly demand in the past, 74% is zero. A missing part costs 9, one left over at the end of the month costs 1. The table compares forecasts for the next twelve months by their error and, rounded to whole parts, by what they cost as a stock:

| Forecast | Mean absolute error | Cost per month | Demand served |
| --- | --- | --- | --- |
| Always 0 | 0.414 | 3.730 | 0% |
| The median of the past | 0.465 | 3.316 | 14% |
| Exponential smoothing | 0.609 | 2.707 | 35% |
| Croston’s method | 0.708 | 3.082 | 27% |
| The mean of the past, rounded up |  | 2.438 | 60% |
| The 90% quantile of the past |  | 2.540 | 71% |

The forecast with the smallest error is that nobody will ever need anything. It has the highest cost of all. The last two lines are no forecasts of the demand but answers to the question how many parts to keep, and they are far cheaper. By derivation 8, the right quantile is 9/(9 + 1). That the mean, rounded up, is a little cheaper still has a simple reason: a 90% quantile from 39 months rests on the four busiest of them.

Croston (1972) smooths the size of a demand and the time between two demands apart. Its forecast is too high on average, by 0.122 parts, and a correction by Syntetos and Boylan (2005) lowers this to 0.096. For these parts, plain smoothing was better than either.

### 6. Ranges that keep their promise: intervals.py

The automatic methods of job 1 also give ranges. How often do those of 95% hold the true value?

| Series | Exponential smoothing | Theta | ARIMA | After the repair |
| --- | --- | --- | --- | --- |
| Yearly | 84% | 73% | 79% | 96%, 98%, 97% |
| Quarterly | 86% | 78% | 81% | 93%, 94%, 93% |
| Monthly | 90% | 86% | 91% | 97%, 96%, 97% |
| Other | 94% | 92% | 94% | 96%, 95%, 95% |

They are too narrow, because they assume that the model is right, that its weights are known, and that the future behaves like the past. The error grows with the distance: for the monthly series, the ranges of exponential smoothing hold 94% one month ahead and 84% eighteen months ahead.

![The ranges promise 95%, and the further ahead, the less they hold. intervals.csv from intervals.py · the repair is explained below](images/5-the-ranges-promise-95-and-the.png)

*intervals.csv from intervals.py · the repair is explained below*

**The repair** needs no theory of the model. Hide the end of every series, let the same method forecast it, and divide each error by half the width of its range. If the ranges were right, 95% of these ratios would be below 1. Take the value that 95% of them really stay below, for every step ahead, and stretch the new ranges by it. This idea is called **conformal prediction**. For the monthly series and exponential smoothing, the factor is 1.50 on average. For the yearly series the repair does a little too much: without their last six values, some of them are only eight values long, and on so short a past the errors are larger than on the whole one.

### Common mistakes

- **Shuffling.** Random folds test whether the model can fill gaps, not whether it can forecast.
- **Features from the future.** An average that contains the value itself, a scale taken from the whole series, the measured weather, a number that was revised later.
- **Testing one step and using thirty.** The order of the methods changes with the horizon. Test at the distance at which the forecast is used.
- **No rule of thumb in the comparison.** Without “the same as last week”, nobody can see whether the model is any good.
- **Percent errors near zero.** They explode for small values and reward forecasts that are too low.
- **Forecasting sales when you mean demand.** On a day when the shelf was empty, the sales say nothing about what people wanted.
- **Coming back from the logarithm.** The exponential of a mean is a median. If the forecasts will be added up, they come out too low.
- **Forgetting the calendar.** Months have different lengths, Easter moves, and on two days a year the clock is changed, so that a day has 46 or 50 half hours.

## [L3–L4] Rust

Two crates. timeseries-rs has no dependencies: exponential smoothing, the Theta method, seasonal ARIMA and state-space models, spread over several threads. timeseries-ext runs published crates on the same data. Both read the files that export\_for\_rust.py writes.

| Crate | Version | Role here |
| --- | --- | --- |
| timeseries-rs | this chapter | Smoothing, Theta, ARIMA, Kalman filter and smoother; 11 tests, timings |
| anofox-forecast | 0.23.0 | A large library: automatic smoothing, Theta and ARIMA, and much more |
| augurs | 0.11.1 | Takes one or several seasons out (MSTL); its exponential smoothing has no season of its own |

### The library

lib.rs holds the scores, the threads and the search for the best parameters (Nelder and Mead, 1965). Every thread takes the next series as soon as it is free, because long series take longer than short ones. series.rs and theta.rs are short. The listings show the two files that are worth reading in full, and the heart of a third.

**Exponential smoothing: ets.rs.** Two things make it fast. The rows of derivation 7 cost only a few additions each, and only the sums of their products are kept, so one trial of the weights takes a few microseconds. And the season is a ring: the values stay where they are, and only the position moves. The function automatic also decides whether to work on the logarithm. The two AICc values may be compared once the density of the logarithms has been turned into one of the values, which adds 2 Σ ln y.

```rust
//! Exponential smoothing with a level, a trend and a season that add up. The best first
//! state is a least-squares problem, so only up to four weights have to be searched.

use crate::minimize;

/// Which parts the model has. A damped trend fades out with the horizon.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Shape {
    pub trend: bool,
    pub damped: bool,
    /// The length of the season, or 1 for none.
    pub season: usize,
}

/// The shares of an error that move the level, the trend and the season, and the damping.
#[derive(Clone, Copy, Debug, Default)]
pub struct Weights {
    pub alpha: f64,
    pub beta: f64,
    pub gamma: f64,
    pub phi: f64,
}

#[derive(Clone, Debug, Default)]
pub struct State {
    pub level: f64,
    pub trend: f64,
    /// The values of the last season, the oldest at `turn`; empty without a season.
    pub season: Vec<f64>,
    pub turn: usize,
}

impl State {
    pub fn forecast(&self, w: &Weights) -> f64 {
        self.level + w.phi * self.trend + self.season.get(self.turn).unwrap_or(&0.0)
    }

    /// Moves on by one step after an error (0 to look further ahead).
    pub fn update(&mut self, w: &Weights, error: f64) {
        self.trend *= w.phi;
        self.level += self.trend + w.alpha * error;
        self.trend += w.beta * error;
        if let Some(value) = self.season.get_mut(self.turn) {
            *value += w.gamma * error;
            self.turn = (self.turn + 1) % self.season.len();
        }
    }
}

#[derive(Clone, Debug)]
pub struct Smoothing {
    pub shape: Shape,
    pub weights: Weights,
    /// After the last value.
    pub state: State,
    pub sigma2: f64,
    pub aicc: f64,
}

impl Smoothing {
    pub fn forecast(&self, horizon: usize) -> Vec<f64> {
        let mut state = self.state.clone();
        let step = |_| {
            let value = state.forecast(&self.weights);
            state.update(&self.weights, 0.0);
            value
        };
        (0..horizon).map(step).collect()
    }
}

impl Shape {
    /// The number of free values in the first state: the season may add up to anything, so
    /// its last value is fixed at 0.
    fn free(&self) -> usize {
        self.trend as usize + self.season
    }

    fn state(&self, first: &[f64]) -> State {
        let mut season = first[1 + self.trend as usize..].to_vec();
        if self.season > 1 {
            season.push(0.0);
        }
        let trend = if self.trend { first[1] } else { 0.0 };
        State {
            level: first[0],
            trend,
            season,
            turn: 0,
        }
    }

    /// The first state with the smallest squared errors, and their sum.
    fn best_start(&self, w: &Weights, y: &[f64]) -> (Vec<f64>, f64) {
        let k = self.free();
        let mut state = self.state(&vec![0.0; k]);
        // what a first level, trend and season would add to the next forecast
        let (mut level, mut trend, mut season) = (1.0, w.phi, vec![0.0; self.season]);
        season[0] = 1.0;
        let first = 1 + self.trend as usize;
        let mut row = vec![0.0; k];
        let (mut a, mut b, mut squares) = (vec![0.0; k * k], vec![0.0; k], 0.0);
        for &value in y {
            let error = value - state.forecast(w);
            state.update(w, error);
            row[0] = level;
            if self.trend {
                row[1] = trend;
            }
            row[first..].copy_from_slice(&season[..k - first]);
            for (i, &r) in row.iter().enumerate() {
                b[i] += r * error;
                for (a, &s) in a[i * k..=i * k + i].iter_mut().zip(&row) {
                    *a += r * s;
                }
            }
            squares += error * error;
            let mut fades = w.alpha * level + w.beta * trend;
            if self.season > 1 {
                fades += w.gamma * season[self.season - 1];
                season.rotate_right(1);
                season[0] -= fades;
            }
            trend = w.phi * (level + trend - fades);
            level -= fades;
        }
        let x = solve(a, b.clone());
        let explained: f64 = x.iter().zip(&b).map(|(x, b)| x * b).sum();
        (x, squares - explained)
    }

    pub fn fit(self, y: &[f64]) -> Smoothing {
        let used = [true, self.trend, self.season > 1, self.damped];
        let share = |x: f64| (0.5 + x.atan() / std::f64::consts::PI).clamp(1e-4, 0.9999);
        let weights = |x: &[f64]| {
            let mut x = x.iter().map(|&x| share(x));
            let mut next = |used: bool| if used { x.next().unwrap_or(0.0) } else { 0.0 };
            let (alpha, beta, gamma) = (next(used[0]), next(used[1]), next(used[2]));
            let phi = if used[3] {
                0.8 + 0.18 * next(true)
            } else {
                1.0
            };
            Weights {
                alpha,
                beta: alpha * beta,
                gamma: (1.0 - alpha) * gamma,
                phi,
            }
        };
        let n = y.len() as f64;
        let loss = |x: &[f64]| (self.best_start(&weights(x), y).1.max(1e-300) / n).ln();
        let count = used.iter().filter(|&&u| u).count();
        let runs = [-3.0, 0.0].map(|first| minimize(loss, &vec![first; count], 1.0));
        let best = if runs[0].1 <= runs[1].1 {
            &runs[0]
        } else {
            &runs[1]
        };
        let weights = weights(&best.0);
        let mut state = self.state(&self.best_start(&weights, y).0);
        let mut squares = 0.0;
        for value in y {
            let error = value - state.forecast(&weights);
            state.update(&weights, error);
            squares += error * error;
        }
        let k = (count + self.free() + 1) as f64;
        let fit = n * ((std::f64::consts::TAU * squares / n).ln() + 1.0);
        Smoothing {
            shape: self,
            weights,
            state,
            sigma2: squares / (n - k + 1.0).max(1.0),
            aicc: fit + 2.0 * k * n / (n - k - 1.0).max(0.1),
        }
    }
}

/// The shape with the smallest AICc, with and without a season.
pub fn choose(y: &[f64], season: usize) -> Smoothing {
    let seasons = if season > 1 { vec![1, season] } else { vec![1] };
    let fits = seasons.into_iter().flat_map(|season| {
        [(false, false), (true, false), (true, true)].map(|(trend, damped)| {
            Shape {
                trend,
                damped,
                season,
            }
            .fit(y)
        })
    });
    fits.min_by(|a, b| a.aicc.total_cmp(&b.aicc))
        .expect("there are three shapes at least")
}

/// A model for the series itself, or for its logarithm, where effects multiply.
#[derive(Clone, Debug)]
pub struct Automatic {
    pub model: Smoothing,
    pub log: bool,
}

/// The better of the two by AICc. The density of the logarithms has to be divided by the
/// values before it can be compared.
pub fn automatic(y: &[f64], season: usize) -> Automatic {
    let plain = choose(y, season);
    if y.iter().all(|&v| v > 0.0) {
        let logs: Vec<f64> = y.iter().map(|v| v.ln()).collect();
        let model = choose(&logs, season);
        if model.aicc + 2.0 * logs.iter().sum::<f64>() < plain.aicc {
            return Automatic { model, log: true };
        }
    }
    Automatic {
        model: plain,
        log: false,
    }
}

impl Automatic {
    /// The median of the next values.
    pub fn forecast(&self, horizon: usize) -> Vec<f64> {
        let mut out = self.model.forecast(horizon);
        if self.log {
            out.iter_mut().for_each(|v| *v = v.exp());
        }
        out
    }

    /// Takes in one more value without fitting again.
    pub fn update(&mut self, value: f64) {
        let Smoothing { weights, state, .. } = &mut self.model;
        let value = if self.log { value.ln() } else { value };
        state.update(weights, value - state.forecast(weights));
    }
}

/// Solves a x = b for a positive definite matrix, of which the lower half is given, by
/// Cholesky's method. A direction without any information gets the answer 0.
fn solve(mut a: Vec<f64>, mut b: Vec<f64>) -> Vec<f64> {
    let k = b.len();
    for i in 0..k {
        for j in 0..=i {
            let sum: f64 = (0..j).map(|l| a[i * k + l] * a[j * k + l]).sum();
            let rest = a[i * k + j] - sum;
            a[i * k + j] = if i > j {
                rest / a[j * k + j]
            } else if rest > 1e-12 * a[i * k + i] {
                rest.sqrt()
            } else {
                f64::INFINITY
            };
        }
        let known: f64 = (0..i).map(|l| a[i * k + l] * b[l]).sum();
        b[i] = (b[i] - known) / a[i * k + i];
    }
    for i in (0..k).rev() {
        let known: f64 = (i + 1..k).map(|l| a[l * k + i] * b[l]).sum();
        b[i] = (b[i] - known) / a[i * k + i];
    }
    b
}
```

**The errors of an ARIMA model: from arima.rs.** The filter of arima.py multiplies matrices of 14 rows at every step. None of that is needed. A value is seen without noise, so after it the first row and column of the covariance are 0. The autoregressive weights only touch the first place, so they no longer change the covariance, and the step to the next time is a shift by one place. After a while, the uncertainty about the start is used up. Then the errors are the shocks themselves, and the covariance is not needed any more.

```rust
/// The one-step errors of an ARMA process and their variances in units of the shock's. The
/// state holds what is known about the next r values. A value is seen without noise, so
/// afterwards nothing about it is uncertain, and the covariance only moves up by one.
pub fn errors(y: &[f64], ar: &[f64], ma: &[f64]) -> (Vec<f64>, Vec<f64>) {
    let r = (ar.len() - 1).max(ma.len());
    let phi: Vec<f64> = (1..=r).map(|i| ar.get(i).map_or(0.0, |w| -w)).collect();
    let load: Vec<f64> = (0..r).map(|i| ma.get(i).copied().unwrap_or(0.0)).collect();
    let (mut state, mut cov) = (vec![0.0; r], in_the_long_run(&phi, &load));
    let (mut gaps, mut variances) = (Vec::with_capacity(y.len()), Vec::with_capacity(y.len()));
    let (mut settled, mut first) = (false, vec![0.0; r]);
    for &value in y {
        let (gap, variance) = (value - state[0], cov[0]);
        gaps.push(gap);
        variances.push(variance);
        // once the start is forgotten, the errors are the shocks themselves
        settled = settled
            || (0..r).all(|i| (0..=i).all(|j| (cov[i * r + j] - load[i] * load[j]).abs() < 1e-10));
        first.copy_from_slice(if settled { &load } else { &cov[..r] });
        for i in 0..r {
            let (above, gain) = if i + 1 < r {
                (state[i + 1], first[i + 1] / variance)
            } else {
                (0.0, 0.0)
            };
            state[i] = above + gain * gap + phi[i] * value;
        }
        if !settled {
            for i in 0..r {
                for j in 0..r {
                    let moved = if i + 1 < r && j + 1 < r {
                        cov[(i + 1) * r + j + 1] - first[i + 1] * first[j + 1] / variance
                    } else {
                        0.0
                    };
                    cov[i * r + j] = moved + load[i] * load[j];
                }
            }
        }
    }
    (gaps, variances)
}
```

**The Kalman filter: kalman.rs.** One function walks through the series. The filter, the likelihood and the last state are three ways to listen to it. The smoother differs from the one in kalman.py: it solves no equations, only adds up what the later errors say, going backwards (Durbin and Koopman, 2012). Both give the same numbers.

```rust
//! Linear state-space models with one value per time: the Kalman filter, its likelihood, and
//! a smoother that never inverts a matrix. A missing value (NaN) is a step without an update.

/// value = see · state + noise; next state = step · state + shock.
#[derive(Clone, Debug)]
pub struct Model {
    /// One row for all times, or one row per time.
    pub see: Vec<Vec<f64>>,
    /// Square matrices, stored row by row.
    pub step: Vec<f64>,
    pub shock: Vec<f64>,
    pub noise: f64,
    /// Mean and covariance of the first state.
    pub mean: Vec<f64>,
    pub cov: Vec<f64>,
}

/// The state before each value with its covariance, the error of the forecast (NaN where
/// the value is missing), and the error's variance.
#[derive(Clone, Debug, Default)]
pub struct Filtered {
    pub mean: Vec<f64>,
    pub cov: Vec<f64>,
    pub gap: Vec<f64>,
    pub variance: Vec<f64>,
}

impl Model {
    /// A level that wanders with the variance `shock` under noise.
    pub fn level(noise: f64, shock: f64) -> Self {
        let one = || vec![1.0];
        Self {
            see: vec![one()],
            step: one(),
            shock: vec![shock],
            noise,
            mean: vec![0.0],
            cov: vec![1e9],
        }
    }

    fn see(&self, t: usize) -> &[f64] {
        &self.see[if self.see.len() == 1 { 0 } else { t }]
    }

    /// Calls `each` at every time with the state before the value, its covariance, the error
    /// and the variance of the error. Returns the state after the last step.
    fn walk(
        &self,
        y: &[f64],
        mut each: impl FnMut(&[f64], &[f64], f64, f64),
    ) -> (Vec<f64>, Vec<f64>) {
        let k = self.mean.len();
        let (mut a, mut p) = (self.mean.clone(), self.cov.clone());
        let (mut seen, mut half) = (vec![0.0; k], vec![0.0; k * k]);
        for (t, value) in y.iter().enumerate() {
            let see = self.see(t);
            multiply(&p, see, &mut seen);
            let gap = value - inner(see, &a);
            let variance = inner(see, &seen) + self.noise;
            each(&a, &p, gap, variance);
            if !gap.is_nan() {
                for i in 0..k {
                    a[i] += seen[i] * gap / variance;
                    for j in 0..k {
                        p[i * k + j] -= seen[i] * seen[j] / variance;
                    }
                }
            }
            // step · p · stepᵀ + shock, one row of p · stepᵀ at a time
            for (row, out) in p.chunks_exact(k).zip(half.chunks_exact_mut(k)) {
                multiply(&self.step, row, out);
            }
            p.copy_from_slice(&self.shock);
            for (to, row) in p.chunks_exact_mut(k).zip(self.step.chunks_exact(k)) {
                for (w, from) in row
                    .iter()
                    .zip(half.chunks_exact(k))
                    .filter(|(w, _)| **w != 0.0)
                {
                    to.iter_mut().zip(from).for_each(|(t, f)| *t += w * f);
                }
            }
            multiply(&self.step, &a, &mut seen);
            a.copy_from_slice(&seen);
        }
        (a, p)
    }

    pub fn filter(&self, y: &[f64]) -> Filtered {
        let mut f = Filtered::default();
        self.walk(y, |mean, cov, gap, variance| {
            f.mean.extend(mean);
            f.cov.extend(cov);
            f.gap.push(gap);
            f.variance.push(variance);
        });
        f
    }

    /// The state for the time after the last value, and its covariance.
    pub fn last(&self, y: &[f64]) -> (Vec<f64>, Vec<f64>) {
        self.walk(y, |_, _, _, _| ())
    }

    /// The sum over the one-step forecasts, without the first `skip` values.
    pub fn log_likelihood(&self, y: &[f64], skip: usize) -> f64 {
        let (mut total, mut t) = (0.0, 0);
        self.walk(y, |_, _, gap, variance| {
            if t >= skip && !gap.is_nan() {
                total -= 0.5 * ((std::f64::consts::TAU * variance).ln() + gap * gap / variance);
            }
            t += 1;
        });
        total
    }

    /// Mean and variance of see · state at every time, given all values. Two sums run
    /// backwards: r collects the errors still to come, m how much they tell (Durbin and
    /// Koopman, 2012).
    pub fn smooth(&self, f: &Filtered) -> Vec<(f64, f64)> {
        let (k, n) = (self.mean.len(), f.gap.len());
        let back: Vec<f64> = (0..k * k).map(|i| self.step[i % k * k + i / k]).collect();
        let (mut r, mut m) = (vec![0.0; k], vec![0.0; k * k]);
        let mut out = vec![(0.0, 0.0); n];
        for t in (0..n).rev() {
            // one step back: r = stepᵀ r, m = stepᵀ m step
            r = times(&back, &r, k);
            m = times(&times(&back, &m, k), &self.step, k);
            let (see, cov) = (self.see(t), &f.cov[t * k * k..][..k * k]);
            let seen = times(cov, see, k);
            if !f.gap[t].is_nan() {
                let v = f.variance[t];
                let w = times(&m, &seen, k);
                let (gap, twice) = ((f.gap[t] - inner(&seen, &r)) / v, inner(&seen, &w));
                for i in 0..k {
                    r[i] += see[i] * gap;
                    for j in 0..k {
                        m[i * k + j] += see[i] * see[j] * (1.0 + twice / v) / v
                            - (see[i] * w[j] + w[i] * see[j]) / v;
                    }
                }
            }
            let mean = inner(see, &f.mean[t * k..][..k]) + inner(&seen, &r);
            let variance = inner(see, &seen) - inner(&seen, &times(&m, &seen, k));
            out[t] = (mean, variance);
        }
        out
    }
}

fn inner(a: &[f64], b: &[f64]) -> f64 {
    a.iter().zip(b).map(|(a, b)| a * b).sum()
}

fn multiply(a: &[f64], x: &[f64], out: &mut [f64]) {
    for (o, row) in out.iter_mut().zip(a.chunks_exact(x.len())) {
        *o = inner(row, x);
    }
}

/// a · b for a square matrix a of k rows and a vector or square matrix b.
fn times(a: &[f64], b: &[f64], k: usize) -> Vec<f64> {
    let cols = b.len() / k;
    let mut out = vec![0.0; b.len()];
    for (row, a) in out.chunks_exact_mut(cols).zip(a.chunks_exact(k)) {
        for (w, b) in a
            .iter()
            .zip(b.chunks_exact(cols))
            .filter(|(w, _)| **w != 0.0)
        {
            row.iter_mut().zip(b).for_each(|(o, b)| *o += w * b);
        }
    }
    out
}
```

### Tests

Eleven tests of the public interface: the exponential smoothing and the gains of the worked example; the Nile with the published variances, and with forty years missing; the likelihood of a short autoregression and of a short moving average, both of which can be written down by hand; the airline model with the numbers of statsmodels; the smoothing of the airline data with those of Python; the season of the Theta method; Levinson’s weights, put back into the equations; and threads that keep the order of the results.

```text
running 11 tests
test levinson_solves_the_equations ... ok
test missing_years_are_filled_in ... ok
test smoothing_by_one_half ... ok
test smoothing_the_airline_data_matches_python ... ok
test the_airline_model_matches_statsmodels ... ok
test the_gain_settles_at_one_half ... ok
test the_likelihood_of_a_short_autoregression ... ok
test the_likelihood_of_two_values_of_a_moving_average ... ok
test the_nile_as_in_the_textbook ... ok
test the_season_of_the_theta_method ... ok
test threads_keep_the_order ... ok

test result: ok. 11 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.03s
```

### What the Rust runs show

**One series.** The numbers are those of the Python scripts and of statsmodels, down to the last printed digit. The times are ranges over four runs:

| Task | timeseries-rs | Python of this chapter | statsmodels |
| --- | --- | --- | --- |
| The filter over 100,000 values | 0.0027–0.0031 s | 1.04–1.13 s | 0.21–0.25 s |
| Fit of the level to the Nile | 0.00048 s | 0.094–0.106 s | 0.0066–0.0092 s |
| Fit of the airline model | 0.0059–0.0063 s | 0.053–0.055 s | 0.065–0.071 s |

The filter takes in more than 30 million values per second. The model of the car drivers, with its 14 states, is fitted in 0.14–0.15 s.

**1,428 series.** These are all monthly series of the M3 competition, 18 months ahead:

| Method | One thread | Two threads | MASE | sMAPE |
| --- | --- | --- | --- | --- |
| Smoothing, 12 models for each series | 28.1–29.1 s | 13.9–15.4 s | 0.867 | 14.09 |
| Theta | 0.072–0.076 s | 0.035–0.038 s | 0.864 | 13.86 |
| Airline model on the logarithm | 5.7–6.4 s | 2.8–3.3 s | 0.905 | 15.01 |
| Average of the three |  |  | 0.837 | 13.64 |

theta.rs has 76 lines, and with a sMAPE of 13.86 it lands where the winner of the competition did in the year 2000. The airline model is forced on every series here, with a season or without, and is the weakest of the three. The average is again better than each of them, and close to the average of the three programs of statsforecast (0.829 and 13.85).

**A mistake that only a test could find.** The first version of the function errors wrote into the covariance while it was still reading from it. Nothing crashed. The weights of the airline model came out nearly right, a little off in the third digit, with a slightly larger likelihood that looked like a better fit. The comparison with statsmodels gave it away. A likelihood that is wrong looks just like one that is right, so compare it once with a program or a formula that you trust.

## [L4] Theory and proofs

Seven results about what can be known from one series, and what cannot. Each one comes with an experiment; the scripts are in the [code bundle](code/).

### 1. Every stationary series is a sum of surprises

Wold proved in 1938 that ARMA models are no arbitrary choice. Take any stationary series with mean 0, and leave out the part that could be forecast perfectly from the distant past. What is left can be written as

```math
y_t = e_t + \psi_1 e_{t-1} + \psi_2 e_{t-2} + \dots, \qquad \sum_j \psi_j^2 \lt \infty
```

where e\_t is the error of the best linear forecast of y\_t from all values before it.

**Why.** By construction, e\_t is uncorrelated with every earlier value, and so with every earlier error, because those are made of earlier values. The errors are perpendicular to each other, like the axes of a coordinate system. The weights ψ\_j are the coordinates of y\_t, and their squares add up to a finite variance.

An ARMA model approximates infinitely many weights by a few. A long autoregression can do it as well. For a moving average with θ = 0.8, whose shocks have the variance 1, the best forecast from the last 1, 2, 4, 8 and 16 values has the error variances 1.250, 1.128, 1.043, 1.007 and 1.000 (blind\_spot.py).

**The small print** is the word linear. The errors are uncorrelated, not independent, and the difference can be everything. The rule x\_{t+1} = 4x\_t(1 − x\_t) contains no chance at all, and yet its autocorrelations are those of noise (0.015, 0.003, −0.025), and the Ljung–Box test finds nothing (p = 0.10). The share of the variance that a forecast explains:

| Steps ahead | 1 | 2 | 4 | 6 | 8 | 12 |
| --- | --- | --- | --- | --- | --- | --- |
| Straight line | 0% | 0% | 0% | 0% | 0% | 0% |
| Boosting | 100% | 100% | 99% | 91% | 27% | Below 0 |

So “no autocorrelation” does not mean “nothing to forecast”. It means that a linear model will not find it.

### 2. Two random walks always seem to be related

Take two random walks that have nothing to do with each other, and regress one on the other. The usual test asks whether the slope could be 0. It should raise a false alarm in 5% of the cases (spurious.py, 20,000 pairs):

| Length | 25 | 50 | 100 | 200 | 500 | 1,000 |
| --- | --- | --- | --- | --- | --- | --- |
| Random walks | 53% | 66% | 76% | 83% | 89% | 92% |
| Their differences | 5% | 5% | 5% | 5% | 5% | 5% |

Yule described this in 1926, Granger and Newbold showed in 1974 how common it was in economics, and Phillips proved in 1986 why more data make it worse.

**Why.** Seen from far enough away, a random walk of 1,000 steps looks like one of 100. Its shape does not depend on the length. So the R² of the regression does not go to 0 but keeps the same distribution at every length: here its median is 0.17, and in 16% of the pairs it is above one half. The t-value is √(n − 2) · √(R²/(1 − R²)). The second factor stays, the first one grows, and in the end every pair is “significant”.

Series that do return, but slowly, are only half safe. With φ = 0.9 for both, R² goes to 0, but false alarms stay at 50% for 100 values and at 53% for 1,000. Neighbouring values repeat each other, so the correlation varies as if there were only n(1 − φ²)/(1 + φ²) of them, about a tenth.

The remedy is to compare differences, or to model the errors as a series. An exception is worth knowing: two series can wander together, like a price in two cities. Then their difference returns to a mean, and this can be tested. It is called **cointegration** (Engle and Granger, 1987).

### 3. A test can hardly tell whether a series returns

Does a series wander (φ = 1) or return slowly (φ = 0.95)? Dickey and Fuller (1979) regress y\_t on y\_{t−1} and look at the t-value of φ − 1. For a random walk, it does not follow the usual distribution. The 5% point is −2.87 instead of −1.64. With the right limit, the test is honest, and weak. This is how often it notices that a series returns (unit\_root.py):

| True φ | n = 50 | n = 100 | n = 250 | n = 1,000 |
| --- | --- | --- | --- | --- |
| 0.99 | 5% | 6% | 7% | 33% |
| 0.95 | 7% | 12% | 47% | 100% |
| 0.9 | [12%](../../part-00-orientation/09-your-workstation.md) | 33% | 97% | 100% |
| 0.8 | [33%](../../part-00-orientation/08-roles-and-careers.md) | 88% | 100% | 100% |

**Why.** Within n steps, a gap to the mean shrinks to the share φⁿ. For φ = 1 − c/n this is about e to the power −c, whatever n is. So only the product n(1 − φ) counts, and with 100 values, 0.95 has a product of 5: too little to see. A test that finds nothing has not shown that the series wanders.

For the forecast it matters less than one fears. Root mean squared errors after 100 known values:

| True φ, steps ahead | Taken for a random walk | φ estimated | φ known |
| --- | --- | --- | --- |
| 0.99, 1 step | 1.00 | 1.02 | 1.00 |
| 0.99, 30 steps | 5.11 | 5.66 | 4.76 |
| 0.9, 1 step | 1.04 | 1.02 | 1.01 |
| 0.9, 30 steps | 3.19 | 2.50 | 2.29 |

One step ahead, the choice is worth about 2% here. Thirty steps ahead it matters. And close to 1, the wrong model without anything to estimate beats the right one with an estimated φ.

### 4. How far one can see

By derivation 2, the error h steps ahead has the variance σ²(1 + ψ₁² + … + ψ\_{h−1}²). Its standard deviation, for shocks of variance 1 (horizon.py):

| Steps ahead | 1 | 2 | 5 | 10 | 20 | 50 |
| --- | --- | --- | --- | --- | --- | --- |
| Returns fast, φ = 0.5 | 1 | 1.12 | 1.15 | 1.15 | 1.15 | 1.15 |
| Returns slowly, φ = 0.9 | 1 | 1.35 | 1.85 | 2.15 | 2.28 | 2.29 |
| Random walk | 1 | 1.41 | 2.24 | 3.16 | 4.47 | 7.07 |
| Level and trend wander | 1 | 2.24 | 7.42 | 19.6 | 53.6 | 207 |

Three kinds of future:

- **A series that returns** has a horizon. The share of its variance that can be forecast is φ to the power 2h. For φ = 0.9 it falls below 1% after 22 steps, for 0.5 after 4. Beyond that, the forecast is the mean, and no better model exists.
- **A series that wanders** has none. The error grows like √h, and with a trend that wanders as well like h√h. One difference too many therefore costs a lot: the range explodes.
- **A chaotic series** can be computed exactly and still not be seen far ahead. In the rule of result 1, every step doubles a small error. Two starts that differ by 10⁻¹⁰ are 0.1 apart after 31 steps on average, and a start measured ten times better gains only 3.3 steps. The weather is of this kind.

### 5. What estimating costs

The formula for the range assumes that φ is known. For φ = 0.9, estimated from n values (40,000 series each):

| n | Mean estimate of φ | 95% range holds, 1 step ahead | 10 steps ahead |
| --- | --- | --- | --- |
| 15 | 0.623 | 88.6% | 64.7% |
| 25 | 0.733 | 91.4% | 74.3% |
| 50 | 0.817 | 93.5% | 83.9% |
| 100 | 0.860 | 94.4% | 89.6% |
| 400 | 0.891 | 94.9% | 93.8% |

Two things happen. Every estimated number adds about σ²/n to the squared error one step ahead, as in any regression: here 1 + 2/n, for the level and φ. And φ itself comes out too small, by about (1 + 3φ)/n (Marriott and Pope, 1954). The sample mean lies in the middle of the sample by construction, so a short piece of a slow series looks as if it returned faster than it does. The forecast then goes back too early, with a range that stops growing too soon.

This explains a part of the ranges in practice 6. The yearly series, with 14 to 41 values, held the fewest.

### 6. Why averages win

Two forecasts have errors with the variances 1 and v and the correlation r. The error of their average has the variance (1 + v + 2r√v)/4. It beats the better of the two as long as v + 2r√v < 3. For r = 0.5 the second forecast may have up to 1.7 times the variance of the first and still help. For r = 0.9 only up to 1.11 times.

Weights could do even better, if they were known (Bates and Granger, 1969). They have to be learned from past errors, and this has its price. Take four forecasts with the standard deviations 1, 1.05, 1.1 and 1.2, all correlated by 0.7 (combine.py). The best one alone has the variance 1, the average 0.917, and the best weights 0.869. Learned from n past errors:

| n | 10 | 20 | 50 | 200 | 1,000 |
| --- | --- | --- | --- | --- | --- |
| Learned weights | 1.303 | 1.032 | 0.925 | 0.882 | 0.871 |
| The best one on the past | 1.114 | 1.090 | 1.056 | 1.021 | 1.002 |

With up to about 50 errors per series, the plain average wins, and few series have more. This is known as the forecast combination puzzle (Claeskens et al., 2016).

One fact needs no assumption at all. The absolute error is convex, so the error of an average is never larger than the average of the errors. The average of several forecasts can therefore never be the worst of them. On the M3 series, it beat at least two of the three methods in 62% of the cases, and nobody has to know in advance which two.

### 7. Ranges without a model

Gibbs and Candès (2021) found a rule that keeps its promise for every series, even one made by an enemy. At time t, give a range that is meant to miss with probability a\_t, taken from the past errors: the whole line if a\_t is below 0, nothing if it is above 1. Then look at the value, let m\_t be 1 for a miss and 0 for a hit, and correct:

```math
a_{t+1} = a_t + s\,(\alpha - m_t)
```

After T steps, the share of misses differs from the promised α by at most (max(a₁, 1 − a₁) + s)/(sT).

**Proof.** If a\_t is below 0, the range is the whole line, there is no miss, and a\_t goes up. If a\_t is above 1, there is always a miss, and it goes down. So a\_t never leaves the interval from −s to 1 + s. Add up the corrections: a\_{T+1} − a₁ = s · Σ(α − m\_t). The left side is at most max(a₁, 1 − a₁) + s in size. Divide by sT. ∎

The example is the electricity demand of practice 2, with boosting, and ranges of 90% for 2014 (adaptive.py). The fixed range, ±361 megawatts, comes from the errors of the second half of 2013. The other one is corrected once a day:

| Share of values inside | January | February | Whole year | Days with fewer than half inside |
| --- | --- | --- | --- | --- |
| Fixed range | 50% | 68% | 84.7% | 10% |
| Corrected, s = 0.02 | 76% | 93% | 89.4% | 4% |
| Corrected, s = 0.1 | 87% | 91% | 89.9% | 3% |

The errors of winter and spring said nothing about the hot summer. The corrected range notices within days, and by February it keeps its promise again. What the theorem promises is an average over time, not every single day: it can be too late for the first hot day and too wide afterwards.

![In the hot January, the fixed range holds half of the values instead of 90%. adaptive.csv from adaptive.py · boosting, known at midnight, s = 0.02](images/6-in-the-hot-january-the-fixed.png)

*adaptive.csv from adaptive.py · boosting, known at midnight, s = 0.02*

## [L4] At scale and in production

Four questions decide what a forecasting system costs: how long one series takes, how often the weights must be fitted again, what one model for all series needs, and what happens when the forecasts have to add up.

### The cost of one series: timings\_statsforecast.py and timeseries-ext

200 monthly series of the M3 competition, 100 months long on average, one core, ranges over four runs:

| Method | Program | Milliseconds per series | MASE |
| --- | --- | --- | --- |
| Theta | timeseries-rs | 0.050–0.054 | 0.866 |
| Theta, the best of several forms | anofox-forecast | 0.85–0.89 | 0.845 |
| Theta, the best of several forms | statsforecast | 11.6–12.0 | 0.859 |
| Season taken out, then smoothing | augurs | 2.4–2.7 | 0.840 |
| Smoothing, 12 models | timeseries-rs | 20.1–20.8 | 0.834 |
| Smoothing, automatic | anofox-forecast | 62.9–64.9 | 0.841 |
| Smoothing, automatic | statsforecast | 74.3–78.9 | 0.849 |
| Airline model | timeseries-rs | 4.0–4.3 | 0.876 |
| ARIMA, automatic with a quick search | anofox-forecast | 264–291 | 0.830 |
| ARIMA, automatic | statsforecast | 682–783 | 0.816 |

The times differ by a factor of more than 10,000, the errors by 7%. The programs do not do the same work. The automatic ones try more forms and return ranges as well, and on only 200 series a difference of 0.02 in MASE can be luck.

For a million series, one core needs less than a minute with the plain Theta method, almost six hours with the twelve smoothing models, and eight to nine days with automatic ARIMA. The series do not depend on each other, so a second core halves the time.

### New values or new weights?

How often must a model be fitted again? The Rust program follows every fifth monthly series through its last 18 months. Every month it takes in the new value and forecasts the next one:

| Weights and form are chosen again | MASE, one month ahead | Time, two threads |
| --- | --- | --- |
| Never | 0.521 | 2.8–3.2 s |
| Every 6 months | 0.500 | 8.9–10.6 s |
| Every month | 0.494 | 56–61 s |

Forecasting all 18 months at the start, without any new values, gives 0.854. So the new values are worth 0.333, and new weights every month another 0.027, for twenty times the work. Taking in a value is a handful of additions, so it can be done at once. Fitting can wait for the weekend.

What has to be kept is small. The state of a smoothing with a yearly season is a level, a trend, twelve months and a position. In 120 bytes per series, twenty million series fit into 2.4 GB.

### One model for all series: timings.py

Here the cost depends on the number of rows, not of series. The boosting model of practice 3, with trees of depth 12, on two cores:

| Rows | 15,883 | 63,535 | 254,140 |
| --- | --- | --- | --- |
| Training | 4.1–4.8 s | 9.9–13.1 s | 24.0–27.0 s |

The forecasts for all 414 series take about a second. With millions of series, nobody trains on every row. Neighbouring hours say nearly the same, so take a sample: all series, but only some moments of each, and more of the rare days that matter.

### Forecasts that add up: hierarchy.py

Australia counts overnight trips to 76 regions for four purposes, which makes 304 series. With all sums by region, state and purpose, up to the whole country, there are 425. If each of them is forecast on its own, the numbers do not fit together: the sum of the 304 forecasts misses the forecast for the country by 3.5% on average.

**Reconciliation** moves all forecasts as little as possible until they add up. Let S be the matrix of zeros and ones that builds the 425 series from the 304 at the bottom, and W the covariance matrix of the forecast errors one step ahead. Then the corrected forecasts are (Wickramasuriya, Athanasopoulos and Hyndman, 2019)

```math
\tilde y = S\,(S^\top W^{-1} S)^{-1} S^\top W^{-1}\,\hat y
```

This is a weighted least-squares fit (12.1). A series that is hard to forecast is moved a lot, a safe one hardly. W has more entries than 80 quarters can determine, so its correlations are pulled towards 0 (Schäfer and Strimmer, 2005). A simpler way uses only the variances, and the simplest forecasts only the bottom and adds it up.

![Forecasts that add up are better at the bottom and worse at the top. hierarchy.csv from hierarchy.py · root mean squared error, 1 to 4 quarters ahead, averaged over the series of a level](images/7-forecasts-that-add-up-are-better.png)

*hierarchy.csv from hierarchy.py · root mean squared error, 1 to 4 quarters ahead, averaged over the series of a level*

The small series gain. Regions become 6.0% better, and regions by purpose 4.2%, because they learn from the calmer sums. The whole country becomes worse, by 18.2% with the best way and by 59.1% with the simplest. In these years travel was growing, from 81.2 to 107.7 million trips a year. The model of the total follows with some delay, and its forecasts are 4.0% too low on average. In most of the 304 small series the growth is hidden by noise, and added up, their forecasts are 7.3% too low. So the parts pull the whole down.

So adding up has a price, and it falls on the level that the board looks at. Measure it before you choose. A total that matters more than the rest can be kept fixed, and the parts are fitted to it.

For many series, W cannot be written down: a million series would need a matrix of 8 terabytes. Then only the variances are used, and the equations are solved with sparse matrices, or separately for every branch of the tree.

## [L5] Architecture and trade-offs

A forecast is the input of a decision that somebody makes again and again, at a fixed hour. The model is the smaller part of that system. The larger part is knowing what was known when.

### Three questions before any model

1. **Which decision does it serve?** Who orders, plans or switches something, how often, and how long before it takes effect? This fixes the horizon, the step (hour, day, week) and the level of detail. A forecast per shop and day is useless for a lorry that is loaded once a week for a whole region.
2. **What is known at that moment?** Monday’s sales may arrive on Wednesday, and numbers are corrected later. The gap belongs into every test.
3. **What does an error cost, in each direction?** If they differ, forecast a quantile (derivation 8). If the answer is “the same”, forecast the median. If the forecasts will be added up, forecast the mean.

### Which approach?

| Situation | Choose | Why |
| --- | --- | --- |
| Up to some hundred series, each with a history of several seasons | Exponential smoothing, Theta and ARIMA, averaged | A day of work, and hard to beat (practice 1) |
| Thousands of related series: products, shops, sensors | One model for all of them, boosting on lags and the calendar | It learns from all, and takes prices, holidays and the weather as well (practice 3) |
| A few large series, driven by things that are known in advance | A regression with these causes, tested on extreme days | The rare days matter most (practice 2) |
| Something changed, and the question is by how much; or values are missing | A state-space model | It splits the series into parts and says how sure it is (practice 4) |
| Mostly zeros | Quantiles or a distribution of counts, judged by their cost | An average error rewards an empty shelf (practice 5) |
| Many series and no history, or no time to train | A pre-trained model, in the same tests as the others | It needs no training, only a pass through the network (Frontier) |
| Exchange rates, stock prices | The last value, with an honest range | Whoever could forecast them would have moved them already |

### Which library?

| Need | Python | Rust |
| --- | --- | --- |
| Automatic classical methods for many series | statsforecast, for now with Python 3.14 | timeseries-rs of this chapter, or anofox-forecast |
| One model, looked at closely | statsmodels | arima.rs, kalman.rs |
| One model for many series | xgboost or LightGBM with a table of your own; mlforecast builds the lags | A table for the boosting library of 12.9 |
| Seasons within seasons (day, week, year) | MSTL in statsforecast | MSTL in augurs |
| Forecasts that add up | hierarchicalforecast, or hierarchy.py | anofox-forecast |
| A state-space model of your own | statsmodels, or kalman.py; PyMC when the variances themselves need a range | kalman.rs |

### Decisions around the model

- **One model per series, or one for all?** Models per series are easy to explain, and a mistake stays where it is. One model for all knows more, and serves a new product on its first day. But it needs all series on a common scale, and one bad feature hurts everybody at once.
- **Step by step, or straight to the target?** A model for one step can be fed with its own forecasts to go further. Its errors then feed on each other. lags.py learns each distance directly, with the horizon as a feature. That needs more training rows, and every one of them only holds what was known at that distance.
- **How often to fit again?** New values matter every day, new weights hardly (At scale). Separate the two: update the state with every value, and fit in a quiet hour.
- **Keep every forecast ever made,** with the time when it was made, the version of the model and the data it saw. Without this archive nobody can say later how good the system is. Values that get corrected are kept in all their versions.
- **People will overrule the forecast.** They often know something, such as a festival or a building site. Record their number next to the model’s, and compare the two after three months. In a study of 60,000 forecasts, large corrections helped on average, and small ones did harm (Fildes et al., 2009).
- **Demand is not sales.** Record when the shelf was empty. Otherwise the model learns that nobody wants what was sold out, orders less, and is proved right.

### Running it

- **The rule of thumb runs along.** “The same as last week” is computed every day next to the model. If the model loses for two weeks in a row, somebody is told, and the rule takes over.
- **A backtest is the production code with an earlier date.** If the test has a program of its own, it will sooner or later know something that the real one does not.
- **Watch three numbers per group of series:** the error against the rule of thumb, the share of values inside the range, and the mean error with its sign. The last one shows a drift long before the first.
- **Have an answer when data are late.** The forecast of yesterday already covers tomorrow. Serve it, and show its age.
- **The calendar has an owner.** Holidays, school holidays, sales, changes of the clock: a wrong line in this table does more harm than a wrong model.
- **Start a new series with the pattern of its relatives,** scaled to its first values, until it has seen a season of its own.

## [L6] Frontier

Three things are new: models that were trained on other people’s series before they see yours, words as an input, and weather forecasts learned from data. Most results below are from 2026, and many are preprints; treat their numbers as claims of their authors. This chapter has no run of the large models: their weights were out of reach for the machine that ran its programs.

### Models that have seen many series

A language model continues a text it has never seen. In the same way, a network that was trained on millions of series can continue a new one without being fitted to it. It reads the past values and returns quantiles for the future in one pass. Chronos (Ansari et al., 2024) made the idea popular by turning values into words. Its third version came out on December 4, 2026: 25 million to 1.5 billion parameters, several series at once, and other series as causes. Google’s TimesFM-3 of August 31, 2026 has 330 million parameters and was trained on more than a trillion values, real and invented. TabPFN-TS-3 learned from invented series only.

Are they better? Three comparisons that did not come from the makers of the models:

| Study | Data | Result |
| --- | --- | --- |
| Ebrahim, Mohamed Ali and El-Kotory, September 2026 | 7,200 simulated series from nine processes, 12 steps ahead | Neither side always wins. TimesFM-3 is never more than 1.31 times as wrong as the best method. Every classical method is at least 2.2 times as wrong somewhere. With four or more seasons of data from a seasonal ARIMA process, automatic ARIMA is 21 to 24% more accurate |
| Moghadasi and Ghaderi, September 2026 | Seven groups of series, tested on values from 2026 only | The pre-trained models come first in five groups. For electricity, Theta is best. For exchange rates, nothing is clearly better than “the same as before” |
| Kohyarnejadfard and Reavie, December 2026 | 1,000 series of weekly shop sales, 4 weeks ahead | Median MASE 0.610 for Chronos-2, 0.616 for TimesFM-2.5, 0.617 for automatic ARIMA and 0.623 for the network N-HiTS: no difference that a test can see. For 1,000 series, they needed 2.3, 5.8, 3,404 and 16.8 seconds |

So the new models are less the best choice than a safe one. They rarely fail badly, they need no training, and with a graphics card they are cheap. Where a series has several clean seasons and nothing else going on, the methods of this chapter are as good or better.

### What a benchmark proves

A pre-trained model is tested on public data, and public data are what it was trained on. Meyer et al. (2025) traced 401 data sets through the papers of 22 such models. Only 6% of them had never been used for training by any of the models. In one experiment that they report, a model whose training had included the test data had an error 4 to 34 points lower, in percent of the values. The larger the model, the larger the gap.

It need not be that much. Yang, Sehgal and Bayati (2026) compared rain gauges that Chronos had seen in training with others that it had not. Whatever advantage there is, it is below about 6%. Copies planted on purpose left a trace in Chronos and TimesFM only after 10 to 20 repetitions.

Later data are not a full answer either. In the second study of the table, no model could have seen the test values. Still, TimesFM was further ahead of Chronos on page views of Wikipedia, a kind of series that it had been trained on, than elsewhere. The authors conclude that the useful question is not which model is best, but whether your series look like those it grew up with.

Exercise 16 shows the effect in small. If the boosting model of practice 3 is also trained on the last two days of half of the series, its MASE on this half falls from 0.795 to 0.729. On the other half it hardly changes, from 0.794 to 0.786.

The ranges are no better than those of practice 6. In the second study, the 80% ranges of all six pre-trained models held less than 80%. The repair is the same.

### Words as an input

The numbers do not know that the shop will be closed next week. People do, and they say it in words. The benchmark Context is Key (Williams et al., 2025) consists of tasks that cannot be solved without the text that comes with them. Chronos-3 reads such text along with the values. On Amazon’s own benchmark with texts, this lowers the error by about 30% on average. Other systems let a language model plan: it chooses the method, cuts off a past that no longer counts, and corrects the result.

The weak point is the test. A text written after the event contains the answer, and a language model may simply remember what happened. Honest tests need texts and values that are newer than the model.

### Networks that have learned to filter

What does such a model compute? Akram and Vikalo (2026) trained a transformer on short series from random state-space models and froze it. Shown a new system, it forecasts nearly as well as the Kalman filter that knows the system’s matrices, although nobody told it that there are hidden states. Vlădărean, Zhang and Sra (2026) show in theory how layers of attention can do this. The filter of this chapter is still the best possible answer for its kind of series, and so it has become the ruler by which the networks are measured. The hidden chains of 12.12 play the same part for language models.

### The weather

The greatest success is not in business data. The European weather centre ECMWF runs a learned model, AIFS, next to its physical one: a single forecast since February 25, 2025, and an ensemble with a range since July 1, 2025. For most quantities, the centre reports errors that are 5 to 15% lower some days ahead. For the wind at weather stations, an independent comparison found the ensemble of the physical model better (Kocsis and Baran, 2026). And the learned model stands on the other’s shoulders. It was trained on decades of past weather that a physical model had reconstructed from measurements.

### Open questions

- How do you test a model when nobody can list what it has seen?
- Can a pre-trained model say that a series is unlike anything it knows?
- Should forecast and decision be learned together? The winner of the VN2 inventory competition of 2025 kept them apart: one boosting model for all products, followed by a rule that knows the costs (Szabłowski, 2026).
- How do you score a forecast that changes what happens, such as a warning that people heed?

## Summary

### Key results

- In a time series, order is information. That makes forecasts possible, and it forbids tests with shuffled rows.
- Exponential smoothing, ARIMA(0, 1, 1) and the settled Kalman filter of a wandering level are three names for one model.
- Every ARIMA, smoothing and structural model can be written as a state-space model. The filter gives its forecasts, its likelihood and an answer to missing values.
- The score decides which forecast wins. The mean is best for squared errors, the median for absolute ones, a quantile for costs that differ by direction.
- The average of three simple methods beats each of them, and beats choosing. The best method on the past is hardly more likely than the others to win again.
- A rule of thumb belongs next to every model. For about three series in ten, it is better than the average of the best classical methods.
- One model for many related series learns more than each series could teach alone, and it can use causes. Trees cannot go beyond what they have seen.
- Ranges from a formula are too narrow. Measure how often they hold, distance by distance, and stretch them.
- Two things that wander nearly always look related, and a test can hardly tell a wandering series from one that returns slowly.
- New values matter at once, new weights hardly.
- Pre-trained models are a safe choice and rarely a much better one. Test them on data that are newer than they are.

### Numbers from this chapter

| Result | Value | Source |
| --- | --- | --- |
| Airline passengers, the last two years | 8.5% off with ARIMA, 5.8% with smoothing, 15.5% with the same month of the last known year | arima.py, ets.py |
| The Nile as a wandering level | Variances 15,099 and 1,469; the gain settles at 0.267 | kalman.py |
| 3,003 series, MASE | 1.764 the last season, 1.362 Theta, 1.328 the average of three, 1.406 the best one of the past | which\_model.py |
| The winner on the past wins again | In 34% of the series, with three methods | which\_model.py |
| Tomorrow’s electricity, mean error | 367 MW the same as yesterday, 210 boosting, 135 with the true temperature, 45 with a leak | demand.py |
| The record of 9,345 MW | 8,533 from a linear model, 7,633 from boosting | demand.py |
| Shuffled test against an honest one | 77 and 219 MW | demand.py |
| 414 hourly series, one boosting model | MASE 0.794; best entry of 2018: 0.801 | lags.py |
| Seat belts made compulsory | 21.1% fewer drivers killed or badly hurt, 95% range 13.6% to 28.0% | seatbelts.py |
| Spare parts, “always 0” | Smallest absolute error (0.414), highest cost (3.730) | spare\_parts.py |
| Ranges that promise 95% | Hold 73% to 94%; after the repair 93% to 98% | intervals.py |
| Independent random walks of 100 values | 76% “significant” slopes | spurious.py |
| Unit root test, φ = 0.95, 100 values | Notices in 12% of the cases that the series returns | unit\_root.py |
| φ estimated from 25 values | The 95% range ten steps ahead holds 74.3% | horizon.py |
| Learned weights for four forecasts | Worse than equal ones with 50 past errors, better with 200 | combine.py |
| 90% range for 2014, set in 2013 | Holds 50% in January and 84.7% over the year; corrected daily, 89.4% | adaptive.py |
| Forecasts that add up | Regions 6.0% better, the total 18.2% worse | hierarchy.py |
| 18 months, every fifth series | MASE 0.854 from one start, 0.521 with new values, 0.494 with new weights every month as well | timeseries-rs |
| A model that has seen the test | MASE 0.729 instead of 0.795 | exercises\_check.py |

### Formula sheet

| Concept | Formula |
| --- | --- |
| AR(1) | ρ\_k = φᵏ, variance σ²/(1 − φ²) |
| What a shock does | ψ\_j = θ\_j + φ₁ψ\_{j−1} + … + φ\_pψ\_{j−p}, ψ₀ = 1 |
| Error h steps ahead | Variance σ²(1 + ψ₁² + … + ψ\_{h−1}²) |
| Airline model | (1 − B)(1 − B¹²)y\_t = (1 + θB)(1 + ΘB¹²)e\_t |
| Exponential smoothing | ℓ\_t = ℓ\_{t−1} + α(y\_t − ℓ\_{t−1}) |
| Kalman gain | Pz/f with f = zᵀPz + r |
| Wandering level in the long run | P = (q + √(q² + 4qr))/2, K = P/(P + r), K²/(1 − K) = q/r |
| The same as ARIMA | (0, 1, 1) with θ = −(1 − α), α = K |
| Log-likelihood | −½ Σ\_t (ln 2πf\_t + v\_t²/f\_t) |
| AICc | −2 ln L + 2kn/(n − k − 1) |
| MASE | Mean \|y − ŷ\| divided by the mean \|y\_t − y\_{t−m}\| of the past |
| Pinball loss at τ | τ(y − q) above q, (1 − τ)(q − y) below |
| Best stock | The quantile c/(c + d); c for a missing unit, d for one left over |
| Average of two forecasts | Variance (1 + v + 2r√v)/4 |
| Estimated φ | Too small by about (1 + 3φ)/n |
| A range that corrects itself | a\_{t+1} = a\_t + s(α − m\_t) |
| Forecasts that add up | S(SᵀW⁻¹S)⁻¹SᵀW⁻¹ · all forecasts |

### Glossary

| Term | Meaning |
| --- | --- |
| Horizon | How many steps ahead a forecast looks |
| Stationary | Mean, variance and autocovariances stay the same over time |
| Autocorrelation | The correlation of a series with itself some steps earlier |
| White noise | Values without any correlation between different times |
| Random walk | The sum of all shocks so far; it never returns on purpose |
| Difference | The value minus the one before, or minus the one a season before |
| Unit root | φ = 1: shocks never fade |
| Invertible | The shocks can be found from the past values |
| State | What a model remembers of the past |
| Gain | The share of an error that corrects the state |
| Filtering, smoothing | The state given the values so far, or given all values |
| Backtest, rolling origin | A test that learns up to a day, forecasts, and moves the day forward |
| Leak | Something in the features that was not known at the time of the forecast |
| Coverage | How often a range holds the true value |
| Conformal prediction | Setting the width of ranges by the errors made on past data |
| Global model | One model that learns from many series |
| Reconciliation | Moving forecasts until the parts add up to the wholes |
| Cointegration | Two series that wander together, so that a combination of them returns |

### Cheat sheet

| Situation | What to do |
| --- | --- |
| Before anything else | Compute “the same as one season ago” and its error |
| Swings grow with the level | Take logarithms |
| Many series, no time | Average smoothing, Theta and ARIMA |
| Many related series, or known causes | One boosting model on lags, calendar and causes |
| Rare extremes matter | Test on them alone; prefer a model that can go beyond its data |
| Missing values | A state-space model, no filling by hand |
| Did it work? | A structural model with a step, and a forecast without it |
| Mostly zeros | Quantiles, judged by cost |
| A range is needed | Check the coverage on past windows, then stretch |
| Conditions change | Let the range correct itself |
| Two series seem related | Compare their differences |
| Plans on several levels | Reconcile, and show what it costs |
| After the launch | Watch the bias and the coverage per group, and the rule of thumb |

## Exercises

Eighteen exercises, three per level. The numbers in the answer sketches are printed by exercises\_check.py in the [code bundle](code/).

**L1: concepts**

1. A model forecasts tomorrow’s sales of ice cream from tomorrow’s temperature. On the last two years, it is excellent. What is wrong, and how do you test it properly?
2. A kiosk sold 10, 20, 30 and 20 boxes in the four quarters of last year, and 12, 24, 36 and 24 in those of this year. Forecast the next four quarters in three ways: the same as last quarter, the same as a year ago, and the same as a year ago plus this year’s growth. Which one do you trust?
3. A team says that its 95% ranges are fine. In 4 of the last 20 weeks, the truth lay outside. Bad luck?

**L2: computing**

4. Compute the autocorrelations of 1, 2, 3, 2, 1, 2, 3, 2 at the lags 1, 2 and 4. What do they say?
5. A series has the mean 20, φ = 0.5 and shocks of variance 3. The last value was 28. Forecast the next three values with 95% ranges. What is the range far away?
6. Repeat problem 4 of the worked example with the third value missing: 10, 12, nothing, 15.

**L3: deriving and building**

7. Is y\_t = 1.2y\_{t−1} − 0.32y\_{t−2} + e\_t stationary? Compute ψ₁, ψ₂ and ψ₃, and the variance of the error three steps ahead.
8. Show that y\_t = e\_t + 2e\_{t−1} with shocks of variance 1 has the same autocovariances as y\_t = e\_t + 0.5e\_{t−1} with shocks of variance 4. How wrong is the best forecast one step ahead: by a variance of 1 or of 4?
9. Fit the airline model to the passengers themselves instead of their logarithm, and forecast the last two years. What happens to the errors and to the ranges?

**L4: proving and estimating**

10. A level wanders by shocks of variance q under noise of variance r. Show that the gain K settles where K²/(1 − K) = q/r. Which ratio belongs to a gain of 0.2, and which gain to q = r?
11. When is the average of two forecasts better than the better one of them? Give the largest variance that the second one may have, relative to the first, for the correlations 0, 0.5 and 0.9.
12. How far can the share of misses of the corrected range (Theory, result 7) be from 10% after 365 days, for the steps 0.005, 0.02 and 0.1? Why not choose a very large step?

**L5: designing**

13. A chain sells 40,000 products in 500 shops and needs forecasts for the next 14 days every night. Exponential smoothing with 12 models takes about 20 milliseconds per series, the Theta method 0.05. What do you run?
14. A new model of tomorrow’s electricity demand is reported with an error of 0.9%. The old one has 4.3%. Which questions do you ask?
15. The board wants a plan with a total, eight states and 76 regions that add up. The best forecast of the total and the sum of the regions differ by 3.5%. What do you propose?

**L6: researching**

16. Does a model look better if it has seen the test? Train the boosting model of practice 3 also on the future of half of the series, and compare both halves with a clean model.
17. In the M3 series, give each of the three methods a weight that depends on its error on the end of the past. Is that better than the plain average?
18. Take two starts of the rule x\_{t+1} = 4x\_t(1 − x\_t) that differ by 10⁻¹⁰. After how many steps are they 0.1 apart? What does that say about ten times better measurements?

### Answer sketches

**1.** Tomorrow’s temperature is not known today. Only a weather forecast is, and it can be wrong. Test with the forecasts as they were issued on the evening before. In practice 2, knowing the true temperature lowers the error from 210 to 135 megawatts. The real gain lies somewhere in between.

**2.** The same as last quarter: 24 four times. The same as a year ago: 12, 24, 36, 24. With 20% growth: 14.4, 28.8, 43.2, 28.8. The first one ignores the season and is the worst. Between the other two, two years cannot decide: one step of growth may be a trend or an accident. A trend that fades is a good compromise.

**3.** Hardly. If the ranges were right, four or more misses in 20 weeks would have a probability of 1.6%. The ranges are probably too narrow, like those of practice 6.

**4.** The mean is 2, and the squares of the gaps add up to 4. The autocorrelations are 0, −0.75 and 0.5. After two steps the series is on the other side, after four it is back: a season of length 4. In a long series the last two would approach −1 and 1. Here, fewer and fewer pairs are left at larger lags.

**5.** 24, 22 and 21, within ±3.39, ±3.80 and ±3.89. Far away it is 20 ± 3.92, because the variance of the series is 3/(1 − 0.25) = 4.

**6.** After 12, the level is 11.2 with variance 1.2. Without a third value, it stays at 11.2, and the variance grows to 2.2 and then to 3.2 before the last value. The gain is 3.2/5.2 = 0.615 instead of 0.506, so the level moves further, to 13.54. The less is known, the more a new value counts.

**7.** 1 − 1.2B + 0.32B² = (1 − 0.8B)(1 − 0.4B), and both 0.8 and 0.4 lie below 1: it is stationary. ψ₁ = 1.2, ψ₂ = 1.12, ψ₃ = 0.96. Three steps ahead, the variance is 1 + 1.44 + 1.2544 = 3.694. Far away it is 6.419.

**8.** Both have the variance 5 and the autocovariance 2 at lag 1, so the autocorrelation is 0.4. With θ = 2, the shock e\_t cannot be found from the past values, because the equation for it explodes. The best forecast is that of the invertible form, with an error of variance 4. In a simulation with 100,000 values it is 4.00.

**9.** The errors grow from 8.5% to 14.4%, and only 12 of the 24 months lie inside the 95% range. The swings of the season grow with the level, but the model adds the same swing every year. For July 1960 it says 497 thousand instead of 622.

**10.** In the long run, P = P(1 − K) + q, so PK = q. With P = Kr/(1 − K), K²/(1 − K) = q/r follows. A gain of 0.2 belongs to a ratio of 0.05, so the noise is twenty times as large as the shocks. For q = r the gain is 0.618, the golden ratio.

**11.** While v + 2r√v < 3, so √v < √(r² + 3) − r. The second variance may be up to 3, 1.70 and 1.11 times the first. The more the errors have in common, the less there is to average out.

**12.** At most 0.496, 0.126 and 0.027. A large step corrects fast, but it also jumps: after one miss the range is very wide, after some hits very narrow. The average is right, and the single range is useless.

**13.** That is 20 million series. At 20 milliseconds each, one core needs 111 hours, at 0.05 milliseconds 17 minutes. So the Theta method, or one boosting model for all, runs every night, and the slow methods run for the products that earn the most. Most of these series are mostly zeros. For them, quantiles from groups of similar products are more useful than a model for each one. New values are added every day, and new weights are fitted on the weekend.

**14.** Was the test shuffled? What did the model know at midnight, and does “the demand half an hour ago” appear among the features? Was the weather measured or forecast? What is the error in the hottest hours? How good is “the same as yesterday” in the same test? In this chapter, 0.93% is the error of a leak.

**16.** With trees of depth 16, the MASE of the half that was seen falls from 0.795 to 0.729, and that of the other half from 0.794 to 0.786. The first difference comes from remembering. The second one is small and may be a real gain, from more data of the same two days.

**17.** No. With weights of one over the squared error, MASE is 1.344 against 1.328 for the plain average, worse by 0.016 ± 0.010. The error on the end of one short series says too little about the next (Theory, result 6).

**18.** After 31 steps on average. Every step doubles the gap, and log₂ of 10⁹ is 29.9. A measurement ten times better is worth log₂ 10 = 3.3 more steps, for any number of digits.

### Unsolved exercises

Exercise 15 has no sketch; the part on sums under At scale has the numbers for an answer. Three more to try: add a yearly season to the hourly model of practice 3; let the variance of the noise in kalman.py depend on the month, and see whether the ranges of the accident data get better; and take a series from your own work, compare the average of three methods with “the same as one season ago” over the last twelve windows, and count how often the range held.

## Interview questions

Typical questions by level, with the points a strong answer makes.

### L2: junior

**What does stationary mean, and why does anybody care?** The mean and the variance do not change over time, and the covariance of two values depends only on their distance. Then one long series can stand in for many repetitions, and what I estimate from the past still holds in the future. Most real series are not stationary. I take logarithms if the swings grow with the level, and differences if the level or the season wanders. After both, the airline passengers keep two clear autocorrelations, at the lags 1 and 12, and that suggests the model.

**What is the difference between an AR and an MA model?** An AR model remembers its last values, an MA model its last surprises. The autocorrelation of an AR model fades out and its partial autocorrelation stops after p lags. For an MA model it is the other way round. In practice I let AICc choose the orders and look at what is left over.

**How do you test a forecast?** I hide the future. I learn from the values up to some day, forecast as far ahead as the forecast will be used, compare, and move the day forward. I never shuffle. In this chapter, shuffled rows promised an error of 77 megawatts, and the honest test found 219. And I always run “the same as one season ago” next to the model.

### L3: mid-level

**When do you take exponential smoothing or ARIMA instead of boosting?** When there are few series, each with some seasons of history, and nothing else is known. Boosting needs many rows, so either long series or many related ones, and it pays when prices, holidays or the weather matter. It has one weakness that I check: it cannot go beyond what it has seen. At the record demand of the test year, it was 1,712 megawatts too low, and a linear model with bends only 812.

**Explain the Kalman filter.** Something hidden moves, and I see it through noise. The filter carries a best guess and its uncertainty. Every new value corrects the guess, by a share called the gain: large when the guess is uncertain, small when the measurement is noisy. It handles missing values by skipping the correction. For a level that wanders, the gain settles, and then the filter is an exponential smoothing. For the Nile it settles at 0.267.

**Which error measure do you report?** The one that belongs to the decision. If a missing unit costs nine times as much as one left over, I report the pinball loss at 90%, or the cost itself. To compare over many series I take MASE. I avoid percentages near zero. For spare parts, the forecast “always zero” had the smallest mean absolute error and the highest cost.

**Sales and advertising both rise, and the regression has an R² of 0.9. What do you say?** That two things which wander nearly always look related. Of independent random walks with 100 values, 76% give a significant slope. I compare the changes instead of the levels, or model the errors as a series, and I ask what else has changed. If the difference between the two series returns to a mean, they may really belong together. That is cointegration, and it can be tested.

### L4: senior

**Why is an average of simple methods so hard to beat?** Because their errors partly cancel, and because choosing costs more than it brings. The best method on the end of the past won again in 34% of the M3 series, as if by lot. Learned weights need about a hundred past errors before they beat equal ones, and few series have them. And by convexity, the average can never be the worst.

**Your 95% range holds 80% of the values. Why, and what do you do?** The formula knows only one source of error, the future shocks. It leaves out that the model may be wrong, that its weights were estimated, and that the world changes. I measure the coverage for every distance on past windows and stretch the ranges until they hold what they promise. If the conditions change, I let the level correct itself every day. That keeps the average coverage right for any series, but not every single day.

**How far ahead can one forecast?** It depends on what the series does with a shock. If it returns to its mean, the shock fades: with φ = 0.9, less than 1% of the variance can be forecast after 22 steps, and the honest answer is the mean. If the level wanders, the error grows like √h without end. If the system is chaotic, better measurements buy only a few more steps. So I first ask which kind it is, and then whether the decision can be moved closer to the event.

**One model per series, or one for all?** With long and different series, one each. With many short and similar ones, one for all, because it sees the pattern of the season many times. On 414 hourly series, one boosting model with 16 features was level with the best entries of a competition. It needs a common scale and more care: a leak in one feature spoils every series at once.

### L5: staff and principal

**Twenty million series, every night. How do you design it?** I ask for the decision first, and the level of detail that it needs. Often that already removes a factor of ten. Then I sort the series. The few that earn most of the money get the slow methods and a person who looks at them. The mass gets one global model or something as cheap as the Theta method, which does twenty million in about a quarter of an hour on one core. Series that are mostly zeros get quantiles from groups of similar products. New values enter every night, and weights are fitted on the weekend. Next to everything runs the rule of thumb, and it takes over where the model loses to it.

**A supplier offers a pre-trained model that leads every benchmark. What now?** I am glad, and I test it on our own data from after its release, against our average of classical methods and the rule of thumb, at the horizon that we use. Benchmarks are made of public data, and only 6% of 401 such data sets had never been used to train any of 22 models. I look at the coverage of its ranges, at the hardware it needs, and at the series that differ from everything public. If it is level with what we have, the cost decides, and that includes the people who would have to maintain it.

**The regions add up to one number, and the company forecast says another. Which one is right?** Neither, and the difference is information. I reconcile them: all forecasts are moved as little as possible until they add up, those with the larger errors more. In the example with Australian tourism, this made the regions 6% better and the total 18% worse. So I would tell the board that one plan has a price, show it, and agree which level matters most.

## Further reading

One recommendation per need, then everything else this chapter cites. Entries with a linked DOI were checked in PubMed.

| Source | Why read it | Level |
| --- | --- | --- |
| Hyndman and Athanasopoulos, *Forecasting: Principles and Practice*, third edition, OTexts, 2021 (otexts.com/fpp3; a Python edition is at otexts.com/fpppy) | The best first book, free online, with every classical method and much good sense | L1 |
| Makridakis, Spiliotis and Assimakopoulos, “Statistical and machine learning forecasting methods: concerns and ways forward”, PLoS One 13(3):e0194889, 2018, [DOI](https://doi.org/10.1371/journal.pone.0194889) | A sober comparison that made machine learning take the simple methods seriously | L2 |
| Hyndman and Koehler, “Another look at measures of forecast accuracy”, International Journal of Forecasting 22(4):679–688, 2006 | Why percentages mislead, and where MASE comes from | L2 |
| Hyndman and Khandakar, “Automatic time series forecasting: the forecast package for R”, Journal of Statistical Software 27(3), 2008 | How a program chooses among ARIMA and smoothing models | L3 |
| Bernal, Cummins and Gasparrini, “Interrupted time series regression for the evaluation of public health interventions: a tutorial”, International Journal of Epidemiology 46(1):348–355, 2017, [DOI](https://doi.org/10.1093/ije/dyw098) | Did the measure work? A worked example with regression | L3 |
| Durbin and Koopman, *Time Series Analysis by State Space Methods*, second edition, Oxford University Press, 2012 | The reference for the Kalman filter and structural models; the Nile is its first example | L4 |
| Hamilton, *Time Series Analysis*, Princeton University Press, 1994 | Proofs for ARMA models, unit roots, spurious regression and cointegration | L4 |
| Montero-Manso and Hyndman, “Principles and algorithms for forecasting groups of time series: locality and globality”, International Journal of Forecasting 37(4):1632–1653, 2021 | One model per series or one for all, with theory and experiments | L4 |
| Petropoulos et al., “Forecasting: theory and practice”, International Journal of Forecasting 38(3):705–871, 2022 | An encyclopedia by 80 authors; look up your own field | L5 |
| Fildes, Goodwin, Lawrence and Nikolopoulos, “Effective forecasting and judgmental adjustments: an empirical evaluation and strategies for improvement in supply-chain planning”, International Journal of Forecasting 25(1):3–23, 2009 | What happens when people correct the model | L5 |
| Meyer, Kaltenpoth, Zalipski and Müller, “Rethinking evaluation in the era of time series foundation models: (un)known information leakage challenges”, arXiv:2510.13654, 2025 | Why the tests of pre-trained models are hard to trust | L6 |
| Ansari et al., “Chronos: learning the language of time series”, Transactions on Machine Learning Research, 2024 (arXiv:2403.07815) | The idea of a pre-trained forecaster, clearly explained | L6 |

Also cited:

- **Smoothing.** Brown, *Statistical Forecasting for Inventory Control*, McGraw-Hill, 1959; Holt, “Forecasting seasonals and trends by exponentially weighted moving averages”, 1957, reprinted in International Journal of Forecasting 20(1):5–10, 2004; Winters, “Forecasting sales by exponentially weighted moving averages”, Management Science 6(3):324–342, 1960; Muth, “Optimal properties of exponentially weighted forecasts”, Journal of the American Statistical Association 55(290):299–306, 1960; Hyndman, Koehler, Snyder and Grose, “A state space framework for automatic forecasting using exponential smoothing methods”, International Journal of Forecasting 18(3):439–454, 2002; Assimakopoulos and Nikolopoulos, “The theta model: a decomposition approach to forecasting”, International Journal of Forecasting 16(4):521–530, 2000.
- **ARIMA.** Box and Jenkins, *Time Series Analysis: Forecasting and Control*, Holden-Day, 1970; Levinson, “The Wiener RMS error criterion in filter design and prediction”, Journal of Mathematics and Physics 25:261–278, 1946; Durbin, “The fitting of time-series models”, Review of the International Statistical Institute 28(3):233–244, 1960; Ljung and Box, “On a measure of lack of fit in time series models”, Biometrika 65(2):297–303, 1978; Monahan, “A note on enforcing stationarity in autoregressive-moving average models”, Biometrika 71(2):403–404, 1984; Hurvich and Tsai, “Regression and time series model selection in small samples”, Biometrika 76(2):297–307, 1989.
- **State-space models.** Kalman, “A new approach to linear filtering and prediction problems”, Journal of Basic Engineering 82(1):35–45, 1960; Rauch, Tung and Striebel, “Maximum likelihood estimates of linear dynamic systems”, AIAA Journal 3(8):1445–1450, 1965; Harvey, *Forecasting, Structural Time Series Models and the Kalman Filter*, Cambridge University Press, 1989; Harvey and Durbin, “The effects of seat belt legislation on British road casualties: a case study in structural time series modelling”, Journal of the Royal Statistical Society A 149(3):187–227, 1986; Nelder and Mead, “A simplex method for function minimization”, The Computer Journal 7(4):308–313, 1965.
- **Competitions and combinations.** Makridakis and Hibon, “The M3-Competition: results, conclusions and implications”, International Journal of Forecasting 16(4):451–476, 2000; Makridakis, Spiliotis and Assimakopoulos, “The M4 Competition: 100,000 time series and 61 forecasting methods”, International Journal of Forecasting 36(1):54–74, 2020; Zhao and Feng, “For2For: learning to forecast from forecasts”, arXiv:2001.04601, 2020 (the best values of 2018 in practice 3); Bates and Granger, “The combination of forecasts”, Operational Research Quarterly 20(4):451–468, 1969; Claeskens, Magnus, Vasnev and Wang, “The forecast combination puzzle: a simple theoretical explanation”, International Journal of Forecasting 32(3):754–762, 2016.
- **Rare demand, and sums.** Croston, “Forecasting and stock control for intermittent demands”, Operational Research Quarterly 23(3):289–303, 1972; Syntetos and Boylan, “The accuracy of intermittent demand estimates”, International Journal of Forecasting 21(2):303–314, 2005; Wickramasuriya, Athanasopoulos and Hyndman, “Optimal forecast reconciliation for hierarchical and grouped time series through trace minimization”, Journal of the American Statistical Association 114(526):804–819, 2019; Schäfer and Strimmer, “A shrinkage approach to large-scale covariance matrix estimation and implications for functional genomics”, Statistical Applications in Genetics and Molecular Biology 4:32, 2005, [DOI](https://doi.org/10.2202/1544-6115.1175).
- **Theory.** Wold, *A Study in the Analysis of Stationary Time Series*, Almqvist & Wiksell, 1938; Yule, “Why do we sometimes get nonsense-correlations between time-series?”, Journal of the Royal Statistical Society 89(1):1–63, 1926; Granger and Newbold, “Spurious regressions in econometrics”, Journal of Econometrics 2(2):111–120, 1974; Phillips, “Understanding spurious regressions in econometrics”, Journal of Econometrics 33(3):311–340, 1986; Engle and Granger, “Co-integration and error correction: representation, estimation, and testing”, Econometrica 55(2):251–276, 1987; Dickey and Fuller, “Distribution of the estimators for autoregressive time series with a unit root”, Journal of the American Statistical Association 74(366):427–431, 1979; Marriott and Pope, “Bias in the estimation of autocorrelations”, Biometrika 41(3–4):390–402, 1954; May, “Simple mathematical models with very complicated dynamics”, Nature 261:459–467, 1976, [DOI](https://doi.org/10.1038/261459a0) (the rule of result 1); Gibbs and Candès, “Adaptive conformal inference under distribution shift”, NeurIPS 2021 (arXiv:2106.00170).
- **Frontier.** The announcements of Chronos-3 (Amazon Science, December 4, 2026) and TimesFM-3 (Google, August 31, 2026); Ebrahim, Mohamed Ali and El-Kotory, “Foundation or formula? A simulation-based comparison of Google’s TimesFM-3 and classical time-series models”, arXiv:2610.00589, 2026; Moghadasi and Ghaderi, “A later test set is not a new domain: pretraining familiarity survives a contamination-free hold-out”, arXiv:2609.10357, 2026; Kohyarnejadfard and Reavie, “Cost-aware benchmarking of local, global, and foundation models for time series forecasting”, arXiv:2612.08361, 2026; Yang, Sehgal and Bayati, “How much does pretraining contamination help time series foundation models?”, arXiv:2611.35071, 2026; Williams et al., “Context is key: a benchmark for forecasting with essential textual information”, ICML 2025 (arXiv:2410.18959); Akram and Vikalo, “Transformers as implicit state estimators: in-context learning in dynamical systems”, Transactions on Machine Learning Research, 2026 (arXiv:2410.16546); Vlădărean, Zhang and Sra, “On learning linear dynamical systems in context with attention layers”, ICLR 2026; Kocsis and Baran, “AI and physics-based weather forecasting: a comparative study”, arXiv:2606.02508, 2026; ECMWF Newsletter 187, 2026 (the learned weather model); Szabłowski, “One global model, many behaviors”, arXiv:2601.18919, 2026.
- **Data.** The Nile, the airline passengers and the car drivers come with the language R; the M3 series from the R package Mcomp, the spare parts from expsmooth, the electricity demand from tsibbledata and the trips in Australia from tsibble, all by Hyndman and co-authors; the hourly series from the M4 competition.

---

[Contents](../../README.md) · [Part XII](../README.md) · [← 12.12 Probabilistic models](../12-probabilistic-models/README.md) · [12.14 Recommender systems →](../14-recommender-systems/README.md) · [Code](code/)

<sub>© 2026 Ömer Ekmen · Text and pictures: [CC BY-NC-SA 4.0](../../LICENSE) · Code: [MIT](../../LICENSE-CODE)</sub>
