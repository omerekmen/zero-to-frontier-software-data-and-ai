//! Chapter 2.7: traits and generics, static and dynamic dispatch, iterators and closures.

use ch2_7::model::{Constant, Linear, Model};
use ch2_7::rides::load;
use std::hint::black_box;
use std::time::Instant;

/// Generic: compiled once per concrete model type (static dispatch).
fn total_static<M: Model>(m: &M, km: &[f64]) -> f64 {
    km.iter().map(|&x| m.predict(x)).sum()
}

/// Trait object: one compiled version, the method looked up at run time (dynamic dispatch).
fn total_dynamic(m: &dyn Model, km: &[f64]) -> f64 {
    km.iter().map(|&x| m.predict(x)).sum()
}

fn best_ms(mut f: impl FnMut() -> f64) -> f64 {
    (0..5)
        .map(|_| {
            let t0 = Instant::now();
            black_box(f());
            t0.elapsed().as_secs_f64() * 1000.0
        })
        .fold(f64::INFINITY, f64::min)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let (rides, _) = load("../../python/data/rides.csv")?;
    let km: Vec<f64> = rides.iter().map(|r| r.distance_km).collect();
    let fare: Vec<f64> = rides.iter().map(|r| r.fare_eur).collect();

    // 1. Two types implementing one trait
    let line = Linear::fit(&km, &fare);
    let mean = Constant(fare.iter().sum::<f64>() / fare.len() as f64);
    println!(
        "1. line: fare = {:.3} + {:.3} * km",
        line.intercept, line.slope
    );
    println!(
        "   MSE: constant {:.3}, line {:.3}",
        mean.mse(&km, &fare),
        line.mse(&km, &fare)
    );

    // 2. A collection of different models needs trait objects
    let models: Vec<(&str, Box<dyn Model>)> = vec![
        ("constant", Box::new(Constant(6.45))),
        ("line", Box::new(line)),
    ];
    for (name, m) in &models {
        println!(
            "2. {name:<8} predicts {:.2} euros for 10 km",
            m.predict(10.0)
        );
    }

    // 3. Static against dynamic dispatch, 1,000,000 predictions, best of 5
    let lin = Linear {
        intercept: 3.0,
        slope: 1.3,
    };
    let s = best_ms(|| total_static(&lin, black_box(&km)));
    let d = best_ms(|| total_dynamic(black_box(&lin as &dyn Model), black_box(&km)));
    println!("3. static {s:.2} ms, dynamic {d:.2} ms");

    // 4. A closure captures `limit`; an iterator chain against a hand-written loop
    let limit = 5.0;
    let chain: f64 = rides
        .iter()
        .filter(|r| r.distance_km > limit)
        .map(|r| r.fare_eur)
        .sum();
    let mut looped = 0.0;
    for r in &rides {
        if r.distance_km > limit {
            looped += r.fare_eur;
        }
    }
    let tc = best_ms(|| {
        black_box(&rides)
            .iter()
            .filter(|r| r.distance_km > limit)
            .map(|r| r.fare_eur)
            .sum()
    });
    let tl = best_ms(|| {
        let mut acc = 0.0;
        for r in black_box(&rides) {
            if r.distance_km > limit {
                acc += r.fare_eur;
            }
        }
        acc
    });
    println!(
        "4. fares over {limit} km: chain {chain:.2}, loop {looped:.2}; chain {tc:.2} ms, loop {tl:.2} ms"
    );
    Ok(())
}
