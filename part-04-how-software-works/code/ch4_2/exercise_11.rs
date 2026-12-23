//! A measurement that measures nothing, and its repair.

use std::hint::black_box;
use std::time::Instant;

fn main() {
    let start = Instant::now();
    for km in 0..1_000_000_000_u64 {
        let _price = 325 + 95 * km;
    }
    println!("{:?}", start.elapsed());

    let start = Instant::now();
    for km in 0..1_000_000_000_u64 {
        black_box(325 + 95 * black_box(km));
    }
    println!("{:?}", start.elapsed());
}
