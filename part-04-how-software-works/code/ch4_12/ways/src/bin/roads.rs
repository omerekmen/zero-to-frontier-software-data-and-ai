//! A city with a million crossings, and a hundred people who all want to go somewhere.
//! How many crossings must the search look at, and how long does it take?

use std::time::Instant;
use ways::city::City;
use ways::dice::Dice;
use ways::search::{Found, Landmarks, both_sides, search};

const QUESTIONS: usize = 100;

fn main() {
    let mut dice = Dice(1);
    let city = City::new(1_000, 1_000, &mut dice);
    let begin = Instant::now();
    let landmarks = Landmarks::new(&city);
    println!("sixteen landmarks: {:.1} s of preparation", begin.elapsed().as_secs_f64());
    let mut place = || dice.below(city.len()) as u32;
    let questions: Vec<_> = (0..QUESTIONS).map(|_| (place(), place())).collect();

    let ask = |name: &str, solve: &dyn Fn(u32, u32) -> Option<Found>| {
        let begin = Instant::now();
        let found: Vec<_> = questions.iter().map(|(a, b)| solve(*a, *b)).collect();
        let time = begin.elapsed().as_secs_f64() * 1e3 / QUESTIONS as f64;
        let all: usize = found.iter().flatten().map(|way| way.looked_at.len()).sum();
        let looked_at = all / QUESTIONS;
        println!("{name:22}{looked_at:10} crossings{time:8.1} ms");
        found.iter().map(|way| way.as_ref().map(|way| way.seconds)).collect::<Vec<_>>()
    };
    let right = ask("Dijkstra", &|a, b| search(&city, a, b, |_| 0));
    let others = [
        ask("from both sides", &|a, b| both_sides(&city, a, b)),
        ask("A*, with the distance", &|a, b| search(&city, a, b, |here| city.at_least(here, b))),
        ask("A*, with landmarks", &|a, b| search(&city, a, b, |here| landmarks.at_least(here, b))),
    ];
    assert!(others.iter().all(|seconds| *seconds == right));
}
