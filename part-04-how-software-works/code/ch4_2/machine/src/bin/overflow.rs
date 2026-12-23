//! A price that does not fit into 64 bits. What happens depends on how the program was built.

use std::hint::black_box;

fn main() {
    let km: u64 = black_box(200_000_000_000_000_000);
    println!("checked: {:?}", km.checked_mul(95));
    println!("95 * km = {}", 95 * km);
}
