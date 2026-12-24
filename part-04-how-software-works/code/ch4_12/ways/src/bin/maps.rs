//! Draws at which crossings of a smaller city the four searches look: # is a look.

use ways::city::City;
use ways::dice::Dice;
use ways::search::{Landmarks, both_sides, search};

const WIDTH: u32 = 120;
const HEIGHT: u32 = 60;

fn main() {
    let city = City::new(WIDTH, HEIGHT, &mut Dice(7));
    let landmarks = Landmarks::new(&city);
    let (start, goal) = (32 * WIDTH + 47, 28 * WIDTH + 73);
    for (name, found) in [
        ("Dijkstra", search(&city, start, goal, |_| 0)),
        ("from both sides", both_sides(&city, start, goal)),
        ("A*, with the distance", search(&city, start, goal, |here| city.at_least(here, goal))),
        ("A*, with landmarks", search(&city, start, goal, |here| landmarks.at_least(here, goal))),
    ] {
        let Some(found) = found else { return println!("no way leads there") };
        println!("{name}: {} seconds, {} looks", found.seconds, found.looked_at.len());
        for y in 0..HEIGHT {
            let row = (0..WIDTH).map(|x| match y * WIDTH + x {
                place if place == start => 'B',
                place if place == goal => 'A',
                place if found.looked_at.contains(&place) => '#',
                _ => '.',
            });
            println!("{}", row.collect::<String>());
        }
    }
}
