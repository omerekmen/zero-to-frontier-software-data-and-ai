//! Chapter 2.7: checks for the answer sketches to the exercises.

use ch2_7::model::{Linear, Model};
use ch2_7::rides::{load, mean_fare_by_city};
use std::collections::HashMap;
use std::fs;
use std::hint::black_box;
use std::thread;
use std::time::Instant;

// Exercise 1: median, sorting a copy so the caller's data is untouched
fn median(xs: &[f64]) -> Option<f64> {
    if xs.is_empty() {
        return None;
    }
    let mut v = xs.to_vec();
    v.sort_by(f64::total_cmp);
    let m = v.len() / 2;
    Some(if v.len().is_multiple_of(2) {
        (v[m - 1] + v[m]) / 2.0
    } else {
        v[m]
    })
}

// Exercise 4: a third model type
struct Quadratic {
    a: f64,
    b: f64,
    c: f64,
}

impl Model for Quadratic {
    fn predict(&self, km: f64) -> f64 {
        self.a + self.b * km + self.c * km * km
    }
}

// Exercise 5: one generic function for any ordered type
fn argmax<T: PartialOrd>(xs: &[T]) -> Option<usize> {
    let mut best = 0;
    for i in 1..xs.len() {
        if xs[i] > xs[best] {
            best = i;
        }
    }
    if xs.is_empty() { None } else { Some(best) }
}

// Exercise 6: a zero-copy ride
struct RideRef<'a> {
    city: &'a str,
    fare: f64,
}

fn parse_ref(line: &str) -> Option<RideRef<'_>> {
    let mut it = line.split(',');
    let city = it.nth(1)?;
    let fare = it.nth(3)?.parse().ok()?;
    Some(RideRef { city, fare })
}

fn ms(t0: Instant) -> f64 {
    t0.elapsed().as_secs_f64() * 1000.0
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    println!(
        "1. median {:?} {:?} {:?}",
        median(&[3.0, 1.0, 2.0]),
        median(&[4.0, 1.0, 3.0, 2.0]),
        median(&[])
    );

    let (rides, _) = load("../../python/data/rides.csv")?;
    let km: Vec<f64> = rides.iter().map(|r| r.distance_km).collect();
    let fare: Vec<f64> = rides.iter().map(|r| r.fare_eur).collect();
    let line = Linear::fit(&km, &fare);
    let quad = Quadratic {
        a: line.intercept,
        b: line.slope,
        c: 0.0,
    };
    let bent = Quadratic {
        a: line.intercept,
        b: line.slope,
        c: 0.01,
    };
    println!(
        "4. MSE line {:.4}, quadratic with c=0 {:.4}, with c=0.01 {:.4}",
        line.mse(&km, &fare),
        quad.mse(&km, &fare),
        bent.mse(&km, &fare)
    );

    println!(
        "5. argmax {:?} {:?} {:?}",
        argmax(&[2.0, 7.5, 3.0]),
        argmax(&["Faro", "Porto", "Lisbon"]),
        argmax::<i32>(&[])
    );

    let text = fs::read_to_string("../../python/data/rides.csv")?;
    let t0 = Instant::now();
    let parsed: Vec<RideRef> = text.lines().skip(1).filter_map(parse_ref).collect();
    let t_ref = ms(t0);
    let mut sums: HashMap<&str, (f64, usize)> = HashMap::new();
    for r in &parsed {
        let e = sums.entry(r.city).or_insert((0.0, 0));
        e.0 += r.fare;
        e.1 += 1;
    }
    let t0 = Instant::now();
    let owned = black_box(load("../../python/data/rides.csv")?);
    let t_owned = ms(t0);
    let madrid = sums["Madrid"];
    println!(
        "6. zero-copy parse {t_ref:.0} ms vs owned load {t_owned:.0} ms; Madrid mean {:.4}, {} rides vs {}",
        madrid.0 / madrid.1 as f64,
        parsed.len(),
        owned.0.len()
    );

    let t0 = Instant::now();
    let merged: HashMap<String, (f64, usize)> = thread::scope(|s| {
        let parts: Vec<_> = rides
            .chunks(rides.len().div_ceil(2))
            .map(|chunk| {
                s.spawn(move || {
                    let mut m: HashMap<&str, (f64, usize)> = HashMap::new();
                    for r in chunk {
                        let e = m.entry(r.city.as_str()).or_insert((0.0, 0));
                        e.0 += r.fare_eur;
                        e.1 += 1;
                    }
                    m
                })
            })
            .collect();
        let mut total: HashMap<String, (f64, usize)> = HashMap::new();
        for p in parts {
            for (city, (s, n)) in p.join().unwrap() {
                let e = total.entry(city.to_string()).or_insert((0.0, 0));
                e.0 += s;
                e.1 += n;
            }
        }
        total
    });
    let t_par = ms(t0);
    let seq = mean_fare_by_city(&rides);
    let same = seq.iter().all(|(c, m, n)| {
        let (s, k) = merged[c];
        k == *n && (s / k as f64 - m).abs() < 1e-9
    });
    println!("7. parallel per-city means equal the sequential ones: {same} ({t_par:.1} ms)");

    for presized in [false, true] {
        let mut best = f64::INFINITY;
        for _ in 0..5 {
            let t0 = Instant::now();
            let mut v: Vec<u64> = if presized {
                Vec::with_capacity(10_000_000)
            } else {
                Vec::new()
            };
            for i in 0..10_000_000u64 {
                v.push(i);
            }
            black_box(&v);
            best = best.min(ms(t0));
        }
        println!("8. push 10,000,000 values, with_capacity={presized}: {best:.1} ms");
    }
    Ok(())
}
