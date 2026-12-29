//! Ten thousand people tap in the same moment, and each of them wants to store one line. Who
//! waits, and how? The old truck is the one from chapter 6.1.
//!
//!     cargo run --release -p archive --example crowd -- FILE

use archive::Archive;
use kept::Kept;
use std::fs;
use std::path::Path;
use std::sync::{Arc, Barrier, OnceLock};
use std::thread;
use std::time::{Duration, Instant};
use tokio::sync::Semaphore;
use tokio::task::{JoinSet, spawn_blocking};

const LINE: &str = "bring 3 1 720 black umbrella";
const AGAIN: usize = 15;

/// A thread for each of them. All of them begin at once, and the last one says when he is ready.
fn threads(people: usize, store: impl Fn() + Sync) -> Duration {
    let (ready, begin) = (Barrier::new(people + 1), OnceLock::new());
    let one = || {
        ready.wait();
        store();
        begin.get().map_or(Duration::ZERO, Instant::elapsed)
    };
    thread::scope(|s| {
        let small = || thread::Builder::new().stack_size(64 * 1024);
        let all: Vec<_> =
            (0..people).map(|_| small().spawn_scoped(s, one).expect("a thread for each")).collect();
        begin.get_or_init(Instant::now);
        ready.wait();
        all.into_iter().map(|one| one.join().expect("nobody falls over")).max().unwrap_or_default()
    })
}

/// The same with a task for each of them.
async fn tasks<F>(people: usize, store: impl Fn() -> F) -> Duration
where
    F: Future<Output = ()> + Send + 'static,
{
    let (door, begin) = (Arc::new(Semaphore::new(0)), Arc::new(OnceLock::<Instant>::new()));
    let mut all = JoinSet::new();
    for _ in 0..people {
        let (door, begin, store) = (Arc::clone(&door), Arc::clone(&begin), store());
        all.spawn(async move {
            let _ = door.acquire().await;
            store.await;
            begin.get().map_or(Duration::ZERO, Instant::elapsed)
        });
    }
    tokio::time::sleep(Duration::from_millis(20)).await; // until all of them stand at the door
    begin.get_or_init(Instant::now);
    door.add_permits(people);
    all.join_all().await.into_iter().max().unwrap_or_default()
}

/// The middle one of many rounds.
fn typical(mut all: Vec<f64>) -> f64 {
    all.sort_by(f64::total_cmp);
    all[all.len() / 2]
}

#[tokio::main]
async fn main() {
    let path = std::env::args().nth(1).expect("the name of a file");
    let path = Path::new(&path);
    let ms = |t: Duration| t.as_secs_f64() * 1e3;
    let old = || {
        let _ = fs::remove_file(path);
        Arc::new(Kept::open(path).expect("a new file").0)
    };
    for people in [100, 1_000, 10_000] {
        let mut rows = [
            ("a thread for each, the old truck", vec![], vec![]),
            ("a task for each, the old truck", vec![], vec![]),
            ("the same, on threads that may wait", vec![], vec![]),
            ("a task for each, and a driver", vec![], vec![]),
            ("a task for each, nobody stores", vec![], vec![]),
        ];
        for _ in 0..AGAIN {
            let kept = old();
            let store = |kept: &Kept| {
                kept.wait(kept.put(LINE)).expect("the disk is fine");
            };
            rows[0].2.push(ms(threads(people, || store(&kept))));
            rows[0].1.push(kept.trips() as f64);

            let kept = old();
            let late = tasks(people, || {
                let kept = Arc::clone(&kept);
                async move { store(&kept) } // here, a worker of the runtime stands still
            });
            rows[1].2.push(ms(late.await));
            rows[1].1.push(kept.trips() as f64);

            let kept = old();
            let late = tasks(people, || {
                let kept = Arc::clone(&kept);
                async move { spawn_blocking(move || store(&kept)).await.expect("nobody falls over") }
            });
            rows[2].2.push(ms(late.await));
            rows[2].1.push(kept.trips() as f64);

            let _ = fs::remove_file(path);
            let archive = Arc::new(Archive::open(path).expect("a new file").0);
            let late = tasks(people, || {
                let archive = Arc::clone(&archive);
                async move {
                    archive.wait(archive.put(LINE)).await.expect("the disk is fine");
                }
            });
            rows[3].2.push(ms(late.await));
            rows[3].1.push(archive.trips() as f64);

            rows[4].2.push(ms(tasks(people, || async {}).await));
        }
        println!("{people:6} people{:33}trips   the last one waits", "");
        for (name, trips, late) in rows {
            let trips = if trips.is_empty() { "-".into() } else { typical(trips).to_string() };
            println!("       {name:36}{trips:>8}{:18.1} ms", typical(late));
        }
        println!();
    }
    let _ = fs::remove_file(path);
}
