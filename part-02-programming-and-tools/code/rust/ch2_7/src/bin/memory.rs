//! Chapter 2.7: where values live, shared ownership, and threads that the compiler checks.

use std::cell::RefCell;
use std::rc::Rc;
use std::sync::{Arc, Mutex, mpsc};
use std::thread;
use std::time::Instant;

fn heavy_sum(xs: &[f64]) -> f64 {
    xs.iter().map(|x| x.sin() * x.cos()).sum() // enough work per element to keep a core busy
}

fn main() {
    // 1. A Vec keeps its elements on the heap and grows by reallocating
    let mut v: Vec<u64> = Vec::new();
    let mut caps = vec![v.capacity()];
    for i in 0..100 {
        v.push(i);
        if v.capacity() != *caps.last().unwrap() {
            caps.push(v.capacity());
        }
    }
    println!("1. capacities while pushing 100 items: {caps:?}");
    println!(
        "   sizes on the stack: u64 {} B, Vec {} B, Box<[u64; 1000]> {} B",
        size_of::<u64>(),
        size_of::<Vec<u64>>(),
        size_of::<Box<[u64; 1000]>>()
    );

    // 2. Rc: several owners in one thread; RefCell: mutation checked at run time
    let log = Rc::new(RefCell::new(Vec::new()));
    let writer = Rc::clone(&log);
    writer.borrow_mut().push("trained");
    log.borrow_mut().push("saved");
    println!(
        "2. owners {}, log {:?}",
        Rc::strong_count(&log),
        log.borrow()
    );

    // 3. Scoped threads borrow the data directly; the work splits across the cores
    let xs: Vec<f64> = (0..20_000_000).map(|i| i as f64 * 1e-6).collect();
    for threads in [1, 2] {
        let t0 = Instant::now();
        let chunk = xs.len().div_ceil(threads);
        let total: f64 = thread::scope(|s| {
            let handles: Vec<_> = xs
                .chunks(chunk)
                .map(|c| s.spawn(move || heavy_sum(c)))
                .collect();
            handles.into_iter().map(|h| h.join().unwrap()).sum()
        });
        println!(
            "3. {threads} thread(s): sum {total:.6} in {:.0} ms",
            t0.elapsed().as_secs_f64() * 1000.0
        );
    }

    // 4. Arc + Mutex: shared, mutable state across threads
    let counter = Arc::new(Mutex::new(0u64));
    let handles: Vec<_> = (0..4)
        .map(|_| {
            let c = Arc::clone(&counter);
            thread::spawn(move || {
                for _ in 0..10_000 {
                    *c.lock().unwrap() += 1;
                }
            })
        })
        .collect();
    for h in handles {
        h.join().unwrap();
    }
    println!(
        "4. four threads x 10,000 increments = {}",
        counter.lock().unwrap()
    );

    // 5. Channels: threads send results instead of sharing memory
    let (tx, rx) = mpsc::channel();
    for id in 0..3 {
        let tx = tx.clone();
        thread::spawn(move || tx.send((id, id * id)).unwrap());
    }
    drop(tx); // the receiver stops when every sender is gone
    let mut got: Vec<(i32, i32)> = rx.iter().collect();
    got.sort();
    println!("5. received {got:?}");
}
