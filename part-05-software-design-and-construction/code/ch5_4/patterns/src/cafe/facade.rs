//! Facade. Free to change: everything behind one door.

/// Only `lunch` is public. Nobody else sees who works behind the door.
mod waiter {
    fn cook(dish: &str) -> String {
        format!("kitchen: {dish}")
    }

    fn pour(drink: &str) -> String {
        format!("bar: {drink}")
    }

    fn charge(cents: u32) -> String {
        format!("till: {:.2} euros", f64::from(cents) / 100.0)
    }

    pub fn lunch() -> Vec<String> {
        vec![cook("soup"), pour("water"), charge(750)]
    }
}

pub fn show() -> Vec<String> {
    waiter::lunch()
}
