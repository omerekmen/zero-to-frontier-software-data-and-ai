//! A million numbers in four kinds of disorder, and four ways to sort them.
//! Prints nanoseconds for each number, and then how often two numbers were compared.

use std::cell::Cell;
use std::cmp::Ordering;
use std::time::Instant;
use structures::dice::Dice;
use structures::sort;

const SIZE: usize = 1_000_000;

thread_local! { static COMPARED: Cell<u64> = const { Cell::new(0) } }

/// A number that counts how often somebody compares it.
#[derive(Clone, Copy, PartialEq, Eq)]
struct Watched(u64);

impl Ord for Watched {
    fn cmp(&self, other: &Self) -> Ordering {
        COMPARED.set(COMPARED.get() + 1);
        self.0.cmp(&other.0)
    }
}

impl PartialOrd for Watched {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

type Way<T> = (&'static str, fn(&mut [T]));

fn ways<T: Ord + Copy>() -> [Way<T>; 4] {
    [
        ("merge", sort::merge),
        ("quick", sort::quick),
        ("sort", <[T]>::sort),
        ("sort_unstable", <[T]>::sort_unstable),
    ]
}

fn main() {
    let mut dice = Dice(1);
    let random: Vec<u64> = (0..SIZE).map(|_| dice.number()).collect();
    let mut sorted = random.clone();
    sorted.sort_unstable();
    let mut nearly = sorted.clone();
    for _ in 0..SIZE / 100 {
        nearly[dice.below(SIZE)] = dice.number(); // one of a hundred is new
    }
    let few = (0..SIZE).map(|_| dice.number() % 10).collect();
    let kinds = [
        ("random", random),
        ("one new of 100", nearly),
        ("sorted", sorted),
        ("ten different", few),
    ];

    let row = |name: &str, cells: Vec<String>| println!("{name:16}{}", cells.concat());
    row("nanoseconds", ways::<u64>().map(|(name, _)| format!("{name:>15}")).to_vec());
    for (name, numbers) in &kinds {
        let time = |(_, way): Way<u64>| {
            let mut numbers = numbers.clone();
            let begin = Instant::now();
            way(&mut numbers);
            assert!(numbers.is_sorted());
            format!("{:15.1}", begin.elapsed().as_secs_f64() * 1e9 / SIZE as f64)
        };
        row(name, ways().map(time).to_vec());
    }
    row("comparisons", ways::<u64>().map(|(name, _)| format!("{name:>15}")).to_vec());
    for (name, numbers) in &kinds {
        let count = |(_, way): Way<Watched>| {
            let mut numbers: Vec<_> = numbers.iter().copied().map(Watched).collect();
            COMPARED.set(0);
            way(&mut numbers);
            format!("{:15.1}", COMPARED.get() as f64 / SIZE as f64)
        };
        row(name, ways().map(count).to_vec());
    }
    let prices: Vec<u16> = (0..SIZE).map(|_| dice.below(10_000) as u16).collect();
    for (name, way) in
        [("sort_unstable", <[u16]>::sort_unstable as fn(&mut [u16])), ("counting", sort::counting)]
    {
        let mut prices = prices.clone();
        let begin = Instant::now();
        way(&mut prices);
        assert!(prices.is_sorted());
        let time = begin.elapsed().as_secs_f64() * 1e9 / SIZE as f64;
        println!("prices in cents, {name}: {time:.1} ns");
    }
    for size in [20_000, 40_000] {
        let mut numbers: Vec<_> = (0..size).map(|_| dice.number()).collect();
        let begin = Instant::now();
        sort::insertion(&mut numbers);
        println!("insertion, {size} random numbers: {:.0} ms", begin.elapsed().as_secs_f64() * 1e3);
    }
}
