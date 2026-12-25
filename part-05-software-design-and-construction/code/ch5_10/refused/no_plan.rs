//! A telephone that believes it knows all the states.

use rides_api::State;

fn line(state: State) -> &'static str {
    match state {
        State::Waiting => "We are looking for a car",
        State::OnTheWay => "Your car is coming",
        State::Arrived => "Thank you",
        State::Cancelled => "See you next time",
    }
}

fn main() {
    println!("{}", line(State::Waiting));
}
