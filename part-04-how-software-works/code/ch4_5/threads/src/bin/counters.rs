//! Two threads count together, in different ways. What does one step cost?
//! The two cores of a virtual machine are sometimes two real ones, and sometimes the two
//! halves of one. The program looks which it has, and keeps both cases apart.

use std::hint::black_box;
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
use std::sync::{Barrier, Mutex};
use std::thread;
use std::time::Instant;

const STEPS: u64 = 1_000_000; // in every measurement, by all threads together
const ENOUGH: usize = 15; // measurements for each case

/// Two numbers in one line of the cache.
#[derive(Default)]
#[repr(align(128))]
struct Line([AtomicU64; 2]);

type Count<'a> = &'a (dyn Fn(usize, u64) + Sync);

/// Lets every thread do its part, and returns the nanoseconds for one step.
fn measure(threads: usize, count: Count) -> f64 {
    let start = Barrier::new(threads);
    let work = &|me| {
        start.wait();
        let begin = Instant::now();
        count(me, STEPS / threads as u64);
        (begin, Instant::now())
    };
    let times: Vec<_> = thread::scope(|all| {
        let threads: Vec<_> = (0..threads).map(|me| all.spawn(move || work(me))).collect();
        threads.into_iter().map(|thread| thread.join().unwrap()).collect()
    });
    let begin = times.iter().map(|time| time.0).min().unwrap();
    let end = times.iter().map(|time| time.1).max().unwrap();
    (end - begin).as_secs_f64() * 1e9 / STEPS as f64
}

fn typical(times: &mut [f64]) -> String {
    times.sort_by(f64::total_cmp);
    times.get(times.len() / 2).map_or("-".into(), |time| format!("{time:.2} ns"))
}

fn main() {
    let lines: [Line; 2] = Default::default();
    let lock = Mutex::new(0_u64);
    let add = |line: usize, place: usize, times: u64| {
        for _ in 0..times {
            lines[line].0[place].fetch_add(1, Relaxed);
        }
    };
    let same = |_: usize, times: u64| add(0, 0, times);
    let side_by_side = |me: usize, times: u64| add(0, me, times);
    let apart = |me: usize, times: u64| add(me, 0, times);
    let locked = |_: usize, times: u64| {
        for _ in 0..times {
            *lock.lock().unwrap() += 1;
        }
    };
    let alone = |_: usize, times: u64| {
        let mut count = 0_u64;
        for _ in 0..times {
            count = black_box(count) + 1;
        }
        lines[0].0[0].fetch_add(count, Relaxed); // only once, at the end
    };
    let ways: [(&str, usize, Count); 8] = [
        ("1 thread, a number of its own", 1, &alone),
        ("1 thread, an atomic number", 1, &same),
        ("1 thread, a number behind a lock", 1, &locked),
        ("2 threads, one number behind a lock", 2, &locked),
        ("2 threads, one atomic number", 2, &same),
        ("2 threads, two of them side by side", 2, &side_by_side),
        ("2 threads, two of them far apart", 2, &apart),
        ("2 threads, added up at the end", 2, &alone),
    ];
    println!("{:38}{:>13}{:>13}", "", "2 real cores", "2 halves");
    for (name, threads, count) in ways {
        let (mut real, mut halves) = (vec![], vec![]);
        for _ in 0..1_000 {
            // Two threads that share nothing are quick only on two real cores.
            let before = measure(2, &apart);
            let time = measure(threads, count);
            let after = measure(2, &apart);
            if before.max(after) < 4.0 {
                real.push(time);
            } else if before.min(after) > 5.5 {
                halves.push(time);
            }
            if real.len().min(halves.len()) >= ENOUGH {
                break;
            }
        }
        println!("{name:38}{:>13}{:>13}", typical(&mut real), typical(&mut halves));
    }
}
