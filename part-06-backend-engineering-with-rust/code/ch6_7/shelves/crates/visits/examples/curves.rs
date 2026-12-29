//! A hundred cars tell us every ten seconds how they are. How much paper does this need?
//!
//!     cargo run --release --example curves

use std::error::Error;
use times::{Strip, Whole};
use visits::{Dice, each, middle};

const CARS: usize = 100;
const POINTS: usize = 8_640; // a whole day

/// What a car says in one day: the moment, and the value in tenths.
type Day = Vec<(i64, i64)>;

/// One of them comes a second too late from time to time. The network is not always quick.
fn day(dice: &mut Dice, mut value: impl FnMut(&mut Dice, usize) -> i64) -> Day {
    let midnight = 1_798_588_800;
    let late = |dice: &mut Dice| i64::from(dice.below(20) == 0);
    (0..POINTS).map(|n| (midnight + 10 * n as i64 + late(dice), value(dice, n))).collect()
}

fn main() -> Result<(), Box<dyn Error>> {
    let mut dice = Dice(67);
    let mut curves: Vec<(&str, Vec<Day>)> = Vec::new();
    // The battery goes down by half a percent every few minutes.
    curves.push((
        "battery, %",
        (0..CARS).map(|_| day(&mut dice, |_, n| 1_000 - 5 * (n / 45) as i64)).collect(),
    ));
    let warm = |dice: &mut Dice| {
        let mut now = 180 + dice.below(60) as i64;
        day(dice, move |dice, _| {
            now += [1, -1, 0, 0, 0, 0, 0, 0][dice.below(8) as usize];
            now
        })
    };
    curves.push(("warmth, °C", (0..CARS).map(|_| warm(&mut dice)).collect()));
    let quick = |dice: &mut Dice| {
        let mut now = 300;
        day(dice, move |dice, _| {
            now = (now + dice.below(81) as i64 - 40).clamp(0, 1_200);
            now
        })
    };
    curves.push(("speed, km/h", (0..CARS).map(|_| quick(&mut dice)).collect()));

    println!("Bytes for one point: a moment, and a value such as 21.3");
    println!();
    println!(
        "{:14}{:>8}{:>10}{:>16}{:>18}",
        "", "plain", "as text", "as in Gorilla", "in whole tenths"
    );
    let points = CARS * POINTS;
    for (name, days) in &curves {
        let text: usize = days
            .iter()
            .flatten()
            .map(|(at, value)| format!("{at},{}\n", tenths(*value)).len())
            .sum();
        let strips: Vec<Strip> = days.iter().map(strip).collect();
        let whole: Vec<Whole> = days.iter().map(whole).collect();
        let right = strips.iter().zip(days).all(|(strip, day)| {
            strip.iter().eq(day.iter().map(|(at, value)| (*at, tenths(*value))))
        });
        let right = right
            && whole.iter().zip(days).all(|(strip, day)| strip.iter().eq(day.iter().copied()));
        assert!(right, "what comes back is not what went in");
        let of = |bytes: usize| bytes as f64 / points as f64;
        let (gorilla, tenth) =
            (strips.iter().map(Strip::bytes).sum(), whole.iter().map(Whole::bytes).sum());
        println!("{name:14}{:>8}{:>10.1}{:>16.2}{:>18.2}", 16, of(text), of(gorilla), of(tenth));
    }

    let (_, days) = &curves[1];
    let write =
        middle(11, || drop(std::hint::black_box(days.iter().map(strip).collect::<Vec<_>>())));
    let strips: Vec<Strip> = days.iter().map(strip).collect();
    let mut sum = 0.0;
    let read =
        middle(11, || sum = strips.iter().flat_map(Strip::iter).map(|(_, value)| value).sum());
    println!();
    println!(
        "To write a point takes {:.0} nanoseconds, and to read it {:.0}.",
        1e3 * each(write, points),
        1e3 * each(read, points)
    );
    println!("The middle of all {points} points: {:.1} °C", sum / points as f64);
    Ok(())
}

fn tenths(value: i64) -> f64 {
    value as f64 / 10.0
}

fn strip(day: &Day) -> Strip {
    let mut strip = Strip::default();
    day.iter().for_each(|(at, value)| strip.push(*at, tenths(*value)));
    strip
}

fn whole(day: &Day) -> Whole {
    let mut strip = Whole::default();
    day.iter().for_each(|(at, value)| strip.push(*at, *value));
    strip
}
