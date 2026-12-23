//! Runs the models on the data of the chapter: the Nile, the airline passengers, the seat
//! belts, and the 1,428 monthly series of the M3 competition.

use std::{array::from_fn, hint::black_box, time::Instant};

use timeseries_rs::{
    Series,
    arima::{Arima, Order},
    ets::automatic,
    kalman::Model,
    mase, minimize, on_threads, smape, theta,
};

fn read(name: &str) -> Vec<Series> {
    Series::read(format!("../python/for_rust/{name}")).expect("run export_for_rust.py first")
}

/// Runs a task five times and prints the fastest run.
fn clock<R>(name: &str, mut task: impl FnMut() -> R) -> R {
    let mut best = f64::INFINITY;
    let mut out = None;
    for _ in 0..5 {
        let start = Instant::now();
        out = Some(black_box(task()));
        best = best.min(start.elapsed().as_secs_f64());
    }
    println!("  {name:52} {best:.6} s");
    out.expect("the task ran five times")
}

/// The model of seatbelts.py. x: logarithms of the noise and of the shocks of the level and
/// the season.
fn structural(x: &[f64], facts: &[&[f64]]) -> Model {
    let k = 12 + facts.len();
    let row = |t: usize| {
        let mut row = vec![0.0; 12];
        (row[0], row[1]) = (1.0, 1.0);
        row.extend(facts.iter().map(|f| f[t]));
        row
    };
    let (mut step, mut shock, mut cov) = (vec![0.0; k * k], vec![0.0; k * k], vec![0.0; k * k]);
    for i in 0..k {
        cov[i * k + i] = 1e6;
        match i {
            1 => step[k + 1..k + 12].fill(-1.0),
            2..12 => step[i * k + i - 1] = 1.0,
            _ => step[i * k + i] = 1.0,
        }
    }
    (shock[0], shock[k + 1]) = (x[1].exp(), x[2].exp());
    let see = (0..facts[0].len()).map(row).collect();
    Model {
        see,
        step,
        shock,
        noise: x[0].exp(),
        mean: vec![0.0; k],
        cov,
    }
}

fn classics() {
    println!("The Nile");
    let nile = &read("nile.txt")[0].past;
    let level = |x: &[f64]| Model::level(x[0].exp(), x[1].exp());
    let loss = |x: &[f64]| -level(x).log_likelihood(nile, 1);
    let (x, least) = clock("fit of the two variances", || {
        minimize(loss, &[10.0, 8.0], 1.0)
    });
    println!(
        "  noise {:.0}, shocks {:.0}, log-likelihood {:.2}",
        x[0].exp(),
        x[1].exp(),
        -least
    );
    let smooth = level(&x).smooth(&level(&x).filter(nile));
    println!(
        "  level of 1898 in hindsight: {:.0} +- {:.0}",
        smooth[27].0,
        smooth[27].1.sqrt()
    );
    let long: Vec<f64> = (0..100_000).map(|t| nile[t % 100]).collect();
    clock("one pass over 100,000 values", || {
        level(&x).log_likelihood(&long, 1)
    });

    println!("Airline passengers, logarithm");
    let air: Vec<f64> = read("air.txt")[0].past.iter().map(|v| v.ln()).collect();
    let model = clock("fit of the airline model", || {
        Arima::fit(&air, Order::airline(12))
    });
    println!(
        "  weights {:.4} and {:.4}, variance {:.6}, log-likelihood {:.2}, AICc {:.1}",
        model.ma[1],
        model.ma[12],
        model.sigma2,
        model.log_likelihood,
        model.aicc()
    );

    println!("Seat belts");
    let table = read("seatbelts.txt");
    let (y, facts) = (&table[0].past, [&table[1].past[..], &table[2].past[..]]);
    let build = |x: &[f64]| structural(x, &facts);
    let loss = |x: &[f64]| -build(x).log_likelihood(y, 14);
    let start = [0.004f64, 0.0005, 1e-6].map(f64::ln);
    let (x, _) = clock("fit of the structural model", || {
        minimize(loss, &start, 1.0)
    });
    let (state, cov) = build(&x).last(y);
    let (law, sd) = (state[13], cov[13 * 14 + 13].sqrt());
    println!(
        "  law {law:.3} +- {sd:.3}: {:.1}%",
        100.0 * (law.exp() - 1.0)
    );
    let model = build(&x);
    clock("filter and smoother, 192 months, 14 states", || {
        model.smooth(&model.filter(y))
    });
}

fn competition(monthly: &[Series]) {
    println!(
        "The monthly series of the M3 competition: {}",
        monthly.len()
    );
    let show = |name: &str, all: &[Vec<f64>]| {
        let mean = |f: &dyn Fn(&Series, &[f64]) -> f64| {
            all.iter().zip(monthly).map(|(g, s)| f(s, g)).sum::<f64>() / all.len() as f64
        };
        let scaled = mean(&|s, g| mase(&s.future, g, &s.past, 12));
        let percent = mean(&|s, g| smape(&s.future, g));
        println!("  {name:34} MASE {scaled:.3}   sMAPE {percent:.2}");
    };
    let airline = |s: &Series| {
        let logs: Vec<f64> = s.past.iter().map(|v| v.max(1e-3).ln()).collect();
        let (mean, _) = Arima::fit(&logs, Order::airline(12)).forecast(18);
        mean.iter().map(|v| v.exp()).collect()
    };
    let smoothing = |s: &Series| automatic(&s.past, 12).forecast(18);
    let theta = |s: &Series| theta::forecast(&s.past, 12, 18);
    type Method<'a> = (&'a str, &'a (dyn Fn(&Series) -> Vec<f64> + Sync));
    let methods: [Method; 3] = [
        ("smoothing, 12 models each", &smoothing),
        ("Theta", &theta),
        ("airline model", &airline),
    ];
    let forecasts = methods.map(|(name, f)| {
        let [_, all] = [1, 2].map(|threads| {
            let start = Instant::now();
            let all = on_threads(monthly, threads, f);
            let time = start.elapsed().as_secs_f64();
            println!("  {name:34} {threads} threads {time:.3} s");
            all
        });
        show(name, &all);
        all
    });
    let average: Vec<Vec<f64>> = (0..monthly.len())
        .map(|i| {
            (0..18)
                .map(|h| forecasts.iter().map(|f| f[i][h]).sum::<f64>() / 3.0)
                .collect()
        })
        .collect();
    show("average of the three", &average);
}

/// One-step forecasts for the 18 months of the future. The model is chosen and fitted again
/// after every `pause` months, and in between it only takes in the new values.
fn follow(s: &Series, pause: usize) -> [f64; 2] {
    let mut known = s.past.clone();
    let mut model = automatic(&known, 12);
    let blind = model.forecast(18);
    let mut fresh = Vec::new();
    for (h, &value) in s.future.iter().enumerate() {
        if h > 0 && h % pause == 0 {
            model = automatic(&known, 12);
        }
        fresh.push(model.forecast(1)[0]);
        model.update(value);
        known.push(value);
    }
    [blind, fresh].map(|f| mase(&s.future, &f, &s.past, 12))
}

fn main() {
    classics();
    let monthly = read("m3_monthly.txt");
    competition(&monthly);
    println!("18 months, one at a time: every fifth series, two threads");
    let some: Vec<Series> = monthly.iter().step_by(5).cloned().collect();
    for (pause, name) in [(18, "never"), (6, "every 6 months"), (1, "every month")] {
        let start = Instant::now();
        let all = on_threads(&some, 2, |s| follow(s, pause));
        let time = start.elapsed().as_secs_f64();
        let [blind, fresh]: [f64; 2] =
            from_fn(|i| all.iter().map(|m| m[i]).sum::<f64>() / all.len() as f64);
        if pause == 18 {
            println!("  all 18 months forecast at the start: MASE {blind:.3}");
        }
        println!("  new values every month, fitted again {name:15}: MASE {fresh:.3}, {time:.2} s");
    }
}
