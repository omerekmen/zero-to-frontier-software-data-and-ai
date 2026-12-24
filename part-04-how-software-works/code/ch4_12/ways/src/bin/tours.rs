//! The best tour, and a good one. How long does it take, and what do we lose?

use std::time::Instant;
use ways::dice::Dice;
use ways::tour::{Map, always_the_nearest, every_order, improve, network, with_memory};

fn time<T>(work: impl FnOnce() -> T) -> (T, f64) {
    let begin = Instant::now();
    let result = work();
    (result, begin.elapsed().as_secs_f64() * 1e3)
}

fn main() {
    let mut dice = Dice(1);
    println!("people     every order    turn around early    with a memory");
    for people in [8, 10, 12, 14, 16, 18, 20] {
        let map = Map::new(people, &mut dice);
        let (right, memory) = time(|| with_memory(&map));
        let slow = |early, most| {
            (people <= most).then(|| time(|| assert_eq!(every_order(&map, early), right)).1)
        };
        let show = |time: Option<f64>| time.map_or("–".into(), |ms| format!("{ms:.1} ms"));
        let (all, early) = (slow(false, 12), slow(true, 14));
        println!("{people:6}{:>16}{:>21}{:>17}", show(all), show(early), show(Some(memory)));
    }

    println!("\n1,000 cities with 12 people:   longer than the best   perfect");
    let (mut longer, mut perfect) = ([0.0; 2], [0; 2]);
    for _ in 0..1_000 {
        let map = Map::new(12, &mut dice);
        let right = with_memory(&map);
        let mut tour = always_the_nearest(&map);
        for step in 0..2 {
            longer[step] += f64::from(map.length(&tour)) / f64::from(right) - 1.0;
            perfect[step] += u32::from(map.length(&tour) == right);
            improve(&map, &mut tour);
        }
    }
    for (step, name) in ["always the nearest", "and then improved"].iter().enumerate() {
        let (longer, perfect) = (longer[step] / 10.0, f64::from(perfect[step]) / 10.0);
        println!("{name:34}{longer:14.1} %{perfect:12.1} %");
    }

    println!("\npeople   the nearest        improved        no tour is below");
    for people in [1_000, 4_000] {
        let map = Map::new(people, &mut dice);
        let (mut tour, first) = time(|| always_the_nearest(&map));
        let before = map.length(&tour) / 1_000;
        let ((), second) = time(|| improve(&map, &mut tour));
        let (after, least) = (map.length(&tour) / 1_000, network(&map) / 1_000);
        println!("{people:6}{before:6} km {first:4.0} ms{after:7} km{second:6.0} ms{least:14} km");
    }
}
