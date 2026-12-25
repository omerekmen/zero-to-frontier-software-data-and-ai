//! Not some bills, but all of them: up to 100 euros, and up to 100 people.

use fair::{is_fair, split};
use std::time::Instant;

fn main() {
    let start = Instant::now();
    let mut bills = 0;
    for people in 1..=100 {
        for cents in 0..=10_000 {
            assert!(is_fair(&split(cents, people), cents));
            bills += 1;
        }
    }
    println!("{bills} bills, and all of them are split fairly");
    eprintln!("{:.0} ms", start.elapsed().as_secs_f64() * 1000.0);
}
