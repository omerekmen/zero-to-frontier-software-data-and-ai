//! What all small houses share: three answers, and the port.

use serde::Serialize;
use std::hint::spin_loop;
use std::time::{Duration, Instant};

/// The smallest answer.
pub const HELLO: &str = "hello";

/// Something on the shelf.
#[derive(Debug, Serialize)]
pub struct Thing {
    thing: u32,
    what: &'static str,
}

/// The thing with this number. Every thing in the small house is an umbrella.
#[must_use]
pub fn thing(thing: u32) -> Thing {
    Thing { thing, what: "black umbrella" }
}

/// Counts for 300 milliseconds, and does not look up. In a handler, this is a mistake.
#[must_use]
pub fn count() -> &'static str {
    let begin = Instant::now();
    while begin.elapsed() < Duration::from_millis(300) {
        spin_loop();
    }
    "counted"
}

/// The first word behind the name of the program.
#[must_use]
pub fn port() -> u16 {
    std::env::args().nth(1).and_then(|word| word.parse().ok()).unwrap_or(8_000)
}

/// How many threads shall there be? tokio looks for `TOKIO_WORKER_THREADS` by itself. For
/// actix-web, we do the same here. Without this word, there is one for every core.
#[must_use]
pub fn workers() -> usize {
    let word = std::env::var("TOKIO_WORKER_THREADS").ok().and_then(|word| word.parse().ok());
    word.unwrap_or_else(|| std::thread::available_parallelism().map_or(1, usize::from))
}

/// How many envelopes shall lie around the house?
#[must_use]
pub fn envelopes() -> usize {
    std::env::var("ENVELOPES").ok().and_then(|word| word.parse().ok()).unwrap_or(0)
}
