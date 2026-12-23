//! How long does the processor wait for a number? That depends on how far away the number is.
//! Writes latency.csv.

use std::arch::asm;
use std::fmt::Write;
use std::hint::black_box;
use std::os::unix::fs::{FileExt, OpenOptionsExt};
use std::time::Instant;

const LINE: usize = 8; // numbers of 8 bytes in one line of the cache
const STEPS: usize = 3_000_000;

/// A simple generator of random numbers (xorshift).
struct Dice(u64);

impl Dice {
    fn roll(&mut self, sides: usize) -> usize {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 % sides as u64) as usize
    }
}

/// Fills `bytes` of memory with a paper chase: each line tells where the next one is, in random
/// order. So the processor cannot guess the next address, and has to wait for every answer.
fn chase(bytes: usize, dice: &mut Dice) -> f64 {
    let lines = bytes / 64;
    let mut order: Vec<usize> = (0..lines).collect();
    for i in (1..lines).rev() {
        order.swap(i, dice.roll(i + 1));
    }
    let mut memory = vec![0_usize; lines * LINE];
    for (i, line) in order.iter().enumerate() {
        memory[line * LINE] = order[(i + 1) % lines] * LINE;
    }
    drop(order);
    let mut here = 0;
    let mut walk = |steps| (0..steps).for_each(|_| here = memory[here]);
    walk(lines.min(STEPS)); // the first round fills the caches
    let start = Instant::now();
    walk(STEPS);
    let time = start.elapsed().as_nanos() as f64 / STEPS as f64;
    black_box(here);
    time
}

/// One tick of the clock: how long the processor needs for the simplest instruction, when each one
/// has to wait for the one before.
fn tick() -> f64 {
    let mut x = 1_u64;
    let start = Instant::now();
    for _ in 0..100_000_000 {
        // SAFETY: changes the sign of x four times, and touches nothing else.
        #[cfg(target_arch = "x86_64")]
        unsafe {
            asm!("neg {0}", "neg {0}", "neg {0}", "neg {0}", inout(reg) x);
        }
        #[cfg(target_arch = "aarch64")]
        unsafe {
            asm!("neg {0}, {0}", "neg {0}, {0}", "neg {0}, {0}", "neg {0}, {0}", inout(reg) x);
        }
    }
    black_box(x);
    start.elapsed().as_nanos() as f64 / 400_000_000.0
}

/// Reads single pages of 4 KiB from random places of a file, past all caches of Linux.
fn disk(dice: &mut Dice) -> std::io::Result<f64> {
    const PAGES: usize = 1 << 16;
    #[repr(align(4096))]
    struct Page([u8; 4096]);
    std::fs::write("disk.tmp", vec![1; PAGES * 4096])?;
    let o_direct = if cfg!(target_arch = "aarch64") { 0o200000 } else { 0o40000 };
    let file = std::fs::File::options().read(true).custom_flags(o_direct).open("disk.tmp")?;
    let mut page = Box::new(Page([0; 4096]));
    let mut times = Vec::new();
    for _ in 0..2000 {
        let start = Instant::now();
        file.read_exact_at(&mut page.0, (dice.roll(PAGES) * 4096) as u64)?;
        times.push(start.elapsed().as_nanos() as f64);
    }
    times.sort_by(f64::total_cmp);
    std::fs::remove_file("disk.tmp")?;
    Ok(times[1000])
}

fn main() -> std::io::Result<()> {
    let mut dice = Dice(42);
    println!("One tick: {:.3} ns", tick());
    let mut table = String::from("kib,ns\n");
    println!("     memory   one step");
    for power in 2..20 {
        for kib in [1 << power, 3 << (power - 1)] {
            let ns = chase(kib * 1024, &mut dice);
            writeln!(table, "{kib},{ns:.2}").unwrap();
            if kib.is_power_of_two() {
                println!("{kib:8} KiB{ns:8.1} ns");
            }
        }
    }
    let numbers = vec![1_u64; 1 << 26]; // half a gibibyte, read in order
    let start = Instant::now();
    let sum: u64 = black_box(&numbers).iter().sum();
    let time = start.elapsed().as_nanos() as f64 / numbers.len() as f64;
    println!("In order: {time:.2} ns for each of {sum} numbers");
    println!("Disk: {:.0} ns for a page", disk(&mut dice)?);
    std::fs::write("latency.csv", table)
}
