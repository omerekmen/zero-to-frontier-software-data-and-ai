//! The same rides, counted twice: in random order, and sorted. The processor guesses at every `if`.

use std::hint::black_box;
use std::time::Instant;

/// How many rides cost more than `limit`? `black_box` keeps the `if` in the machine code.
fn expensive(cents: &[u32], limit: u32) -> u32 {
    let mut count = 0;
    for &c in cents {
        if c > limit {
            count = black_box(count + 1);
        }
    }
    count
}

fn time(name: &str, cents: &[u32]) {
    let mut rounds = Vec::new();
    let mut count = 0;
    for _ in 0..15 {
        let start = Instant::now();
        count = expensive(black_box(cents), 1000);
        rounds.push(start.elapsed().as_nanos() as f64 / cents.len() as f64);
    }
    rounds.sort_by(f64::total_cmp);
    println!("{name:14}{:6.2} ns for each ride, {count} expensive ones", rounds[7]);
}

fn main() {
    let mut dice = 42_u64;
    let mut cents: Vec<u32> = (0..10_000_000)
        .map(|_| {
            dice ^= dice << 13;
            dice ^= dice >> 7;
            dice ^= dice << 17;
            (dice % 2000) as u32
        })
        .collect();
    time("random order", &cents);
    cents.sort_unstable();
    time("sorted", &cents);
}
