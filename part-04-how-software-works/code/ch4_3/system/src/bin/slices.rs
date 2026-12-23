//! Several programs share one core. Who runs when?
//!
//! `taskset -c 0 slices 0 0 0` starts three copies of itself on the core 0. The numbers say how
//! nice each of them is to the others. Every copy looks at the clock again and again. When the
//! clock jumps, somebody else was running.

use std::process::{Command, Stdio};
use system::clock;

const LENGTH: u64 = 3_000_000; // microseconds

/// Prints from when to when this copy was running, in microseconds after `start`.
fn one(start: u64) {
    let mut turns = Vec::with_capacity(10_000);
    while clock() < start {}
    let mut begin = clock();
    let mut last = begin;
    while last < start + LENGTH {
        let now = clock();
        if now - last > 200 {
            turns.push((begin, last));
            begin = now;
        }
        last = now;
    }
    turns.push((begin, last));
    turns.iter().for_each(|(from, to)| println!("{},{}", from - start, to - start));
}

fn main() {
    let words: Vec<String> = std::env::args().collect();
    if words[1] == "one" {
        return one(words[2].parse().unwrap());
    }
    let start = (clock() + 300_000).to_string();
    let copies: Vec<_> = words[1..]
        .iter()
        .map(|nice| {
            let mut copy = Command::new("nice");
            copy.args(["-n", nice, &words[0], "one", &start])
                .stdout(Stdio::piped())
                .spawn()
                .unwrap()
        })
        .collect();
    let mut csv = String::from("program,from,to\n");
    for ((copy, nice), number) in copies.into_iter().zip(&words[1..]).zip(1..) {
        let text = String::from_utf8(copy.wait_with_output().unwrap().stdout).unwrap();
        let mut times: Vec<u64> = Vec::new();
        for line in text.lines() {
            let (from, to) = line.split_once(',').unwrap();
            times.push(to.parse::<u64>().unwrap() - from.parse::<u64>().unwrap());
            csv += &format!("{number},{line}\n");
        }
        let (turns, sum) = (times.len(), times.iter().sum::<u64>());
        times.sort();
        println!(
            "program {number}, nice {nice:>2}: {:5.1} % of the core, {turns:4} turns, typical {:.1} ms",
            sum as f64 / LENGTH as f64 * 100.0,
            times[turns / 2] as f64 / 1000.0
        );
    }
    std::fs::write("slices.csv", csv).unwrap();
}
