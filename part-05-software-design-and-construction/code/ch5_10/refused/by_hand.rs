//! Somebody builds a ride by hand, with all the fields that he knows.

use rides_api::{Ride, State};

fn main() {
    let ride = Ride {
        number: 17,
        state: Ok(State::Waiting),
        cents: 525,
    };
    println!("{ride:?}");
}
