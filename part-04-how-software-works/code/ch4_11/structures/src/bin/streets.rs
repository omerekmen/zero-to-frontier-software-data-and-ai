//! A wave runs through a city with four million crossings. Then all crossings get new numbers,
//! drawn by lot. It is still the same city, but neighbours no longer lie side by side.

use std::time::Instant;
use structures::dice::Dice;
use structures::graph::{City, NOWHERE};

const SIDE: u32 = 2_000;

fn measure(name: &str, city: &City, start: u32) -> usize {
    let begin = Instant::now();
    let distances = city.distances(start);
    let time = begin.elapsed().as_secs_f64() * 1e3;
    let reached = distances.iter().filter(|&&steps| steps != NOWHERE).count();
    let farthest = distances.iter().filter(|&&steps| steps != NOWHERE).max().unwrap();
    println!(
        "{name:22}{reached:10} crossings, the farthest {farthest} streets away, {time:5.0} ms"
    );
    reached
}

fn main() {
    let mut dice = Dice(1);
    let city = City::chessboard(SIDE, SIDE, 20, &mut dice);
    let reached = measure("neighbours in order", &city, 0);

    let mut names: Vec<u32> = (0..SIDE * SIDE).collect();
    dice.shuffle(&mut names);
    let mut streets = Vec::new();
    for here in 0..SIDE * SIDE {
        for &there in city.streets(here) {
            if here < there {
                streets.push((names[here as usize], names[there as usize]));
            }
        }
    }
    let shuffled = City::new(names.len(), &streets);
    assert_eq!(measure("numbers drawn by lot", &shuffled, names[0]), reached);
}
