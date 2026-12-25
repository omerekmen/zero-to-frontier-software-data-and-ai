//! Plays all nights, and says how many are the same as in the cellar.

use night::{answer, nights};
use std::time::Instant;

fn main() {
    let start = Instant::now();
    let same = nights()
        .filter(|n| {
            let (bank, debts) = answer(n.rides, n.sunday);
            (bank.as_str(), debts.as_str()) == (n.bank, n.debts)
        })
        .count();
    let time = start.elapsed();
    println!("{same} of {} nights are the same", nights().count());
    eprintln!("{:.2} ms", time.as_secs_f64() * 1000.0);
}
