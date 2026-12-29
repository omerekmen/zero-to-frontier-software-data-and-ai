//! Somebody asks for a key that does not exist. How often does he read a block for nothing?
//!
//!     cargo run --release --example useless
//!
//! Five runs, and each one is five times as long as the one before. All filters together may need ten
//! bits for each key. Is it best to give the same to every run?

use sorted::{Plan, Sorted};
use std::error::Error;
use visits::{Dice, Folder};

const RUNS: [usize; 5] = [5_000_000, 1_000_000, 200_000, 40_000, 8_000];
const BITS: f64 = 10.0;
const VISITS: u64 = 1_000_000;

fn main() -> Result<(), Box<dyn Error>> {
    let folder = Folder::new("useless")?;
    let mut shelf = Sorted::new(
        folder.path().to_owned(),
        Plan { room: usize::MAX, runs: usize::MAX, bits: 0.0 },
    )?;
    let mut dice = Dice(67);
    for entries in RUNS {
        for _ in 0..entries {
            shelf.put(&dice.below(u64::MAX).to_be_bytes(), b"")?;
        }
        shelf.flush()?;
    }

    // How often is a filter wrong that has so many bits for each key? And how many bits for so often?
    let square = std::f64::consts::LN_2.powi(2);
    let wrong = |bits: f64| (-bits * square).exp();
    let bits = |wrong: f64| -wrong.ln() / square;

    // The best plan: a run that is five times as long may be wrong five times as often.
    let all: usize = RUNS.iter().sum();
    let part = |entries: usize| entries as f64 / RUNS[0] as f64;
    let middle: f64 = RUNS.iter().map(|n| *n as f64 / all as f64 * part(*n).ln()).sum();
    let longest = (-BITS * square - middle).exp();
    let best = |entries: usize| bits(longest * part(entries));

    println!("{:12}{:>14}{:>14}", "keys", "the same", "the best plan");
    for entries in RUNS {
        println!("{entries:<12}{:>9.2} bits{:>9.2} bits", BITS, best(entries));
    }
    let bytes =
        |plan: &dyn Fn(usize) -> f64| RUNS.iter().map(|n| *n as f64 * plan(*n)).sum::<f64>() / 8e6;
    println!("{:12}{:>11.2} MB{:>11.2} MB", "together", bytes(&|_| BITS), bytes(&best));
    println!();
    println!("blocks that were read for nothing, for each question");
    let expected = |plan: &dyn Fn(usize) -> f64| RUNS.iter().map(|n| wrong(plan(*n))).sum::<f64>();
    println!("{:12}{:>14.4}{:>14.4}", "calculated", expected(&|_| BITS), expected(&best));
    let same = visit(&mut shelf, |_| BITS, VISITS, &mut dice)?;
    println!("{:12}{same:>14.4}{:>14.4}", "counted", visit(&mut shelf, best, VISITS, &mut dice)?);
    println!("{:12}{:>14.4}", "no filter", visit(&mut shelf, |_| 0.0, VISITS / 100, &mut dice)?);
    Ok(())
}

/// Asks for keys that nobody has ever put there.
fn visit(
    shelf: &mut Sorted,
    plan: impl Fn(usize) -> f64,
    visits: u64,
    dice: &mut Dice,
) -> Result<f64, Box<dyn Error>> {
    shelf.filters(plan)?;
    let before = shelf.costs().useless.get();
    for _ in 0..visits {
        assert!(shelf.get(&dice.below(u64::MAX).to_be_bytes())?.is_none());
    }
    Ok((shelf.costs().useless.get() - before) as f64 / visits as f64)
}
