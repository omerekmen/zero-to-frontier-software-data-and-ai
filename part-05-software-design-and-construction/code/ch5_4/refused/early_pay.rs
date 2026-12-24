// Ana pays before she has arrived. The compiler does not know such a method.

struct Driving;
struct Finished {
    cents: u32,
}

struct Ride<State> {
    guest: String,
    state: State,
}

impl Ride<Driving> {
    fn finish(self, km: u32) -> Ride<Finished> {
        Ride { guest: self.guest, state: Finished { cents: 325 + 95 * km } }
    }
}

impl Ride<Finished> {
    fn pay(self) -> String {
        format!("{} has paid {} cents", self.guest, self.state.cents)
    }
}

fn main() {
    let ride = Ride { guest: "ana".to_string(), state: Driving };
    println!("{}", ride.pay());
}
