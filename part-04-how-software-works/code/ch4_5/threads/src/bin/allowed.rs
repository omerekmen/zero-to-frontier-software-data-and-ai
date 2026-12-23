//! Two riders want the only free driver, 100,000 times. The compiler accepts both ways.

use std::collections::HashSet;
use std::sync::{Barrier, Mutex};
use std::thread;

const ROUNDS: usize = 100_000;

type Free = Mutex<HashSet<&'static str>>;

/// Closes the lock twice. In between, the world goes on.
fn two_locks(free: &Free) -> bool {
    if free.lock().unwrap().contains("Rui") {
        free.lock().unwrap().remove("Rui");
        return true;
    }
    false
}

/// Looks and acts under the same lock.
fn one_lock(free: &Free) -> bool {
    free.lock().unwrap().remove("Rui") // says whether he was still there
}

/// In how many rounds did both riders get Rui?
fn play(way: fn(&Free) -> bool) -> usize {
    let (free, meet) = (Free::default(), Barrier::new(2));
    let ride = || {
        let mut got = Vec::with_capacity(ROUNDS);
        for _ in 0..ROUNDS {
            if meet.wait().is_leader() {
                free.lock().unwrap().insert("Rui");
            }
            meet.wait();
            got.push(way(&free));
        }
        got
    };
    let (maya, tom) = thread::scope(|both| {
        let tom = both.spawn(ride);
        (ride(), tom.join().unwrap())
    });
    maya.iter().zip(&tom).filter(|(one, other)| **one && **other).count()
}

fn main() {
    println!("two locks: both got Rui {} times", play(two_locks));
    println!("one lock:  both got Rui {} times", play(one_lock));
}
