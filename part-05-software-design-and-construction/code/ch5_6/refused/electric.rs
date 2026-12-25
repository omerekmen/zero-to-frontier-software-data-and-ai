//! The wish needs one more argument. The compiler shows every place that we have to change.

struct Ride {
    driver: u32,
    cash: bool,
    cents: i64,
}

fn fee(driver: u32, cents: i64, electric: &[u32]) -> i64 {
    match driver {
        17 => 0,
        _ if electric.contains(&driver) => cents * 15 / 100,
        _ => cents * 20 / 100,
    }
}

fn money(ride: &Ride) -> i64 {
    if ride.cash {
        -fee(ride.driver, ride.cents)
    } else {
        ride.cents - fee(ride.driver, ride.cents)
    }
}

fn main() {
    let ride = Ride {
        driver: 4,
        cash: true,
        cents: 1240,
    };
    println!("{}", money(&ride));
}
