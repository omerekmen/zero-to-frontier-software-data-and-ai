//! `cargo run --release` lets ten thousand people touch their own phone, and a million strangers.

use finger::{Dice, Map, finger, touch};
use std::thread;

const PEOPLE: u64 = 10_000;
const STRANGERS: u64 = 100; // for each phone
const MOST: usize = 40;
/// From so many points on, the phone believes it.
const NEEDED: usize = 9;

/// How many points fit, for the owners and for the strangers?
fn play(first: u64, step: usize) -> [[u64; MOST]; 2] {
    let mut fit = [[0; MOST]; 2];
    for person in (first..PEOPLE).step_by(step) {
        let mut dice = Dice(person << 32);
        let mine = finger(&mut dice);
        let map = Map::of(&mine, &mut dice);
        fit[0][map.compare(&touch(&mine, &mut dice))] += 1;
        for _ in 0..STRANGERS {
            fit[1][map.compare(&touch(&finger(&mut dice), &mut dice))] += 1;
        }
    }
    fit
}

fn main() {
    let cores = thread::available_parallelism().map_or(1, usize::from);
    let fit = thread::scope(|scope| {
        let parts: Vec<_> =
            (0..cores).map(|first| scope.spawn(move || play(first as u64, cores))).collect();
        parts.into_iter().map(|part| part.join().unwrap_or([[0; MOST]; 2])).fold(
            [[0; MOST]; 2],
            |mut all, part| {
                for (all, part) in all.iter_mut().flatten().zip(part.iter().flatten()) {
                    *all += part;
                }
                all
            },
        )
    });
    let all = [PEOPLE as f64, (PEOPLE * STRANGERS) as f64];
    println!("{:>6}{:>12}{:>12}{:>20}{:>20}", "so many", "its", "", "the owner has", "strangers");
    println!(
        "{:>6}{:>12}{:>12}{:>20}{:>20}",
        "fit", "owner", "a stranger", "to try again", "who get in"
    );
    for at_least in 0..20 {
        let too_few: u64 = fit[0][..at_least].iter().sum();
        let enough: u64 = fit[1][at_least..].iter().sum();
        let enough =
            if enough == 0 { "none".into() } else { format!("1 in {:.0}", all[1] / enough as f64) };
        let again = format!("{:.1} of 100", 100.0 * too_few as f64 / all[0]);
        println!(
            "{at_least:>6}{:>13}{:>12}{again:>20}{enough:>20}",
            fit[0][at_least], fit[1][at_least]
        );
    }
    let wrong = fit[1][NEEDED..].iter().sum::<u64>() as f64 / all[1];
    println!(
        "\n{NEEDED} points are enough. We look for a stranger among so many people. He is one of them:"
    );
    for people in [1, 10, 100, 1_000, 10_000, 100_000] {
        let taken = 100.0 * (1.0 - (1.0 - wrong).powi(people));
        println!("{people:>10}{taken:>10.3} of 100 times");
    }
}
