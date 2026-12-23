//! Work for several threads that never write to the same place.

use std::sync::Mutex;
use std::thread;

/// Calls `work(first row, rows)` for blocks of rows. Every thread takes the next block when it
/// has finished one, so a few expensive rows do not keep the others waiting.
pub fn blocks<T: Send>(
    table: &mut [T],
    width: usize,
    rows: usize,
    threads: usize,
    work: impl Fn(usize, &mut [T]) + Sync,
) {
    let queue = Mutex::new(table.chunks_mut(rows * width).enumerate());
    thread::scope(|scope| {
        for _ in 0..threads {
            scope.spawn(|| {
                loop {
                    let next = queue.lock().unwrap().next();
                    let Some((block, part)) = next else { break };
                    work(block * rows, part);
                }
            });
        }
    });
}
