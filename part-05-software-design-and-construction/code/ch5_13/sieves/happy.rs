use lost::*;

fn main() {
    let trips = [
        Trip {
            ride: Ride(7),
            guest: Guest(1),
        },
        Trip {
            ride: Ride(8),
            guest: Guest(2),
        },
    ];
    let thing = Thing {
        ride: Ride(7),
        what: "umbrella".into(),
        found: Day(10),
        fetched: false,
    };
    assert_eq!(days_left(&thing, Day(12)), 88);
    assert_eq!(
        answer(&trips, &[thing], Ride(7), Guest(1), Day(12)),
        ["umbrella"]
    );
    assert_eq!(bring_home(1, 2000), 720);
}
