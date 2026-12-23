//! Four threads can answer 400 requests per second. For ten seconds, 500 arrive.
//! Prints how long the requests of each half second waited, with and without a limit.

use std::sync::mpsc::channel;
use std::thread::{scope, sleep};
use std::time::{Duration, Instant};
use threads::pool::Pool;

const SECONDS: usize = 30;

/// Requests per second at this moment.
fn arrivals(second: f64) -> f64 {
    if (5.0..15.0).contains(&second) { 500.0 } else { 300.0 }
}

/// For each half second: how many were sent away, and how long the others waited (in ms).
fn play(places: usize) -> Vec<(u32, Vec<f64>)> {
    let pool = Pool::new(4, places);
    let (tell, waits) = channel();
    let mut halves = vec![(0, Vec::new()); 2 * SECONDS];
    let begin = Instant::now();
    let mut next = 0.0;
    while next < SECONDS as f64 {
        sleep(Duration::from_secs_f64(next).saturating_sub(begin.elapsed()));
        let half = (2.0 * next) as usize;
        let (arrived, tell) = (Instant::now(), tell.clone());
        let taken = pool.offer(move || {
            tell.send((half, arrived.elapsed().as_secs_f64() * 1e3)).unwrap();
            sleep(Duration::from_micros(9_900)); // the work, for example in the database
        });
        halves[half].0 += u32::from(!taken);
        next += 1.0 / arrivals(next);
    }
    drop((pool, tell));
    waits.iter().for_each(|(half, wait)| halves[half].1.push(wait));
    halves
}

fn main() {
    let (without, with) = scope(|both| {
        let without = both.spawn(|| play(1_000_000));
        let with = both.spawn(|| play(20));
        (without.join().unwrap(), with.join().unwrap())
    });
    println!("second,without_limit_ms,with_limit_ms,sent_away");
    let typical = |waits: &[f64]| waits.iter().sum::<f64>() / waits.len() as f64;
    for (half, (one, other)) in without.iter().zip(&with).enumerate() {
        let second = half as f64 / 2.0;
        println!("{second},{:.0},{:.0},{}", typical(&one.1), typical(&other.1), other.0);
    }
}
