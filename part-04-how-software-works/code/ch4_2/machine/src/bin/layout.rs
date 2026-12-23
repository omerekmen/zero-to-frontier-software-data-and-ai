//! How data lies in memory, and what that costs.

use std::collections::LinkedList;
use std::hint::black_box;
use std::mem::size_of;
use std::time::Instant;

#[allow(dead_code)]
struct Small {
    paid: bool,
    cents: u64,
    city: u8,
}

#[allow(dead_code)]
#[repr(C)] // in the order in which it is written, as the language C does it
struct SmallInOrder {
    paid: bool,
    cents: u64,
    city: u8,
}

/// Everything about one ride: 64 bytes.
#[derive(Clone)]
#[allow(dead_code)]
struct Ride {
    cents: u64,
    from: [f64; 2],
    to: [f64; 2],
    driver: u64,
    rider: u64,
    start: u64,
}

fn time(name: &str, rides: usize, sum: impl Fn() -> u64) {
    let mut rounds = Vec::new();
    let mut total = 0;
    for _ in 0..11 {
        let start = Instant::now();
        total = black_box(sum());
        rounds.push(start.elapsed().as_nanos() as f64 / rides as f64);
    }
    rounds.sort_by(f64::total_cmp);
    println!("{name:34}{:7.2} ns for each ride, sum {total}", rounds[5]);
}

fn main() {
    println!("bool {}, u8 {}, u64 {}", size_of::<bool>(), size_of::<u8>(), size_of::<u64>());
    println!("Small: {} bytes", size_of::<Small>());
    println!("SmallInOrder: {} bytes", size_of::<SmallInOrder>());
    println!(
        "Box<u64>: {}, Option<Box<u64>>: {}",
        size_of::<Box<u64>>(),
        size_of::<Option<Box<u64>>>()
    );
    println!("String: {}, Ride: {}", size_of::<String>(), size_of::<Ride>());

    const RIDES: usize = 4_000_000;
    let ride = |i: usize| Ride {
        cents: 325 + (i % 100) as u64 * 95,
        from: [0.0; 2],
        to: [1.0; 2],
        driver: 0,
        rider: 0,
        start: 0,
    };
    let rides: Vec<Ride> = (0..RIDES).map(ride).collect();
    let column: Vec<u64> = rides.iter().map(|r| r.cents).collect();
    let mut boxes: Vec<Box<Ride>> = rides.iter().cloned().map(Box::new).collect();
    let list: LinkedList<u64> = column.iter().copied().collect();
    time("only the prices, one by one", RIDES, || column.iter().sum());
    time("a linked list of prices", RIDES, || list.iter().sum());
    time("whole rides, one by one", RIDES, || rides.iter().map(|r| r.cents).sum());
    let mut dice = 42_u64;
    for i in (1..RIDES).rev() {
        dice ^= dice << 13;
        dice ^= dice >> 7;
        dice ^= dice << 17;
        boxes.swap(i, (dice % (i as u64 + 1)) as usize);
    }
    time("whole rides, somewhere in memory", RIDES, || boxes.iter().map(|r| r.cents).sum());
}
