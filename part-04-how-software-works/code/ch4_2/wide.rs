//! The highest of 8,000 prices. Built twice: for every x86-64 processor, and for this one only.

use std::hint::black_box;
use std::time::Instant;

fn dearest(cents: &[u32]) -> u32 {
    let mut best = 0;
    for &c in cents {
        if c > best {
            best = c;
        }
    }
    best
}

fn main() {
    let cents: Vec<u32> = (0..8_000).map(|i| 325 + i * 7919 % 9500).collect();
    let mut times = Vec::new();
    for _ in 0..21 {
        let start = Instant::now();
        for _ in 0..10_000 {
            black_box(dearest(black_box(&cents)));
        }
        times.push(start.elapsed().as_nanos() as f64 / 80_000_000.0);
    }
    times.sort_by(f64::total_cmp);
    println!("{:.3} ns for each price, the highest is {}", times[10], dearest(&cents));
}
