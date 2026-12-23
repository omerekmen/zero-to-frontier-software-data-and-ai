//! Ana and Rui each raise a hand, and then look at the hand of the other one.
//! Can it happen that neither of them sees a hand?

use std::hint::spin_loop;
use std::sync::atomic::Ordering::{AcqRel, Acquire, Relaxed, Release, SeqCst};
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering};
use std::thread;

const ROUNDS: u32 = 1_000_000;

#[derive(Default)]
#[repr(align(128))]
struct Hand(AtomicBool);

/// Waits until both have come here for the `number`th time.
fn meet(here: &AtomicU32, number: u32) {
    here.fetch_add(1, AcqRel);
    while here.load(Acquire) < 2 * number {
        spin_loop();
    }
}

/// Plays a million rounds, and counts those in which neither saw the other one.
fn neither(raise: Ordering, look: Ordering) -> u32 {
    let hands: [Hand; 2] = Default::default();
    let (here, blind) = (AtomicU32::new(0), AtomicU32::new(0));
    let play = |me: usize| {
        let mut rounds = 0;
        for round in 0..ROUNDS {
            meet(&here, 3 * round + 1);
            hands[me].0.store(true, raise);
            let seen = hands[1 - me].0.load(look);
            if !seen {
                blind.fetch_add(1, Relaxed);
            }
            meet(&here, 3 * round + 2);
            if me == 0 && blind.swap(0, Relaxed) == 2 {
                rounds += 1;
            }
            hands[me].0.store(false, Relaxed);
            meet(&here, 3 * round + 3);
        }
        rounds
    };
    thread::scope(|both| {
        let rui = both.spawn(|| play(1));
        play(0) + rui.join().unwrap()
    })
}

fn main() {
    println!("Neither saw the other, in {ROUNDS} rounds:");
    println!("Relaxed            {:7}", neither(Relaxed, Relaxed));
    println!("Release, Acquire   {:7}", neither(Release, Acquire));
    println!("SeqCst             {:7}", neither(SeqCst, SeqCst));
}
