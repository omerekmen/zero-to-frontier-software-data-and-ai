//! Exercise 13: what happens if the search believes that the rest of the way is longer than
//! it can really be?

use ways::city::City;
use ways::dice::Dice;
use ways::search::{Landmarks, search};

fn main() {
    let mut dice = Dice(1);
    let city = City::new(1_000, 1_000, &mut dice);
    let landmarks = Landmarks::new(&city);
    let mut place = || dice.below(city.len()) as u32;
    let questions: Vec<_> = (0..100).map(|_| (place(), place())).collect();
    println!("the rest times      looks    too long    the worst");
    for percent in [100, 110, 150, 200] {
        let (mut looks, mut sum, mut worst, mut ways) = (0, 0.0, 0.0_f64, 0.0);
        for &(start, goal) in &questions {
            let right = search(&city, start, goal, |here| landmarks.at_least(here, goal));
            let hasty = search(&city, start, goal, |here| {
                (u64::from(landmarks.at_least(here, goal)) * percent / 100).min(1 << 31) as u32
            });
            if let (Some(right), Some(hasty)) = (right, hasty) {
                let longer = f64::from(hasty.seconds) / f64::from(right.seconds) - 1.0;
                (looks, sum) = (looks + hasty.looked_at.len(), sum + longer);
                (worst, ways) = (worst.max(longer), ways + 1.0);
            }
        }
        let (mean, worst) = (100.0 * sum / ways, 100.0 * worst);
        println!("{:14}{:11}{mean:10.1} %{worst:11.1} %", percent as f64 / 100.0, looks / 100);
    }
}
