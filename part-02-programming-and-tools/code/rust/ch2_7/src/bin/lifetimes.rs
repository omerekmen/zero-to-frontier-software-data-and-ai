//! Chapter 2.7: lifetimes, and zero-copy parsing with borrowed string slices.

use std::fs;
use std::hint::black_box;
use std::time::Instant;

/// The returned slice borrows from one of the inputs, so it lives as long as both do.
fn longest<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}

/// A view of one CSV line: it holds slices of the line, never copies.
struct Fields<'a> {
    city: &'a str,
    fare: &'a str,
}

impl<'a> Fields<'a> {
    fn parse(line: &'a str) -> Option<Fields<'a>> {
        let mut it = line.split(',');
        let city = it.nth(1)?;
        let fare = it.nth(3)?; // skips start, distance and duration
        Some(Fields { city, fare })
    }
}

fn best_ms(mut f: impl FnMut() -> usize) -> (f64, usize) {
    let mut out = 0;
    let best = (0..3)
        .map(|_| {
            let t0 = Instant::now();
            out = black_box(f());
            t0.elapsed().as_secs_f64() * 1000.0
        })
        .fold(f64::INFINITY, f64::min);
    (best, out)
}

fn main() -> std::io::Result<()> {
    // 1. A function whose result borrows from its arguments
    let a = String::from("Valencia");
    let winner = longest(&a, "Faro");
    println!("1. longest name: {winner}");

    // 2. A struct that borrows: it cannot outlive the line it points into
    let text = fs::read_to_string("../../python/data/rides.csv")?;
    let first = text.lines().nth(1).unwrap_or_default();
    if let Some(f) = Fields::parse(first) {
        println!(
            "2. first ride: city {}, fare {} (both slices of the line)",
            f.city, f.fare
        );
    }

    // 3. The cost of copying: three ways to split a million lines
    let lines: Vec<&str> = text.lines().skip(1).collect();
    let (owned, n1) = best_ms(|| {
        lines
            .iter()
            .map(|l| {
                l.split(',')
                    .map(String::from)
                    .collect::<Vec<String>>()
                    .len()
            })
            .sum()
    });
    let (borrowed, n2) = best_ms(|| {
        lines
            .iter()
            .map(|l| l.split(',').collect::<Vec<&str>>().len())
            .sum()
    });
    let (lazy, n3) = best_ms(|| lines.iter().map(|l| l.split(',').count()).sum());
    println!("3. fields counted: {n1}, {n2}, {n3}");
    println!("   Vec<String> {owned:.0} ms | Vec<&str> {borrowed:.0} ms | no Vec {lazy:.0} ms");
    Ok(())
}
