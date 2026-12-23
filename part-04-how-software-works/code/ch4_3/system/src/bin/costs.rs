//! What does it cost to ask the kernel? From a function call to a new process.
//!
//! Run it on one core, so that every message really needs a change of program:
//! `taskset -c 0 costs`

use std::hint::black_box;
use std::io::{Read, Write, pipe};
use std::os::unix::process::parent_id;
use std::process::{Command, Stdio};
use std::thread;
use std::time::Instant;
use system::price;

const PAGE: usize = 4096;

#[inline(never)]
fn nothing(x: u64) -> u64 {
    black_box(x)
}

/// Touches fresh memory, one byte in each page. The kernel must find a place for every page.
fn first_touch(pages: usize) -> f64 {
    let mut memory = vec![0_u8; pages * PAGE];
    let start = Instant::now();
    memory.iter_mut().step_by(PAGE).for_each(|byte| *byte = 1);
    start.elapsed().as_nanos() as f64 / black_box(pages) as f64
}

/// Sends one byte away, and waits until it comes back.
fn there_and_back(to: &mut impl Write, from: &mut impl Read) {
    to.write_all(&[1]).unwrap();
    from.read_exact(&mut [0]).unwrap();
}

/// The other side: sends every byte back, until nothing comes any more.
fn echo(mut from: impl Read, mut to: impl Write) {
    let mut byte = [0];
    while from.read(&mut byte).unwrap() == 1 {
        to.write_all(&byte).unwrap();
        to.flush().unwrap();
    }
}

fn main() {
    if std::env::args().nth(1).as_deref() == Some("echo") {
        return echo(std::io::stdin().lock(), std::io::stdout().lock());
    }
    let line = |what: &str, ns: f64| println!("{what:42}{ns:12.1} ns");
    line("call a function", price(1_000_000, || nothing(1)));
    line("look at the clock", price(1_000_000, Instant::now));
    line("ask the kernel something simple", price(200_000, parent_id));
    let mut rounds: Vec<f64> = (0..11).map(|_| first_touch(20_000)).collect();
    rounds.sort_by(f64::total_cmp);
    line("touch a page of memory for the first time", rounds[5]);

    let ((from_us, mut to_them), (mut from_them, to_us)) = (pipe().unwrap(), pipe().unwrap());
    let other = thread::spawn(move || echo(from_us, to_us));
    let both = price(20_000, || there_and_back(&mut to_them, &mut from_them));
    line("hand over to another thread", both / 2.0);
    drop(to_them);
    other.join().unwrap();

    let me = std::env::current_exe().unwrap();
    let mut other = Command::new(me);
    let mut other = other.arg("echo").stdin(Stdio::piped()).stdout(Stdio::piped()).spawn().unwrap();
    let (mut to_them, mut from_them) = (other.stdin.take().unwrap(), other.stdout.take().unwrap());
    let both = price(20_000, || there_and_back(&mut to_them, &mut from_them));
    line("hand over to another process", both / 2.0);
    drop(to_them);
    other.wait().unwrap();

    line(
        "start a thread, and wait for its end",
        price(2_000, || thread::spawn(|| {}).join().unwrap()),
    );
    let start = || Command::new("/bin/true").status().unwrap();
    line("start a program, and wait for its end", price(100, start));
}
