//! Interpreter. Free to change: the sentences of a small language.

enum Sentence {
    Dish(u32),
    Times(u32, Box<Sentence>),
    Plus(Box<Sentence>, Box<Sentence>),
}

use Sentence::{Dish, Plus, Times};

impl Sentence {
    fn cents(&self) -> Option<u32> {
        match self {
            Dish(14) => Some(750),
            Dish(7) => Some(850),
            Dish(_) => None,
            Times(times, right) => Some(times * right.cents()?),
            Plus(left, right) => Some(left.cents()? + right.cents()?),
        }
    }
}

pub fn show() -> Vec<String> {
    let slip = Plus(Box::new(Times(2, Box::new(Dish(14)))), Box::new(Dish(7)));
    let cents = slip.cents().map_or(0.0, |cents| f64::from(cents) / 100.0);
    vec![format!("2 x 14 + 7 costs {cents:.2} euros")]
}
