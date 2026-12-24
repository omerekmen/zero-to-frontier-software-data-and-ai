//! Does clean code cost time? The month of the museum, 500 times.

use std::hint::black_box;
use std::time::Instant;

use museum::invoice::{invoice, total};
use museum::old::calc;
use museum::reading::read_rides;
use museum::units::Cents;

const NOVEMBER: &str = include_str!("../../../november.csv");

fn best(mut work: impl FnMut()) -> f64 {
    let mut best = f64::MAX;
    for _ in 0..15 {
        let start = Instant::now();
        work();
        best = best.min(start.elapsed().as_secs_f64() * 1000.0);
    }
    best
}

fn main() {
    let good = NOVEMBER.replace(".0,", ",");
    let (header, rides) = good.split_once('\n').unwrap();
    let text = format!("{header}\n{}", rides.repeat(500));
    println!("{} rides in Rust", text.lines().count() - 1);
    println!("  the old program     {:6.1} ms", best(|| drop(black_box(calc(&text)))));
    let clean = best(|| drop(black_box(invoice(&read_rides(&text).unwrap()))));
    println!("  the finished one    {clean:6.1} ms");

    let rides = read_rides(&text).unwrap();
    println!("  only the sum        {:6.2} ms", best(|| assert!(total(&rides) > Cents(0))));
    println!("bytes for an amount: {} as a u64, {} as Cents", size_of::<u64>(), size_of::<Cents>());
}
