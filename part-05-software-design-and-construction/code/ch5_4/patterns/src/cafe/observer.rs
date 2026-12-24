//! Observer. Free to change: who wants to know.

use std::sync::mpsc::{Sender, channel};

/// The kitchen holds one end of every channel, and the guests hold the other ends.
fn bake(dish: &str, guests: &[(&str, Sender<String>)]) {
    for (guest, buzzer) in guests {
        // An error only means that the guest has already left.
        let _ = buzzer.send(format!("{guest} hears: the {dish} is ready"));
    }
}

pub fn show() -> Vec<String> {
    let (to_ana, ana) = channel();
    let (to_ben, ben) = channel();
    bake("pizza", &[("ana", to_ana), ("ben", to_ben)]);
    ana.iter().chain(ben.iter()).collect()
}
