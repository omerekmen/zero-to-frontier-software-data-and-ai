//! Exercise 11: a taximeter without a struct. Exercise 12: a new question for old kinds.

use styles::oscar::{Airport, City};

fn new_meter() -> impl FnMut(u32) -> u32 {
    let mut cents = 325;
    move |km| {
        cents += 95 * km;
        cents
    }
}

/// In grams. The file with the two kinds has not changed for this.
trait Co2 {
    fn co2(&self) -> u32;
}

impl Co2 for City {
    fn co2(&self) -> u32 {
        160 * self.km
    }
}

impl Co2 for Airport {
    fn co2(&self) -> u32 {
        120 * self.km
    }
}

fn main() {
    let mut drive = new_meter();
    println!("11. {} {}", drive(2), drive(1));
    println!("12. {} {}", City { km: 5 }.co2(), Airport { km: 12 }.co2());
}
