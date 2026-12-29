//! He looks into the letter box, and it is empty. Then he writes down that somebody should wake
//! him up. What if the letter comes in between?
//!
//!     cargo run --release --example gap

use std::hint::spin_loop;
use std::sync::atomic::{AtomicU32, Ordering};
use std::sync::{Arc, Mutex};
use std::task::{Context, Poll, Wake, Waker};
use std::thread::{self, Thread};
use std::time::{Duration, Instant};

const ROUNDS: u32 = 200_000;
const LONG: Duration = Duration::from_millis(20);

/// Room for one letter, and for one who waits for it.
#[derive(Default)]
struct LetterBox {
    letter: Mutex<Option<u32>>,
    sleeper: Mutex<Option<Waker>>,
}

impl LetterBox {
    /// Somebody brings a letter, and knocks.
    fn put(&self, letter: u32) {
        *self.letter.lock().unwrap() = Some(letter);
        let sleeper = self.sleeper.lock().unwrap().take();
        if let Some(waker) = sleeper {
            waker.wake();
        }
    }

    fn look(&self) -> Option<u32> {
        self.letter.lock().unwrap().take()
    }

    fn sign(&self, context: &Context<'_>) {
        *self.sleeper.lock().unwrap() = Some(context.waker().clone());
    }

    /// First he looks, and then he writes down that he wants to be woken up.
    fn look_and_sign(&self, context: &Context<'_>) -> Poll<u32> {
        if let Some(letter) = self.look() {
            return Poll::Ready(letter);
        }
        self.sign(context);
        Poll::Pending
    }

    /// First he writes it down, and then he looks.
    fn sign_and_look(&self, context: &Context<'_>) -> Poll<u32> {
        self.sign(context);
        self.look().map_or(Poll::Pending, Poll::Ready)
    }
}

struct Bed(Thread);

impl Wake for Bed {
    fn wake(self: Arc<Self>) {
        self.0.unpark();
    }
}

/// Waits for one letter. If nobody has knocked for a long time, although it lies there, the
/// knock was lost.
fn wait(poll: impl Fn(&Context<'_>) -> Poll<u32>) -> bool {
    let waker = Waker::from(Arc::new(Bed(thread::current())));
    let context = Context::from_waker(&waker);
    let begin = Instant::now();
    while poll(&context).is_pending() {
        thread::park_timeout(LONG);
    }
    begin.elapsed() >= LONG
}

fn lost(poll: impl Fn(&LetterBox, &Context<'_>) -> Poll<u32>) -> u32 {
    let (letter_box, turn) = (LetterBox::default(), AtomicU32::new(0));
    thread::scope(|s| {
        s.spawn(|| {
            for round in 1..=ROUNDS {
                while turn.load(Ordering::Acquire) < round {
                    spin_loop();
                }
                (0..round % 64).for_each(|_| spin_loop()); // a little later in every round
                letter_box.put(round);
            }
        });
        let mut lost = 0;
        for round in 1..=ROUNDS {
            turn.store(round, Ordering::Release);
            lost += u32::from(wait(|context| poll(&letter_box, context)));
        }
        lost
    })
}

fn main() {
    println!("in {ROUNDS} rounds, nobody has woken him up, although the letter was there:");
    println!("first look, then sign  {:6} times", lost(LetterBox::look_and_sign));
    println!("first sign, then look  {:6} times", lost(LetterBox::sign_and_look));
}
