//! One task beats like a heart, every ten milliseconds. Meanwhile, others do something for a
//! third of a second, and do not step back. There are two workers.
//!
//!     cargo run --release --example heart

use std::hint::black_box;
use std::thread;
use std::time::{Duration, Instant};
use tokio::task::{JoinSet, spawn_blocking};
use tokio::time::{MissedTickBehavior, interval, sleep};

const WORK: Duration = Duration::from_millis(300);

/// The longest pause between two beats, in one second.
async fn heart() -> Duration {
    let mut beat = interval(Duration::from_millis(10));
    beat.set_missed_tick_behavior(MissedTickBehavior::Delay);
    let (begin, mut last, mut longest) = (Instant::now(), Instant::now(), Duration::ZERO);
    while begin.elapsed() < Duration::from_secs(1) {
        beat.tick().await;
        longest = longest.max(last.elapsed());
        last = Instant::now();
    }
    longest
}

/// Counts, and never waits.
fn calculate() {
    let begin = Instant::now();
    let mut n = 0_u64;
    while begin.elapsed() < WORK {
        n = black_box(n + 1);
    }
}

/// So many others do the same thing at the same time.
async fn beside<F>(name: &str, others: usize, work: impl Fn() -> F)
where
    F: Future<Output = ()> + Send + 'static,
{
    let mut worst = vec![];
    for _ in 0..5 {
        let mut all = JoinSet::new();
        let heart = tokio::spawn(heart());
        sleep(Duration::from_millis(100)).await;
        (0..others).for_each(|_| {
            all.spawn(work());
        });
        worst.push(heart.await.expect("it beats"));
        all.join_all().await;
    }
    worst.sort();
    println!("{others:4} x {name:38}{:6.0} ms", worst[worst.len() / 2].as_secs_f64() * 1e3);
}

fn main() {
    let runtime =
        tokio::runtime::Builder::new_multi_thread().worker_threads(2).enable_all().build();
    runtime.expect("a runtime").block_on(async {
        println!("while others do this                          the longest pause of the heart");
        beside("tokio::time::sleep(..).await", 1_000, || sleep(WORK)).await;
        beside("std::thread::sleep(..)", 1, || async { thread::sleep(WORK) }).await;
        beside("std::thread::sleep(..)", 2, || async { thread::sleep(WORK) }).await;
        beside("a calculation", 2, || async { calculate() }).await;
        beside("a calculation in spawn_blocking(..)", 2, || async {
            spawn_blocking(calculate).await.expect("nobody falls over");
        })
        .await;
        beside("a calculation with yield_now().await", 2, || async {
            let begin = Instant::now();
            while begin.elapsed() < WORK {
                (0..1_000_u64).for_each(|n| {
                    black_box(n);
                });
                tokio::task::yield_now().await;
            }
        })
        .await;
    });
}
