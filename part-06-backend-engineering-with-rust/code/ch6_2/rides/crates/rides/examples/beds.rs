//! Does somebody wake up in the bed in which he fell asleep?
//!
//!     cargo run --release --example beds

use std::thread;
use std::time::Duration;
use tokio::runtime::Builder;
use tokio::task::JoinSet;
use tokio::time::sleep;

const PEOPLE: u32 = 10_000;
const NAPS: u32 = 5;

/// So many times, he has woken up in another thread.
async fn naps(person: u32) -> u32 {
    let mut moved = 0;
    for _ in 0..NAPS {
        let bed = thread::current().id();
        sleep(Duration::from_millis(u64::from(person % 20))).await;
        moved += u32::from(thread::current().id() != bed);
    }
    moved
}

fn main() {
    for workers in [1, 2] {
        let runtime = Builder::new_multi_thread().worker_threads(workers).enable_all().build();
        let moved: u32 = runtime.expect("a runtime").block_on(async {
            let mut all = JoinSet::new();
            (0..PEOPLE).for_each(|person| {
                all.spawn(naps(person));
            });
            all.join_all().await.into_iter().sum()
        });
        println!(
            "{workers} workers: after {moved} of {} naps, he was in another thread",
            PEOPLE * NAPS
        );
    }
}
