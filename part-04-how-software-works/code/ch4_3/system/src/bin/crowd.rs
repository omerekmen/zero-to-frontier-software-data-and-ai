//! 10,000 threads that do nothing but wait. How much memory do they need?

use std::sync::{Arc, Barrier};
use std::thread;
use std::time::Instant;
use system::memory;

const THREADS: usize = 10_000;

/// Memory that the kernel itself uses for its side of the threads, in KiB.
fn kernel_stacks() -> u64 {
    let info = std::fs::read_to_string("/proc/meminfo").unwrap();
    let line = info.lines().find(|line| line.starts_with("KernelStack")).unwrap();
    line.split_whitespace().nth(1).unwrap().parse().unwrap()
}

fn main() {
    let (address, real, kernel) = (memory("VmSize"), memory("VmRSS"), kernel_stacks());
    let (ready, done) = (Arc::new(Barrier::new(THREADS + 1)), Arc::new(Barrier::new(THREADS + 1)));
    let start = Instant::now();
    let threads: Vec<_> = (0..THREADS)
        .map(|_| {
            let (ready, done) = (ready.clone(), done.clone());
            thread::spawn(move || {
                ready.wait();
                done.wait();
            })
        })
        .collect();
    ready.wait();
    println!("{THREADS} threads started in {:.0} ms", start.elapsed().as_secs_f64() * 1000.0);
    let each = |after: u64, before: u64| (after - before) as f64 / THREADS as f64;
    println!("addresses:         {:7.0} KiB for each", each(memory("VmSize"), address));
    println!("memory:            {:7.1} KiB for each", each(memory("VmRSS"), real));
    println!("kernel, its stack: {:7.1} KiB for each", each(kernel_stacks(), kernel));
    done.wait();
    threads.into_iter().for_each(|thread| thread.join().unwrap());
}
