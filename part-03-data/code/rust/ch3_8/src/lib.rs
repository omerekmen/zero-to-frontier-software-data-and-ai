//! Event-time windows closed by a watermark, the stream processor of ch3_8_streaming.py.

use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap};

/// One ride event: when it arrived, when it happened, its city (0 to 4), its fare in cents.
#[derive(Clone, Copy)]
pub struct Event {
    pub arrival: i64,
    pub time: i64,
    pub city: usize,
    pub cents: i64,
}

/// For each (window start, city): rides, fares in cents, and the arrival time of the result.
pub type Results = HashMap<(i64, usize), (u32, i64, i64)>;

fn emit(results: &mut Results, start: i64, acc: [(u32, i64); 5], at: i64) {
    for (city, &(n, cents)) in acc.iter().enumerate() {
        if n > 0 {
            results.insert((start, city), (n, cents, at));
        }
    }
}

/// Count rides and sum fares per window and city; returns the results and the late events.
pub fn run(stream: &[Event], window: i64, allowed: i64) -> (Results, usize) {
    let mut open: HashMap<i64, [(u32, i64); 5]> = HashMap::new();
    let mut starts = BinaryHeap::new(); // open window starts, smallest first
    let mut results = Results::new();
    let (mut watermark, mut late) = (i64::MIN, 0);
    for e in stream {
        let start = e.time - e.time.rem_euclid(window);
        if start + window <= watermark {
            late += 1; // its window has been closed already
            continue;
        }
        let acc = open.entry(start).or_insert_with(|| {
            starts.push(Reverse(start));
            [(0, 0); 5]
        });
        acc[e.city].0 += 1;
        acc[e.city].1 += e.cents;
        watermark = watermark.max(e.time - allowed);
        while let Some(&Reverse(s)) = starts.peek() {
            if s + window > watermark {
                break;
            }
            starts.pop();
            emit(&mut results, s, open.remove(&s).unwrap(), e.arrival);
        }
    }
    let last = stream.last().map_or(0, |e| e.arrival);
    for (s, acc) in open {
        emit(&mut results, s, acc, last); // the stream ends: flush what is left
    }
    (results, late)
}

/// Share of windows exactly equal to the batch answer, and the median wait after a window ends.
pub fn score(
    results: &Results,
    truth: &HashMap<(i64, usize), (u32, i64)>,
    window: i64,
) -> (f64, f64) {
    let right = truth
        .iter()
        .filter(|(k, v)| results.get(k).is_some_and(|r| (r.0, r.1) == **v))
        .count();
    let mut waits: Vec<i64> = results
        .iter()
        .map(|(&(s, _), r)| r.2 - (s + window))
        .collect();
    waits.sort_unstable();
    let n = waits.len();
    let median = if n % 2 == 1 {
        waits[n / 2] as f64
    } else {
        (waits[n / 2 - 1] + waits[n / 2]) as f64 / 2.0
    };
    (right as f64 / truth.len() as f64, median)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ev(arrival: i64, time: i64) -> Event {
        Event {
            arrival,
            time,
            city: 0,
            cents: 100,
        }
    }

    #[test]
    fn in_order_stream_needs_no_delay() {
        let stream: Vec<Event> = (0..100).map(|t| ev(t * 60, t * 60)).collect();
        let (results, late) = run(&stream, 900, 0);
        assert_eq!(late, 0);
        assert_eq!(results.len(), 7); // 100 minutes: six full windows and a partial one
        assert_eq!(results[&(0, 0)].0, 15);
    }

    #[test]
    fn late_event_dropped_unless_delay_allows_it() {
        let stream = vec![ev(10, 10), ev(2000, 2000), ev(2001, 20)];
        assert_eq!(run(&stream, 900, 0).1, 1);
        let (results, late) = run(&stream, 900, 3600);
        assert_eq!(late, 0);
        assert_eq!(results[&(0, 0)].0, 2);
    }
}
