//! How many bytes does a stop take, in the order of Rust and in the order of C?

#[allow(dead_code)]
struct Stop {
    kind: u8,
    number: u32,
    open: u8,
    id: u64,
}

#[allow(dead_code)]
#[repr(C)]
struct StopInOrder {
    kind: u8,
    number: u32,
    open: u8,
    id: u64,
}

fn main() {
    println!("Rust: {} bytes, C: {} bytes", size_of::<Stop>(), size_of::<StopInOrder>());
}
