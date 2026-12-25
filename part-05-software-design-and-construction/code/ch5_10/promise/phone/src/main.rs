//! The telephone of Ana. It was built two years ago, and Rides has not stood still.

use rides_api::{Broken, Ride, State};

fn line(ride: &Ride) -> String {
    let words = match ride.state {
        Ok(State::Waiting) => "We are looking for a car",
        Ok(State::OnTheWay) => "Your car is coming",
        Ok(State::Arrived) => "Thank you",
        Ok(State::Cancelled) => "See you next time",
        _ => "Your ride goes on", // a state from tomorrow
    };
    let (euros, cents) = (ride.cents / 100, ride.cents % 100);
    format!("{words}, {euros}.{cents:02} EUR")
}

fn main() -> Result<(), Broken> {
    let then = [0x08, 17, 0x10, 1, 0x18, 0x8d, 0x04];
    println!("the door two years ago:  {}", line(&Ride::read(&then)?));
    // today, there is a state number 7, and a new field with the name of the driver
    let now = [
        0x08, 17, 0x10, 7, 0x18, 0x8d, 0x04, 0x22, 3, b'B', b'e', b'n',
    ];
    println!("the door today:          {}", line(&Ride::read(&now)?));
    Ok(())
}
