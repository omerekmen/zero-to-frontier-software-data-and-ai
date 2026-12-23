//! A program asks for one gibibyte of memory. When does it really get it?

use std::hint::black_box;
use std::time::Instant;
use system::memory;

const PAGE: usize = 4096;

fn show(what: &str, start: Instant) {
    let time = start.elapsed().as_secs_f64() * 1000.0;
    println!(
        "{what:28}{:7} MiB{:9} MiB{time:11.2} ms",
        memory("VmSize") / 1024,
        memory("VmRSS") / 1024
    );
}

fn main() {
    println!("{:28}{:>11}{:>13}{:>14}", "", "promised", "there", "time");
    show("at the start", Instant::now());
    let start = Instant::now();
    let mut memory = vec![0_u8; 1 << 30];
    show("asked for 1 GiB", start);
    let (first, second) = memory.split_at_mut(1 << 29);
    for (what, part) in [("wrote into the first half", first), ("and into the second", second)] {
        let start = Instant::now();
        part.iter_mut().step_by(PAGE).for_each(|byte| *byte = 1);
        show(what, start);
    }
    let start = Instant::now();
    memory.iter_mut().step_by(PAGE).for_each(|byte| *byte = 2);
    show("wrote everywhere again", start);
    let start = Instant::now();
    drop(black_box(memory));
    show("gave it back", start);
}
