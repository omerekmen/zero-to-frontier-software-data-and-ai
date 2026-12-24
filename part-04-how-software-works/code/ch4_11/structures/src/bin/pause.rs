//! Twenty million things go into a vector and into a hash table. How long does one of them
//! take, and how long the slowest one?

use std::collections::HashMap;
use std::time::{Duration, Instant};
use structures::dice::Dice;

const THINGS: usize = 20_000_000;

fn measure(name: &str, mut put: impl FnMut(u64)) {
    let mut dice = Dice(1);
    let (mut longest, mut long_ones, mut all) = (Duration::ZERO, 0, Duration::ZERO);
    for _ in 0..THINGS {
        let key = dice.number();
        let begin = Instant::now();
        put(key);
        let time = begin.elapsed();
        all += time;
        longest = longest.max(time);
        long_ones += usize::from(time > Duration::from_millis(1));
    }
    let average = all.as_nanos() as f64 / THINGS as f64;
    let longest = longest.as_secs_f64() * 1e3;
    println!(
        "{name:26} average {average:6.0} ns, slowest {longest:7.1} ms, {long_ones:3} over 1 ms"
    );
}

fn main() {
    let mut list = Vec::new();
    measure("a vector", |key| list.push(key));
    drop(list);
    let mut table = HashMap::new();
    measure("a hash table", |key| _ = table.insert(key, key));
    drop(table);
    let mut table = HashMap::with_capacity(THINGS);
    measure("with room from the start", |key| _ = table.insert(key, key));
}
