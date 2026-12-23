//! Sleeps for one millisecond, 2,000 times. How long does each sleep really take?

use std::thread::sleep;
use std::time::{Duration, Instant};
use system::quantile;

fn main() {
    let mut nights: Vec<Duration> = (0..2_000)
        .map(|_| {
            let start = Instant::now();
            sleep(Duration::from_millis(1));
            start.elapsed()
        })
        .collect();
    nights.sort();
    println!(
        "shortest {:.2} ms, typical {:.2} ms, 1 of 100 above {:.2} ms, longest {:.2} ms",
        nights[0].as_secs_f64() * 1000.0,
        quantile(&nights, 0.5).as_secs_f64() * 1000.0,
        quantile(&nights, 0.99).as_secs_f64() * 1000.0,
        nights[1_999].as_secs_f64() * 1000.0
    );
}
