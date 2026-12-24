// The compiler refuses this program, and this is its purpose.

#[derive(Debug)]
struct Ride {
    began: &'static str,
    km: u32,
}

/// The two longest ones.
fn longest_rides(rides: &[Ride]) -> &[Ride] {
    rides.sort_by_key(|ride| std::cmp::Reverse(ride.km));
    &rides[..2]
}

fn main() {
    let rides = [
        Ride { began: "18:05", km: 5 },
        Ride { began: "18:40", km: 12 },
        Ride { began: "19:50", km: 3 },
    ];
    println!("{:?}", longest_rides(&rides));
}
