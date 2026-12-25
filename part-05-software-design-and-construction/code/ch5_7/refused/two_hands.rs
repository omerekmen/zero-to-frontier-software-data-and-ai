//! Two people hold the same trip in their hands, and both want to change it.

struct Trip {
    guests: Vec<&'static str>,
}

fn main() {
    let mut trip = Trip { guests: vec!["Ana"] };
    let one = &mut trip;
    let other = &mut trip;
    one.guests.push("Carl");
    other.guests.push("Dana");
}
