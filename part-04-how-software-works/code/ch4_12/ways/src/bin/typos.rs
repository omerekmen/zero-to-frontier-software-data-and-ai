//! How long does it take to compare a word with ten thousand and with a million streets?

use std::time::Instant;
use ways::dice::Dice;
use ways::typo::nearest;

const PARTS: [&str; 17] = [
    "al", "bra", "ca", "do", "es", "fi", "gra", "lu", "ma", "no", "pe", "ri", "sa", "to", "val",
    "ze", "çu",
];

fn main() {
    let mut dice = Dice(1);
    for number in [10_000, 1_000_000] {
        let streets: Vec<Vec<char>> = (0..number)
            .map(|_| {
                let kind = ["Rua ", "Avenida ", "Largo ", "Travessa "][dice.below(4)];
                let name: String = (0..4).map(|_| PARTS[dice.below(PARTS.len())]).collect();
                (kind.to_owned() + &name).chars().collect()
            })
            .collect();
        let begin = Instant::now();
        let found = nearest("Rua agosta", &streets);
        let time = begin.elapsed().as_secs_f64() * 1e3;
        let name: String =
            found.map(|(_, place)| streets[place].iter().collect()).unwrap_or_default();
        println!("{number:9} streets{time:8.1} ms, the nearest one: {name}");
    }
}
