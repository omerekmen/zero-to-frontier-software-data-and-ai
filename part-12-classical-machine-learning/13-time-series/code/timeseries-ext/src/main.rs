//! Published crates next to timeseries-rs, on 200 monthly series of the M3 competition and
//! one core: the same series as in timings_statsforecast.py.

use std::time::Instant;

use anofox_forecast::{
    models::{
        arima::{AutoARIMA, AutoARIMAConfig},
        exponential::AutoETS,
        theta::AutoTheta,
    },
    prelude::{Forecaster, TimeSeries},
};
use augurs::{Fit, Predict, ets, mstl::MSTLModel};
use chrono::{DateTime, Duration};
use timeseries_rs::{
    Series,
    arima::{Arima, Order},
    ets::automatic,
    mase, theta,
};

const HORIZON: usize = 18;

/// Fits a model of anofox-forecast.
fn anofox(mut model: impl Forecaster, s: &Series) -> Vec<f64> {
    let days = (0..s.past.len()).map(|t| DateTime::UNIX_EPOCH + Duration::days(30 * t as i64));
    let series = TimeSeries::univariate(days.collect(), s.past.clone()).expect("a series");
    model.fit(&series).expect("a fitted model");
    model
        .predict(HORIZON)
        .expect("a forecast")
        .primary()
        .to_vec()
}

/// Works on the logarithms, and turns the forecast back.
fn on_logs(s: &Series, f: impl Fn(&[f64]) -> Vec<f64>) -> Vec<f64> {
    let logs: Vec<f64> = s.past.iter().map(|v| v.max(1e-3).ln()).collect();
    f(&logs).iter().map(|v| v.exp()).collect()
}

/// Takes the season out, smooths the rest exponentially, and puts the season back.
fn augurs(y: &[f64]) -> Vec<f64> {
    let trend = ets::AutoETS::non_seasonal().into_trend_model();
    let model = MSTLModel::new(vec![12], trend)
        .fit(y)
        .expect("a fitted model");
    model.predict(HORIZON, None).expect("a forecast").point
}

fn main() {
    let path = "../python/for_rust/m3_monthly.txt";
    let all = Series::read(path).expect("run export_for_rust.py first");
    let some: Vec<Series> = all.into_iter().step_by(7).take(200).collect();
    println!("{} monthly series, one core", some.len());
    let quick = AutoARIMAConfig::default()
        .with_seasonal_period(12)
        .with_approximation(true);
    let airline = |y: &[f64]| Arima::fit(y, Order::airline(12)).forecast(HORIZON).0;
    type Method<'a> = (&'a str, &'a dyn Fn(&Series) -> Vec<f64>);
    let methods: [Method; 7] = [
        ("timeseries-rs, smoothing", &|s| {
            automatic(&s.past, 12).forecast(HORIZON)
        }),
        ("timeseries-rs, Theta", &|s| {
            theta::forecast(&s.past, 12, HORIZON)
        }),
        ("timeseries-rs, airline model", &|s| on_logs(s, airline)),
        ("anofox AutoETS", &|s| anofox(AutoETS::with_period(12), s)),
        ("anofox AutoTheta", &|s| anofox(AutoTheta::seasonal(12), s)),
        ("anofox AutoARIMA, approximate", &|s| {
            anofox(AutoARIMA::with_config(quick.clone()), s)
        }),
        ("augurs MSTL + AutoETS", &|s| on_logs(s, augurs)),
    ];
    for (name, method) in methods {
        let start = Instant::now();
        let forecasts: Vec<Vec<f64>> = some.iter().map(method).collect();
        let time = 1e3 * start.elapsed().as_secs_f64() / some.len() as f64;
        let errors = forecasts
            .iter()
            .zip(&some)
            .map(|(f, s)| mase(&s.future, f, &s.past, 12));
        let error = errors.sum::<f64>() / some.len() as f64;
        println!("  {name:30} {time:8.3} ms per series   MASE {error:.3}");
    }
}
