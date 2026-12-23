//! Where does a running program keep its things? Prints addresses. With the argument `deep`, it
//! calls itself until the stack is full.

use std::hint::black_box;

static CITY: &str = "Lisbon";

#[inline(never)]
fn called_by_main(outer: *const u8) {
    let local = [0_u8; 100];
    let here = black_box(&local).as_ptr();
    line("a variable of a called function", here as usize);
    println!("{:>50} bytes below main's variable", outer as usize - here as usize);
}

fn line(name: &str, address: usize) {
    println!("{address:#16x}  {name}");
}

#[allow(unconditional_recursion)] // on purpose: the compiler warns about this mistake
fn deep(calls: u64, top: usize) -> u64 {
    let local = calls;
    let used = top - &raw const local as usize;
    if calls.is_multiple_of(20_000) {
        println!("{calls:8} calls, {:5} KiB", used / 1024);
    }
    deep(calls + 1, top) + black_box(local)
}

fn main() {
    let price = 705_u64;
    if std::env::args().nth(1).as_deref() == Some("deep") {
        deep(1, &raw const price as usize);
    }
    let first = Box::new(1_u64);
    let second = Box::new(2_u64);
    let rides = vec![0_u8; 10 << 20];
    line("the machine code of main", main as fn() as usize);
    line("the text \"Lisbon\"", CITY.as_ptr() as usize);
    line("a small box on the heap", &raw const *first as usize);
    line("another one", &raw const *second as usize);
    line("a vector of 10 MiB", rides.as_ptr() as usize);
    line("a variable of main", &raw const price as usize);
    called_by_main((&raw const price).cast());
}
