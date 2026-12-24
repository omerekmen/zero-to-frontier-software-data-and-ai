//! How long do people wait, if a server is nearly idle, or nearly full? Four threads need
//! 5 ms for a typical question, so they can answer 800 per second.
//! Prints how long a typical visitor waits, and one of a hundred: first as measured, and then
//! as the formula of Erlang says.

use server::load::{Dice, open, place, visit};
use std::sync::Mutex;
use std::thread::sleep;
use std::time::{Duration, Instant, UNIX_EPOCH};

const THREADS: f64 = 4.0;
const WORK: Duration = Duration::from_millis(5);
const SECONDS: f64 = 30.0;

/// Which part of the visitors waits longer than so many times the usual work?
fn longer(busy: f64, time: f64) -> f64 {
    let load = THREADS * busy;
    let term = |n: i32| (1..=n).fold(1.0, |product, k| product * load / f64::from(k));
    let full = term(4) / (1.0 - busy);
    let queue = full / ((0..4).map(term).sum::<f64>() + full); // the chance to find no thread
    let rest = THREADS - 1.0 - load;
    let extra = if rest.abs() < 1e-9 { time } else { (1.0 - (-time * rest).exp()) / rest };
    (1.0 + queue * extra) * (-time).exp()
}

/// The wait in milliseconds that only this part of the visitors exceeds.
fn formula(busy: f64, part: f64) -> f64 {
    let (mut low, mut high) = (0.0, 1_000.0);
    for _ in 0..100 {
        let middle = (low + high) / 2.0;
        if longer(busy, middle) > part { low = middle } else { high = middle }
    }
    low * WORK.as_secs_f64() * 1e3
}

fn main() {
    // Every run is another evening, with other visitors.
    let seed = UNIX_EPOCH.elapsed().expect("a clock that goes forward").as_nanos() as u64;
    let dice = Mutex::new(Dice(seed));
    let port = open(move || {
        let time = dice.lock().unwrap().time(WORK);
        sleep(time);
    });
    println!("busy    typical   one of 100      formula: typical   one of 100");
    for percent in [10_u32, 30, 50, 60, 70, 80, 85, 90, 95] {
        let busy = f64::from(percent) / 100.0;
        let gap = WORK.div_f64(THREADS * busy);
        let (mut dice, mut moment) = (Dice(!seed), Duration::from_millis(200));
        let mut moments = Vec::new();
        while moment.as_secs_f64() < SECONDS {
            moments.push(moment);
            moment += dice.time(gap);
        }
        let mut waits = visit(port, Instant::now(), &moments, 400);
        let (typical, slow) = (place(&mut waits, 50.0), place(&mut waits, 99.0));
        let (middle, last) = (formula(busy, 0.5), formula(busy, 0.01));
        println!("{percent}%{typical:8.1} ms{slow:10.1} ms{middle:19.1} ms{last:10.1} ms");
    }
}
