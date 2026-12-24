// Ana arrives twice. After the first time, the old ride no longer exists.

struct Driving;
struct Finished;

struct Ride<State> {
    guest: String,
    state: State,
}

impl Ride<Driving> {
    fn finish(self) -> Ride<Finished> {
        Ride { guest: self.guest, state: Finished }
    }
}

fn main() {
    let ride = Ride { guest: "ana".to_string(), state: Driving };
    let first = ride.finish();
    let second = ride.finish();
    println!("{} {}", first.guest, second.guest);
}
