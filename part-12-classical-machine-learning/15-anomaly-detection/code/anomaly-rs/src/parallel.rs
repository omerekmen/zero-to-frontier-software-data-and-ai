//! The same work for many items, on all cores.

use std::{ops::Range, thread};

pub fn cores() -> usize {
    thread::available_parallelism().map_or(1, usize::from)
}

/// Splits 0..count into one range per thread and puts the results together in order.
pub fn collect<T: Send>(
    count: usize,
    threads: usize,
    work: impl Fn(Range<usize>) -> Vec<T> + Sync,
) -> Vec<T> {
    let size = count.div_ceil(threads.max(1)).max(1);
    thread::scope(|scope| {
        let parts: Vec<_> = (0..count)
            .step_by(size)
            .map(|start| {
                let work = &work;
                scope.spawn(move || work(start..count.min(start + size)))
            })
            .collect();
        parts.into_iter().flat_map(|part| part.join().unwrap()).collect()
    })
}
