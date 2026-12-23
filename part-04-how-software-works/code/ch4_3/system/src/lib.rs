//! Small helpers for the programs of this chapter. Everything comes from the standard library.

use std::hint::black_box;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

/// The time in microseconds, on a clock that all processes share.
pub fn clock() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_micros() as u64
}

/// Runs `work` in 11 rounds of `times`, and returns the typical time for one, in nanoseconds.
pub fn price<T>(times: u32, mut work: impl FnMut() -> T) -> f64 {
    let mut rounds: Vec<f64> = (0..11)
        .map(|_| {
            let start = Instant::now();
            (0..times).for_each(|_| drop(black_box(work())));
            start.elapsed().as_nanos() as f64 / f64::from(times)
        })
        .collect();
    rounds.sort_by(f64::total_cmp);
    rounds[5]
}

/// The value below which `share` of the sorted times lie.
pub fn quantile(sorted: &[Duration], share: f64) -> Duration {
    sorted[((sorted.len() as f64 * share) as usize).min(sorted.len() - 1)]
}

/// One line of /proc/self/status in kibibytes, such as VmRSS.
pub fn memory(name: &str) -> u64 {
    let status = std::fs::read_to_string("/proc/self/status").unwrap();
    let line = status.lines().find(|line| line.starts_with(name)).unwrap();
    line.split_whitespace().nth(1).unwrap().parse().unwrap()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn quantiles_of_a_hundred_times() {
        let times: Vec<Duration> = (1..=100).map(Duration::from_millis).collect();
        assert_eq!(quantile(&times, 0.5), Duration::from_millis(51));
        assert_eq!(quantile(&times, 0.99), Duration::from_millis(100));
        assert_eq!(quantile(&times, 1.0), Duration::from_millis(100));
    }

    #[test]
    fn a_vector_that_is_used_needs_real_memory() {
        let before = memory("VmRSS");
        let ride = black_box(vec![1_u8; 50 << 20]);
        assert!(memory("VmRSS") - before > 45 << 10);
        drop(ride);
    }

    #[test]
    fn waiting_costs_time() {
        let ns = price(3, || std::thread::sleep(Duration::from_millis(1)));
        assert!(ns > 1e6);
    }
}
