//! One exam for every shelf, whoever has built it.

use crate::needs::{Ride, Shelf};

fn ride(number: u32) -> Ride {
    Ride { number, guest: "ana".into(), driver: "ben".into(), price: 990 }
}

fn keeps<S: Shelf>(mut shelf: S, numbers: &[u32]) -> Result<bool, S::Problem> {
    for &number in numbers {
        shelf.add(ride(number))?;
    }
    let kept: Vec<u32> = shelf.rides()?.iter().map(|ride| ride.number).collect();
    Ok(kept == numbers)
}

/// Every question gets a new shelf from `make`.
pub fn exam<S: Shelf>(make: impl Fn(&str) -> S) -> Vec<(&'static str, bool)> {
    let questions: [(&str, &[u32]); 4] = [
        ("a new shelf is empty", &[]),
        ("what goes in comes out", &[4711]),
        ("the order stays", &[4712, 4711]),
        ("the same ride may come twice", &[4711, 4711]),
    ];
    questions.map(|(words, numbers)| (words, keeps(make(words), numbers).unwrap_or(false))).to_vec()
}
