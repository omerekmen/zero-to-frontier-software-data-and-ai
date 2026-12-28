//! Many people tap in the same moment. Does everybody drive to the disk himself, or do they
//! share a truck?
//!
//!     cargo run --release -p kept --example truck -- FILE

use kept::Kept;
use std::fs::{self, File, OpenOptions};
use std::io::Write;
use std::path::Path;
use std::sync::{Barrier, Mutex, OnceLock};
use std::thread;
use std::time::{Duration, Instant};

const LINE: &str = "bring 3 1 720 black umbrella";
const AGAIN: usize = 15;

/// Everybody drives alone, one after the other.
struct Alone(Mutex<File>);

impl Alone {
    fn store(&self) {
        let mut file = self.0.lock().expect("nobody falls over here");
        writeln!(file, "{LINE}").expect("the disk is fine");
        file.sync_data().expect("the disk is fine");
    }
}

/// All of them tap at once, and each one wants to store one line. How long does the last one wait?
fn crowd(people: usize, store: impl Fn() + Sync) -> Duration {
    let (ready, begin) = (Barrier::new(people + 1), OnceLock::new());
    let one = || {
        ready.wait();
        store();
        begin.get().map_or(Duration::ZERO, Instant::elapsed)
    };
    thread::scope(|s| {
        let small = || thread::Builder::new().stack_size(64 * 1024);
        let everybody: Vec<_> = (0..people)
            .map(|_| small().spawn_scoped(s, one).expect("a thread for each"))
            .collect();
        begin.get_or_init(Instant::now);
        ready.wait();
        everybody
            .into_iter()
            .map(|one| one.join().expect("nobody falls over here"))
            .max()
            .unwrap_or_default()
    })
}

/// The middle one of many rounds.
fn typical(mut all: Vec<f64>) -> f64 {
    all.sort_by(f64::total_cmp);
    all[all.len() / 2]
}

fn main() {
    let path = std::env::args().nth(1).expect("the name of a file");
    let path = Path::new(&path);
    let ms = |t: Duration| t.as_secs_f64() * 1e3;
    println!("          everybody drives alone     one truck for all          nobody drives");
    println!("people    trips   the last waits     trips   the last waits     the last waits");
    for people in [1, 10, 100, 1_000, 10_000] {
        let (mut alone, mut together) = (vec![], vec![]);
        let (mut trips, mut nothing) = (vec![], vec![]);
        for _ in 0..AGAIN {
            let _ = fs::remove_file(path);
            let file = OpenOptions::new().create(true).append(true).open(path);
            let everybody = Alone(Mutex::new(file.expect("a new file")));
            alone.push(ms(crowd(people, || everybody.store())));

            let _ = fs::remove_file(path);
            let (kept, _) = Kept::open(path).expect("a new file");
            together.push(ms(crowd(people, || {
                kept.wait(kept.put(LINE)).expect("the disk is fine");
            })));
            trips.push(kept.trips() as f64);
            nothing.push(ms(crowd(people, || {})));
        }
        println!(
            "{people:6}{people:9}{:14.1} ms{:10.0}{:14.1} ms{:16.1} ms",
            typical(alone),
            typical(trips),
            typical(together),
            typical(nothing)
        );
    }
    let _ = fs::remove_file(path);
}
