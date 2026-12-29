//! Somebody empties a letter box in which there is always one more letter. He writes `await` at
//! every letter, and never has to wait. Does anybody else have a turn?
//!
//!     cargo run --release --example greedy

use std::sync::Arc;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Instant;
use tokio::sync::mpsc::{UnboundedReceiver, unbounded_channel};
use tokio::task::{unconstrained, yield_now};

const LETTERS: u64 = 3_000_000;

/// Counts how often the others have a turn.
async fn the_others(turns: Arc<AtomicU64>) {
    loop {
        yield_now().await;
        turns.fetch_add(1, Ordering::Relaxed);
    }
}

/// A box with three million letters. Nobody brings a new one.
fn a_full_box() -> UnboundedReceiver<u64> {
    let (put, take) = unbounded_channel();
    (0..LETTERS).for_each(|n| put.send(n).expect("the box is there"));
    take
}

async fn empty_it(mut letters: UnboundedReceiver<u64>) {
    let mut sum = 0;
    while let Some(n) = letters.recv().await {
        sum += n;
    }
    assert_eq!(sum, LETTERS * (LETTERS - 1) / 2);
}

#[tokio::main(flavor = "current_thread")]
async fn main() {
    for tokio_takes_care in [true, false] {
        let (letters, turns) = (a_full_box(), Arc::<AtomicU64>::default());
        let others = tokio::spawn(the_others(Arc::clone(&turns)));
        let begin = Instant::now();
        let greedy = if tokio_takes_care {
            tokio::spawn(empty_it(letters))
        } else {
            tokio::spawn(unconstrained(empty_it(letters)))
        };
        greedy.await.expect("nobody falls over");
        let (took, many) = (begin.elapsed().as_millis(), turns.load(Ordering::Relaxed));
        others.abort();
        let name = if tokio_takes_care { "with a budget" } else { "without a budget" };
        println!("{name:17} {took:4} ms, and in this time, the others have {many:6} turns");
    }
}
