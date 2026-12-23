//! Answers 200 requests, one after the other. Each needs 10 milliseconds of the processor.

use std::hint::black_box;
use std::time::{Duration, Instant};
use system::{price, quantile};

fn compute(rounds: u32) {
    (0..rounds).fold(1_u64, |x, _| black_box(x.wrapping_mul(6_364_136_223_846_793_005) + 1));
}

fn main() {
    let ten_ms = (10e6 / price(100, || compute(10_000)) * 10_000.0) as u32;
    let mut times: Vec<Duration> = (0..200)
        .map(|_| {
            let start = Instant::now();
            compute(ten_ms);
            start.elapsed()
        })
        .collect();
    times.sort();
    let ms = |share| quantile(&times, share).as_secs_f64() * 1000.0;
    println!(
        "typical {:5.1} ms, 9 of 10 below {:5.1} ms, longest {:5.1} ms",
        ms(0.5),
        ms(0.9),
        ms(1.0)
    );
}
