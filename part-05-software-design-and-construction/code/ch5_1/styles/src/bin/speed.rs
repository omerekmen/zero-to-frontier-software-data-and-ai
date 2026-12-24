//! The same evening with a million rides. What does each style cost?

use std::hint::black_box;
use std::time::Instant;
use styles::dice::Dice;
use styles::{fatma, oscar, paula};

const RIDES: usize = 1_000_000;

/// The answer, and the best of twenty rounds in milliseconds.
fn best(question: impl Fn() -> u64) -> (u64, f64) {
    let mut best = f64::INFINITY;
    let mut cents = 0;
    for _ in 0..20 {
        let begin = Instant::now();
        cents = black_box(question());
        best = best.min(begin.elapsed().as_secs_f64() * 1000.0);
    }
    (cents, best)
}

fn main() {
    let mut dice = Dice(51);
    let rides: Vec<paula::Ride> = (0..RIDES)
        .map(|_| paula::Ride {
            airport: dice.below(3) == 0,
            km: 1 + dice.below(30) as u32,
            cancelled: dice.below(10) == 0,
        })
        .collect();
    let mut objects: Vec<Box<dyn oscar::Ride>> = Vec::with_capacity(RIDES);
    let mut values = Vec::with_capacity(RIDES);
    for &paula::Ride { airport, km, cancelled } in &rides {
        objects.push(match (airport, cancelled) {
            (false, false) => Box::new(oscar::City { km }) as Box<dyn oscar::Ride>,
            (true, false) => Box::new(oscar::Airport { km }),
            (false, true) => Box::new(oscar::Cancelled(oscar::City { km })),
            (true, true) => Box::new(oscar::Cancelled(oscar::Airport { km })),
        });
        values.push(match (airport, cancelled) {
            (_, true) => fatma::Ride::Cancelled,
            (false, false) => fatma::Ride::City { km },
            (true, false) => fatma::Ride::Airport { km },
        });
    }
    let answers = [
        ("Paula", best(|| paula::payout(black_box(&rides)))),
        ("Oscar", best(|| oscar::payout(black_box(&objects)))),
        ("Fatma", best(|| fatma::payout(black_box(&values)))),
    ];
    for (name, (cents, ms)) in answers {
        println!("{name}  {:.2} euros  {ms:.2} ms", cents as f64 / 100.0);
    }
}
