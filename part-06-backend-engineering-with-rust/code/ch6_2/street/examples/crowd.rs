//! Everybody waits for the bank, 250 milliseconds long. When does the last one have his answer?
//!
//!     cargo run --release --example crowd

use std::sync::{Barrier, OnceLock};
use std::thread;
use std::time::{Duration, Instant};
use street::{Sleeper, everybody, nap};

const BANK: Duration = Duration::from_millis(250);
const AGAIN: usize = 7;

/// All of them in one thread.
fn sleepers(people: usize) -> Duration {
    let begin = Instant::now();
    let tap = || -> Sleeper { Box::pin(async { nap(BANK).await }) };
    everybody((0..people).map(|_| tap()).collect());
    begin.elapsed()
}

/// A thread for each of them. The clock starts when all threads are there.
fn threads(people: usize) -> Duration {
    let (ready, begin) = (Barrier::new(people + 1), OnceLock::new());
    let one = || {
        ready.wait();
        thread::sleep(BANK);
        begin.get().map_or(Duration::ZERO, Instant::elapsed)
    };
    thread::scope(|s| {
        let small = || thread::Builder::new().stack_size(64 * 1024);
        let all: Vec<_> =
            (0..people).map(|_| small().spawn_scoped(s, one).expect("a thread")).collect();
        begin.get_or_init(Instant::now);
        ready.wait();
        all.into_iter().map(|one| one.join().expect("nobody falls over")).max().unwrap_or_default()
    })
}

fn typical(work: impl Fn() -> Duration) -> f64 {
    let mut all: Vec<Duration> = (0..AGAIN).map(|_| work()).collect();
    all.sort();
    all[AGAIN / 2].as_secs_f64() * 1e3
}

fn main() {
    println!("people    a thread for each    all of them in one thread");
    for people in [1, 10, 100, 1_000, 10_000, 100_000] {
        let one = typical(|| sleepers(people));
        if people <= 10_000 {
            let many = typical(|| threads(people));
            println!("{people:6}{many:16.0} ms{one:26.0} ms");
        } else {
            println!("{people:6}{:>19}{one:26.0} ms", "-");
        }
    }
}
