//! A ride, twice. First as one enum, and then with a type of its own for every state.

/// Every state holds what is known then, and nothing else.
#[derive(Debug, Clone, PartialEq)]
pub enum State {
    New,
    Accepted { driver: String },
    Driving { driver: String },
    Finished { driver: String, cents: u32 },
    Paid { cents: u32 },
    Cancelled,
}

#[derive(Debug, Clone)]
pub enum Button {
    Accept { driver: String },
    Start,
    Finish { km: u32 },
    Cancel,
    Pay,
}

/// What may come next? For everything else, the ride comes back unchanged.
pub fn press(state: State, button: Button) -> Result<State, State> {
    use {Button as B, State as S};
    Ok(match (state, button) {
        (S::New, B::Accept { driver }) => S::Accepted { driver },
        (S::New | S::Accepted { .. }, B::Cancel) => S::Cancelled,
        (S::Accepted { driver }, B::Start) => S::Driving { driver },
        (S::Driving { driver }, B::Finish { km }) => S::Finished { driver, cents: 325 + 95 * km },
        (S::Finished { cents, .. }, B::Pay) => S::Paid { cents },
        (state, _) => return Err(state),
    })
}

/// The same ride. But now the compiler knows in which state it is.
pub mod typed {
    pub struct Accepted;
    pub struct Driving;
    pub struct Finished {
        cents: u32,
    }

    pub struct Ride<State> {
        guest: String,
        state: State,
    }

    impl Ride<Accepted> {
        pub fn new(guest: &str) -> Self {
            Ride { guest: guest.into(), state: Accepted }
        }

        pub fn start(self) -> Ride<Driving> {
            Ride { guest: self.guest, state: Driving }
        }
    }

    impl Ride<Driving> {
        pub fn finish(self, km: u32) -> Ride<Finished> {
            Ride { guest: self.guest, state: Finished { cents: 325 + 95 * km } }
        }
    }

    impl Ride<Finished> {
        pub fn pay(self) -> String {
            format!("{} has paid {:.2} euros", self.guest, f64::from(self.state.cents) / 100.0)
        }
    }
}
