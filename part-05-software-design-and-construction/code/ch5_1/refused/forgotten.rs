// The compiler refuses this program, and this is its purpose.

enum Ride {
    City { km: u32 },
    Airport { km: u32 },
    Hourly { hours: u32 }, // new since this morning
}

fn price(ride: &Ride) -> u32 {
    match ride {
        Ride::City { km } => 325 + 95 * km,
        Ride::Airport { .. } => 2000,
        Ride::Hourly { hours } => 2800 * hours,
    }
}

fn minutes(ride: &Ride) -> u32 {
    match ride {
        Ride::City { km } => 3 * km,
        Ride::Airport { km } => 2 * km,
    }
}

fn main() {
    let ride = Ride::Hourly { hours: 3 };
    println!("{} cents, {} minutes", price(&ride), minutes(&ride));
}
