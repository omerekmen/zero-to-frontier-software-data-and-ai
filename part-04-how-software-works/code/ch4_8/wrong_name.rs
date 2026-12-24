//! This must not compile: the name of a header with a space in it.

use letters::answer::Name;

const POINTS: Name = Name::new("Rides Points");

fn main() {
    let _ = POINTS;
}
