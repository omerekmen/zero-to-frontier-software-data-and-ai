//! Many visitors who only wait: with a task for each of them, and with a thread for each.

use std::fs;
use std::thread;
use std::time::{Duration, Instant};
use threads::tasks::{pause, run};

const HALF_A_SECOND: Duration = Duration::from_millis(500);

/// The memory that the machine has left, in KiB. This includes what the kernel needs.
fn free() -> f64 {
    let info = fs::read_to_string("/proc/meminfo").unwrap();
    let line = info.lines().find(|line| line.starts_with("MemAvailable")).unwrap();
    line.split_whitespace().nth(1).unwrap().parse().unwrap()
}

async fn visit() {
    pause(HALF_A_SECOND).await;
}

/// Runs the visitors, and looks at the memory while all of them wait.
fn measure(name: &str, visitors: usize, wait: impl FnOnce()) {
    let (before, begin) = (free(), Instant::now());
    let watch = thread::spawn(|| {
        thread::sleep(HALF_A_SECOND * 9 / 10);
        free()
    });
    wait();
    let extra = begin.elapsed().saturating_sub(HALF_A_SECOND).as_secs_f64() * 1e3;
    let each = (before - watch.join().unwrap()) / visitors as f64;
    println!("{visitors:7} {name:8}{extra:5.0} ms more than one pause{each:7.1} KiB each");
}

fn main() {
    println!("A task as the compiler builds it: {} bytes", size_of_val(&visit()));
    for visitors in [10_000, 100_000, 1_000_000] {
        measure("tasks", visitors, || run((0..visitors).map(|_| visit())));
    }
    measure("threads", 10_000, || {
        thread::scope(|all| {
            for _ in 0..10_000 {
                all.spawn(|| thread::sleep(HALF_A_SECOND));
            }
        });
    });
}
