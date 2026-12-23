//! Every request waits 9 ms for the database, and calculates for 1 ms. How many threads
//! should a pool have? Prints: threads, requests per second, typical and slow answers.

use std::ffi::c_int;
use std::hint::black_box;
use std::sync::{Arc, Mutex};
use std::thread::sleep;
use std::time::{Duration, Instant};
use threads::pool::Pool;

const VISITORS: usize = 200; // so many requests are open at the same time

unsafe extern "C" {
    fn clock_gettime(clock: c_int, time: *mut [i64; 2]) -> c_int;
}

/// For how many nanoseconds this thread has had a core until now.
fn used() -> i64 {
    let mut time = [0; 2];
    // SAFETY: the kernel writes two numbers, the seconds and the nanoseconds.
    unsafe { clock_gettime(3, &mut time) };
    time[0] * 1_000_000_000 + time[1]
}

/// Uses a core for one millisecond.
fn calculate() {
    let end = used() + 1_000_000;
    while used() < end {
        black_box((0..black_box(1_000_u64)).fold(0, |sum, number| black_box(sum + number)));
    }
}

fn main() {
    println!("threads,per_second,typical_ms,slow_ms");
    for threads in [1, 2, 5, 10, 15, 20, 30, 50, 100, 200] {
        let requests = (200 * threads).min(3_000); // about two seconds of work
        let times = Arc::new(Mutex::new(Vec::new()));
        let pool = Pool::new(threads, VISITORS);
        let begin = Instant::now();
        for _ in 0..requests {
            let times = Arc::clone(&times);
            pool.run(move || {
                let begin = Instant::now();
                sleep(Duration::from_millis(9));
                calculate();
                times.lock().unwrap().push(begin.elapsed().as_secs_f64() * 1e3);
            });
        }
        drop(pool); // waits until all requests are done
        let per_second = requests as f64 / begin.elapsed().as_secs_f64();
        let mut times = Arc::into_inner(times).unwrap().into_inner().unwrap();
        times.sort_by(f64::total_cmp);
        let (typical, slow) = (times[requests / 2], times[requests * 99 / 100]);
        println!("{threads},{per_second:.0},{typical:.1},{slow:.1}");
    }
}
