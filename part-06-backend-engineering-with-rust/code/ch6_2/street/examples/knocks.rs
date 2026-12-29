//! At the door, or at the window? How often does somebody have to look whether it was for him?
//!
//!     cargo run --release --example knocks

use std::time::{Duration, Instant};
use street::{Sleeper, at_the_door, everybody, nap};

/// Everybody wants to be woken up at another time, a tenth of a millisecond apart.
fn street(houses: u32) -> Vec<Sleeper<'static>> {
    let time = |house: u32| Duration::from_millis(20) + Duration::from_micros(100) * house;
    (0..houses)
        .map(|house| -> Sleeper { Box::pin(async move { nap(time(house)).await }) })
        .collect()
}

fn main() {
    println!("houses    looks, at the door    looks, at the window    the last one is up after");
    for houses in [10, 100, 1_000, 10_000] {
        let begin = Instant::now();
        let door = at_the_door(street(houses));
        let late = begin.elapsed();
        let begin = Instant::now();
        let window = everybody(street(houses));
        let early = begin.elapsed();
        println!(
            "{houses:6}{door:22}{window:24}{:12} and {:4} ms",
            late.as_millis(),
            early.as_millis()
        );
    }
}
