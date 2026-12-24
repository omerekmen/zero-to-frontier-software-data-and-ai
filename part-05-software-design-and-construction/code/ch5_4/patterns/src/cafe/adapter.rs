//! Adapter. Free to change: the shape of a thing that somebody else has built.

const ESCUDOS_PER_EURO: f64 = 200.482;

/// It is from 1970, and only takes escudos.
struct Jukebox;

impl Jukebox {
    fn insert(&self, escudos: u32) -> String {
        format!("the jukebox plays for {escudos} escudos")
    }
}

/// What the café wants from everything that takes money.
trait Slot {
    fn pay(&self, cents: u32) -> String;
}

/// The trait is ours, so it may go right onto the old thing.
impl Slot for Jukebox {
    fn pay(&self, cents: u32) -> String {
        self.insert((f64::from(cents) * ESCUDOS_PER_EURO / 100.0).round() as u32)
    }
}

pub fn show() -> Vec<String> {
    vec![Jukebox.pay(50)]
}
