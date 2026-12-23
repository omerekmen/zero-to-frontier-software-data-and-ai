//! Known answers: the worked example, published results, and the Python scripts.

use timeseries_rs::{
    Series,
    arima::{Arima, Order, errors},
    ets::{Shape, State, Weights, choose},
    kalman::Model,
    minimize, on_threads,
    series::{acf, levinson},
    theta,
};

fn close(a: f64, b: f64, within: f64) {
    assert!((a - b).abs() <= within, "{a} is not {b} +- {within}");
}

fn read(name: &str) -> Vec<Series> {
    Series::read(format!("../python/for_rust/{name}")).expect("run export_for_rust.py first")
}

fn nile_model() -> Model {
    Model::level(15_098.6, 1_469.1)
}

#[test]
fn smoothing_by_one_half() {
    let half = Weights {
        alpha: 0.5,
        phi: 1.0,
        ..Weights::default()
    };
    let mut state = State {
        level: 10.0,
        ..State::default()
    };
    for value in [10.0, 12.0, 11.0, 15.0] {
        state.update(&half, value - state.forecast(&half));
    }
    assert_eq!(state.level, 13.0);
}

#[test]
fn the_gain_settles_at_one_half() {
    let f = Model::level(2.0, 1.0).filter(&[10.0, 12.0, 11.0, 15.0, 0.0, 0.0, 0.0, 0.0, 0.0]);
    let gains: Vec<f64> = f.cov.iter().zip(&f.variance).map(|(p, v)| p / v).collect();
    for (gain, known) in gains.iter().zip([1.0, 0.6, 0.5238, 0.5059]) {
        close(*gain, known, 1e-4);
    }
    close(gains[8], 0.5, 1e-4);
    close(f.mean[4], 13.071, 1e-3);
}

#[test]
fn the_nile_as_in_the_textbook() {
    let nile = &read("nile.txt")[0].past;
    let loss = |x: &[f64]| -Model::level(x[0].exp(), x[1].exp()).log_likelihood(nile, 1);
    let (x, least) = minimize(loss, &[10.0, 8.0], 1.0);
    close(x[0].exp(), 15_099.0, 2.0);
    close(x[1].exp(), 1_469.0, 1.0);
    close(least, 632.55, 0.01);
    let smooth = nile_model().smooth(&nile_model().filter(nile));
    close(smooth[27].0, 999.6, 0.1);
    close(smooth[27].1.sqrt(), 48.2, 0.1);
}

#[test]
fn missing_years_are_filled_in() {
    let mut nile = read("nile.txt")[0].past.clone();
    nile[20..40].fill(f64::NAN);
    nile[60..80].fill(f64::NAN);
    let smooth = nile_model().smooth(&nile_model().filter(&nile));
    for (t, level, sd) in [(19, 1_000.0, 60.0), (29, 903.0, 99.0), (39, 807.0, 69.0)] {
        close(smooth[t].0, level, 0.6);
        close(smooth[t].1.sqrt(), sd, 0.6);
    }
}

#[test]
fn the_likelihood_of_a_short_autoregression() {
    // known in closed form: the first value has the variance 1 / (1 - 0.64)
    let y = [1.0, 0.5, -1.0, 2.0];
    let (gaps, variances) = errors(&y, &[1.0, -0.8], &[1.0]);
    close(variances[0], 1.0 / 0.36, 1e-9);
    close(gaps[0], 1.0, 1e-12);
    for t in 1..4 {
        close(gaps[t], y[t] - 0.8 * y[t - 1], 1e-12);
        close(variances[t], 1.0, 1e-9);
    }
}

#[test]
fn the_likelihood_of_two_values_of_a_moving_average() {
    // the covariance matrix is [[1.25, 0.5], [0.5, 1.25]]
    let (gaps, variances) = errors(&[2.0, 1.0], &[1.0], &[1.0, 0.5]);
    close(variances[0], 1.25, 1e-12);
    close(variances[1], 1.25 - 0.25 / 1.25, 1e-12);
    close(gaps[1], 1.0 - 0.5 / 1.25 * 2.0, 1e-12);
}

#[test]
fn the_airline_model_matches_statsmodels() {
    let y: Vec<f64> = read("air.txt")[0].past.iter().map(|v| v.ln()).collect();
    let model = Arima::fit(&y, Order::airline(12));
    close(model.ma[1], -0.4018, 1e-4);
    close(model.ma[12], -0.5569, 1e-4);
    close(model.sigma2, 0.001348, 1e-6);
    close(model.log_likelihood, 244.6965, 1e-4);
    let (mean, sd) = Arima::fit(&y[..120], Order::airline(12)).forecast(24);
    let inside = (0..24)
        .filter(|&h| (y[120 + h] - mean[h]).abs() < 1.96 * sd[h])
        .count();
    assert_eq!(inside, 24);
}

#[test]
fn smoothing_the_airline_data_matches_python() {
    let y: Vec<f64> = read("air.txt")[0].past[..120]
        .iter()
        .map(|v| v.ln())
        .collect();
    let model = choose(&y, 12);
    assert_eq!(
        model.shape,
        Shape {
            trend: true,
            damped: false,
            season: 12
        }
    );
    close(model.weights.alpha, 0.770, 1e-3);
    close(model.aicc, -426.95, 0.02);
}

#[test]
fn the_season_of_the_theta_method() {
    let factors = [0.5, 1.0, 1.5, 1.0];
    let y: Vec<f64> = (0..40).map(|t| 100.0 * factors[t % 4]).collect();
    for (value, factor) in theta::forecast(&y, 4, 4).iter().zip(factors) {
        close(*value, 100.0 * factor, 1e-6);
    }
}

#[test]
fn levinson_solves_the_equations() {
    let r = acf(&read("nile.txt")[0].past, 5);
    let (phi, partial) = levinson(&r);
    for k in 1..=5usize {
        let sum: f64 = phi
            .iter()
            .enumerate()
            .map(|(i, w)| w * r[k.abs_diff(i + 1)])
            .sum();
        close(sum, r[k], 1e-12);
    }
    assert_eq!(phi[4], partial[4]);
}

#[test]
fn threads_keep_the_order() {
    let items: Vec<usize> = (0..1_000).collect();
    assert_eq!(
        on_threads(&items, 3, |i| i * i),
        items.iter().map(|i| i * i).collect::<Vec<_>>()
    );
}
