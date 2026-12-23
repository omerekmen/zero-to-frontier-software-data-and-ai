//! Writes 1,000 orders of 100 bytes into a file. When are they safe?

use std::fs::{File, remove_file};
use std::io::Write;
use std::time::Instant;

const ORDERS: usize = 1_000;

/// Writes all orders, and after every `group` of them waits until the disk has them.
fn write(group: usize) -> f64 {
    let order = [b'x'; 100];
    let mut file = File::create("orders.tmp").unwrap();
    let start = Instant::now();
    for number in 1..=ORDERS {
        file.write_all(&order).unwrap();
        if number % group == 0 {
            file.sync_data().unwrap();
        }
    }
    let us = start.elapsed().as_secs_f64() * 1e6;
    remove_file("orders.tmp").unwrap();
    us / ORDERS as f64
}

fn main() {
    println!("only written                 {:9.1} us for each order", write(usize::MAX));
    println!("on the disk after each       {:9.1} us for each order", write(1));
    println!("on the disk after every 10   {:9.1} us for each order", write(10));
    println!("on the disk after every 100  {:9.1} us for each order", write(100));
    println!("on the disk once, at the end {:9.1} us for each order", write(ORDERS));
}
