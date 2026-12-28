use lost::*;

fn main() {
    let trips = [(7, 1), (8, 2), (9, 1)].map(|(r, g)| Trip {
        ride: Ride(r),
        guest: Guest(g),
    });
    let things = [
        (7, "umbrella", 10, false),
        (7, "hat", 11, true),
        (8, "phone", 10, false),
    ]
    .map(|(r, w, d, f)| Thing {
        ride: Ride(r),
        what: w.into(),
        found: Day(d),
        fetched: f,
    });
    let ask = |ride, guest, day| answer(&trips, &things, Ride(ride), Guest(guest), Day(day));
    let nothing: [&str; 0] = [];
    assert_eq!(ask(7, 1, 12), ["umbrella"]);
    assert_eq!(ask(8, 1, 12), nothing); // the ride of somebody else
    assert_eq!(ask(9, 1, 12), nothing); // nothing was found
    assert_eq!(ask(7, 1, 99), ["umbrella"]); // the last day
    assert_eq!(ask(7, 1, 100), nothing); // one day too late
    assert_eq!(days_left(&things[0], Day(12)), 88);
    assert_eq!(days_left(&things[0], Day(200)), 0);
    assert_eq!(bring_home(1, 2000), 720);
    assert_eq!(bring_home(3, 2000), 720);
    assert_eq!(bring_home(4, 2000), 820);
}
