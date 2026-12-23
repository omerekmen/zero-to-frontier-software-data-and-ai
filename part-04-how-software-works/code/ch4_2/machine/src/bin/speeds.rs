//! The same price, computed in three ways. How long does one price take?

use machine::{Order, Tree, compile, parse, run, walk, words};
use std::hint::black_box;
use std::time::Instant;

/// The formula in Rust: here the compiler of Rust has done all the work.
#[inline(never)]
fn native(km: i64) -> i64 {
    325 + 95 * km
}

/// Computes many prices, and returns the nanoseconds for one of them (the median of 15 rounds).
fn time(prices: i64, price: impl Fn(i64) -> i64) -> f64 {
    let mut rounds: Vec<f64> = (0..15)
        .map(|_| {
            let start = Instant::now();
            for km in 0..prices {
                black_box(price(black_box(km)));
            }
            start.elapsed().as_nanos() as f64 / prices as f64
        })
        .collect();
    rounds.sort_by(f64::total_cmp);
    rounds[7]
}

fn main() {
    let text = "325 + 95 * km";
    let tree: Tree = parse(&words(text)).unwrap();
    let orders: Vec<Order> = compile(text).unwrap();
    let ways: [(&str, &dyn Fn(i64) -> i64); 3] = [
        ("walk through the tree", &|km| walk(&tree, km)),
        ("orders for a small machine", &|km| run(&orders, km)),
        ("machine code", &native),
    ];
    // With arguments, one way computes a given number of prices, so that count.sh can count.
    let arguments: Vec<String> = std::env::args().skip(1).collect();
    if let [way, prices] = &arguments[..] {
        let price = ways[way.parse::<usize>().unwrap()].1;
        (0..prices.parse().unwrap()).for_each(|km| _ = black_box(price(black_box(km))));
        return;
    }
    let build = if cfg!(debug_assertions) { "debug" } else { "release" };
    for (name, price) in ways {
        println!("{build:8} {name:28}{:8.2} ns", time(1_000_000, price));
    }
}
