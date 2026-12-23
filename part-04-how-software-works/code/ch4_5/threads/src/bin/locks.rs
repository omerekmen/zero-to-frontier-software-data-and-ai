//! Three locks with the same work. Which of them wastes time, and when?

use std::ffi::c_long;
use std::hint::black_box;
use std::sync::Mutex;
use std::thread;
use std::time::Instant;
use threads::lock::{Lock, Spin};

const TIMES: u32 = 200_000; // by all threads together

unsafe extern "C" {
    fn clock() -> c_long; // the time on all cores that this program has used, in microseconds
}

/// Adds numbers for about half a microsecond.
fn work() {
    black_box((0..black_box(1_000_u64)).fold(0, |sum, number| black_box(sum + number)));
}

fn measure(name: &str, threads: u32, inside: &(dyn Fn() + Sync)) {
    // SAFETY: the function only returns a number.
    let used = || unsafe { clock() } as f64 / 1e6;
    let (begin, before) = (Instant::now(), used());
    thread::scope(|all| {
        for _ in 0..threads {
            all.spawn(|| {
                for _ in 0..TIMES / threads {
                    inside();
                    work(); // and the same again outside of the lock
                }
            });
        }
    });
    let time = begin.elapsed().as_secs_f64();
    let cores = (used() - before) / time;
    println!("{threads} threads, {name:20}{:6.0} ms{cores:6.1} cores busy", time * 1000.0);
}

fn main() {
    let (spin, own, std) = (Spin::new(), Lock::new(()), Mutex::new(()));
    for threads in [2, 16] {
        measure("asks again and again", threads, &|| spin.with(work));
        measure("sleeps, made by hand", threads, &|| {
            let _guard = own.lock();
            work();
        });
        measure("std::sync::Mutex", threads, &|| {
            let _guard = std.lock().unwrap();
            work();
        });
    }
}
